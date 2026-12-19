from contextlib import redirect_stderr
from io import StringIO
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import config, status


class ConfigHelperTests(unittest.TestCase):
    @staticmethod
    def write_json(path, data):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data), encoding="utf-8")

    @staticmethod
    def installed_payload(*ids):
        return {"agents": [{"id": agent_id} for agent_id in ids]}

    @staticmethod
    def catalog_payload(agent="codex"):
        return {
            "agent": agent,
            "origin": "probe",
            "models": [
                {
                    "id": "gpt-6.3-astra",
                    "label": "GPT-6.3-Astra",
                    "isDefault": False,
                    "defaultEffort": "low",
                    "efforts": [{"value": "low"}, {"value": "medium"}, {"value": "high"}],
                    "description": "A" * 90,
                },
                {
                    "id": "gemini-4-neon",
                    "label": "Gemini 4 Neon",
                    "isDefault": True,
                    "efforts": [{"value": "low"}, {"value": "high"}, {"value": "xhigh"}],
                    "description": "Fast neon model",
                },
                {
                    "id": "plain-model",
                    "label": "Plain Model",
                    "isDefault": False,
                    "efforts": [],
                },
            ],
        }

    @patch("scripts.status.read")
    def test_show_zero_config_is_readonly(self, read):
        read.return_value = self.installed_payload("codex", "pi")
        with tempfile.TemporaryDirectory() as tmp:
            cfg_home = Path(tmp) / "cfg"
            with patch.dict(os.environ, {"XDG_CONFIG_HOME": str(cfg_home)}):
                report = config.main(["show"])
            self.assertTrue(report["ok"])
            self.assertEqual(report["installed"], ["codex", "pi"])
            self.assertEqual(report["unconfiguredInstalled"], ["codex", "pi"])
            self.assertEqual(report["missingConfiguredAgents"], [])
            self.assertEqual(report["config"], {"defaults": {}, "agents": {}})
            self.assertFalse(report["files"]["global"]["exists"])
            self.assertFalse(cfg_home.exists())

    @patch("scripts.status.read")
    def test_show_merges_global_and_project_and_flags_missing_and_partial_error(self, read):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            proj = root / "repo"
            proj.mkdir()
            cfg_home = root / "cfg"
            self.write_json(cfg_home / "orca-link" / "models.json", {
                "secret": "private",
                "defaults": {"architect": "codex", "review": "antigravity"},
                "agents": {
                    "codex": {"default": {"model": "gpt-6.2-sol", "effort": "medium", "secret": "private"}},
                    "ghost": {"default": {"model": "ghost-1"}},
                },
            })
            self.write_json(proj / ".orca-link.json", {
                "defaults": {"architect": "antigravity"},
                "agents": {"codex": {"architect": {"model": "gpt-6.3-astra", "effort": "high"}}},
            })
            with patch.dict(os.environ, {"XDG_CONFIG_HOME": str(cfg_home)}):
                read.return_value = self.installed_payload("codex", "pi")
                report = config.main(["show", "--worktree", f"path:{proj}"])
                self.assertTrue(report["ok"])
                self.assertEqual(report["config"]["defaults"]["architect"],
                                 {"agent": "antigravity", "source": "project"})
                self.assertEqual(report["config"]["agents"]["codex"]["architect"]["source"], "project")
                self.assertEqual(report["config"]["agents"]["codex"]["default"]["source"], "global")
                self.assertEqual(report["unconfiguredInstalled"], ["pi"])
                self.assertEqual(report["missingConfiguredAgents"], ["antigravity", "ghost"])
                self.assertNotIn("private", str(report))

                read.side_effect = RuntimeError("offline")
                partial = config.main(["show", "--worktree", f"path:{proj}"])
                self.assertFalse(partial["ok"])
                self.assertEqual(partial["errors"], {"installed": "offline"})
                self.assertIn("codex", partial["config"]["agents"])

                global_cfg = cfg_home / "orca-link" / "models.json"
                self.write_json(global_cfg, {
                    "agents": {"pi": {"ultra": {"model": "secret-model", "effort": "max"}}},
                })
                bad_slot = config.main(["show", "--worktree", f"path:{proj}"])
                self.assertFalse(bad_slot["ok"])
                err = bad_slot["errors"]["config"]
                self.assertEqual(err["code"], "invalid_global_config_slot")
                self.assertEqual(err["path"], str(global_cfg))
                self.assertEqual(err["agent"], "pi")
                self.assertEqual(err["slot"], "ultra")
                self.assertEqual(err["allowedSlots"], ["default", "deep", "explore", "architect", "review", "implement"])
                self.assertNotIn("secret-model", str(bad_slot))

    @patch("scripts.status.read")
    def test_models_compact_projection_and_query_filter(self, read):
        read.return_value = self.catalog_payload("grok")
        all_res = config.main(["models", "--agent", "grok", "--worktree", "current"])
        self.assertTrue(all_res["ok"])
        self.assertEqual(all_res["total"], 3)
        self.assertEqual(all_res["count"], 3)
        self.assertTrue(all_res["models"][0]["description"].endswith("..."))
        self.assertEqual(len(all_res["models"][0]["description"]), 80)
        self.assertEqual(read.call_args.args,
                         ("agent", "models", "--environment", "local", "--agent", "grok", "--worktree", "current"))

        filtered = config.main(["models", "--agent", "grok", "--query", "NEON"])
        self.assertEqual(filtered["total"], 3)
        self.assertEqual(filtered["count"], 1)
        self.assertEqual(filtered["models"][0]["id"], "gemini-4-neon")

    @patch("scripts.status.read")
    def test_set_slot_and_default_role_with_live_verification(self, read):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            proj = root / "repo"
            proj.mkdir()
            cfg_home = root / "cfg"
            cache_home = root / "cache"
            with patch.dict(os.environ, {"XDG_CONFIG_HOME": str(cfg_home),
                                         "XDG_CACHE_HOME": str(cache_home)}):
                read.side_effect = [self.catalog_payload("codex"), self.installed_payload("codex", "pi")]
                res = config.main([
                    "set", "--agent", "codex", "--slot", "architect",
                    "--model", "gpt-6.3-astra", "--effort", "high",
                    "--default-role", "architect",
                ])
                self.assertTrue(res["ok"])
                self.assertTrue(res["verified"])
                self.assertEqual(res["config"], {
                    "defaults": {"architect": "codex"},
                    "agents": {"codex": {"architect": {"model": "gpt-6.3-astra", "effort": "high"}}},
                })

                # Update effort only on existing slot.
                read.return_value = self.catalog_payload("codex")
                read.side_effect = None
                res2 = config.main(["set", "--agent", "codex", "--slot", "architect", "--effort", "medium"])
                self.assertTrue(res2["ok"])
                self.assertEqual(res2["config"]["agents"]["codex"]["architect"],
                                 {"model": "gpt-6.3-astra", "effort": "medium"})

                # Clear effort on existing slot.
                res3 = config.main(["set", "--agent", "codex", "--slot", "architect", "--clear-effort"])
                self.assertTrue(res3["ok"])
                self.assertEqual(res3["config"]["agents"]["codex"]["architect"], {"model": "gpt-6.3-astra"})

                # Round-trip check with status.py --role.
                read.side_effect = [self.installed_payload("codex"), {"rateLimits": {}}]
                resolved = status.main(["--worktree", f"path:{proj}", "--role", "architect"])["resolved"]
                self.assertEqual((resolved["agent"], resolved["model"], resolved["effort"]),
                                 ("codex", "gpt-6.3-astra", None))

    @patch("scripts.status.read")
    def test_set_rejects_unknown_model_and_bad_effort_with_suggestions(self, read):
        with tempfile.TemporaryDirectory() as tmp:
            cfg_home = Path(tmp) / "cfg"
            with patch.dict(os.environ, {"XDG_CONFIG_HOME": str(cfg_home)}):
                read.return_value = self.catalog_payload("antigravity")
                bad_model = config.main(["set", "--agent", "antigravity", "--slot", "review", "--model", "neon"])
                self.assertFalse(bad_model["ok"])
                self.assertEqual(bad_model["error"], "unknown_model")
                self.assertIn("gemini-4-neon", bad_model["suggestions"])

                bad_effort = config.main([
                    "set", "--agent", "antigravity", "--slot", "review",
                    "--model", "gemini-4-neon", "--effort", "max",
                ])
                self.assertFalse(bad_effort["ok"])
                self.assertEqual(bad_effort["error"], "unsupported_effort")
                self.assertEqual(bad_effort["allowedEfforts"], ["low", "high", "xhigh"])

                no_effort = config.main([
                    "set", "--agent", "antigravity", "--slot", "review",
                    "--model", "plain-model", "--effort", "low",
                ])
                self.assertFalse(no_effort["ok"])
                self.assertEqual(no_effort["error"], "effort_not_supported_for_model")
                self.assertEqual(no_effort["allowedEfforts"], [])

                read.return_value = self.installed_payload("codex")
                not_inst = config.main(["set", "--agent", "claude", "--default-role", "review"])
                self.assertFalse(not_inst["ok"])
                self.assertEqual(not_inst["error"], "agent_not_installed")
                self.assertEqual(not_inst["installed"], ["codex"])

                read.side_effect = AssertionError("must not call Orca when --no-verify is passed")
                bypassed = config.main([
                    "set", "--agent", "claude", "--slot", "default",
                    "--model", "custom-id", "--no-verify",
                ])
                self.assertTrue(bypassed["ok"])
                self.assertFalse(bypassed["verified"])

    @patch("scripts.status.read")
    def test_project_scope_and_corrupted_file_protection(self, read):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            proj = root / "repo"
            proj.mkdir()
            cfg_home = root / "cfg"
            with patch.dict(os.environ, {"XDG_CONFIG_HOME": str(cfg_home)}):
                read.return_value = self.catalog_payload("codex")
                res = config.main([
                    "set", "--scope", "project", "--worktree", f"path:{proj}",
                    "--agent", "codex", "--slot", "default", "--model", "gpt-6.3-astra",
                ])
                self.assertTrue(res["ok"])
                self.assertTrue((proj / ".orca-link.json").is_file())
                self.assertFalse((cfg_home / "orca-link" / "models.json").exists())

                global_file = cfg_home / "orca-link" / "models.json"
                global_file.parent.mkdir(parents=True, exist_ok=True)
                global_file.write_text("{corrupt", encoding="utf-8")
                failed = config.main([
                    "set", "--agent", "codex", "--slot", "default",
                    "--model", "gpt-6.3-astra", "--no-verify",
                ])
                self.assertFalse(failed["ok"])
                self.assertEqual(failed["error"], "invalid_global_config")
                self.assertEqual(failed["path"], str(global_file))
                self.assertEqual(global_file.read_text(encoding="utf-8"), "{corrupt")

                self.write_json(global_file, {
                    "agents": {"codex": {"ultra": {"model": "secret-model"}}},
                })
                slot_failed = config.main([
                    "set", "--agent", "codex", "--slot", "default",
                    "--model", "gpt-6.3-astra", "--no-verify",
                ])
                self.assertFalse(slot_failed["ok"])
                self.assertEqual(slot_failed["error"], "invalid_global_config_slot")
                self.assertEqual(slot_failed["path"], str(global_file))
                self.assertEqual(slot_failed["agent"], "codex")
                self.assertEqual(slot_failed["slot"], "ultra")
                self.assertEqual(slot_failed["allowedSlots"], ["default", "deep", "explore", "architect", "review", "implement"])
                self.assertNotIn("secret-model", str(slot_failed))

    @patch("scripts.status.read")
    def test_unset_and_pruning(self, read):
        with tempfile.TemporaryDirectory() as tmp:
            cfg_home = Path(tmp) / "cfg"
            with patch.dict(os.environ, {"XDG_CONFIG_HOME": str(cfg_home)}):
                none_yet = config.main(["unset", "--agent", "codex", "--slot", "review"])
                self.assertTrue(none_yet["ok"])
                self.assertFalse(none_yet["removed"])
                self.assertFalse(cfg_home.exists())

                config.main([
                    "set", "--agent", "codex", "--slot", "architect",
                    "--model", "gpt-6.3-astra", "--default-role", "architect", "--no-verify",
                ])
                removed = config.main([
                    "unset", "--agent", "codex", "--slot", "architect", "--default-role", "architect",
                ])
                self.assertTrue(removed["ok"])
                self.assertTrue(removed["removed"])
                self.assertEqual(removed["config"], {})
        read.assert_not_called()

    def test_init_example_and_empty_and_force(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg_home = Path(tmp) / "cfg"
            with patch.dict(os.environ, {"XDG_CONFIG_HOME": str(cfg_home)}):
                first = config.main(["init"])
                self.assertTrue(first["ok"])
                self.assertEqual(first["source"], "example")
                self.assertIn("codex", first["config"]["agents"])

                blocked = config.main(["init", "--empty"])
                self.assertFalse(blocked["ok"])
                self.assertEqual(blocked["error"], "config_already_exists")

                forced = config.main(["init", "--empty", "--force"])
                self.assertTrue(forced["ok"])
                self.assertEqual(forced["source"], "empty")
                self.assertEqual(forced["config"], {})

    @patch("scripts.status.read")
    def test_arg_validation(self, read):
        with redirect_stderr(StringIO()):
            for args in [
                ["set", "--agent", "codex"],
                ["set", "--agent", "codex", "--model", "gpt-6.3-astra"],
                ["set", "--agent", "codex", "--slot", "default"],
                ["set", "--agent", "codex", "--slot", "default", "--effort", "low", "--clear-effort"],
                ["set", "--scope", "project", "--agent", "codex", "--slot", "default", "--model", "x"],
                ["set", "--agent", "-bad", "--slot", "default", "--model", "x"],
                ["unset", "--agent", "codex"],
                ["models", "--agent", "-bad"],
            ]:
                with self.assertRaises(SystemExit):
                    config.main(args)
        read.assert_not_called()
