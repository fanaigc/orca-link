from contextlib import redirect_stderr
from io import StringIO
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts.status import main, quotas, shared_arch, snapshot


class SnapshotTests(unittest.TestCase):
    def test_distinct_pools_without_aggregate_or_private_fields(self):
        window = dict(group="A", usedPercent=98, resetsAt=200, secret="private")
        data = dict(updatedAt=99, weekly=window, buckets=[
            window, dict(window, group="B", usedPercent=0)])
        result = quotas({"agy": data}, 100)
        self.assertEqual([r["remainingPct"] for r in result["agy"]], [2, 100])
        self.assertNotIn("private", str(result))
        self.assertNotIn("pi", result)

    def test_invalid_expired_and_stale_unknown(self):
        for used, reset, age in [(101, 2, 0), (False, 2, 0), (0, 0, 0),
                                 (0, 2, 900001), (None, 2, 0)]:
            info = dict(updatedAt=100-age, weekly=dict(usedPercent=used, resetsAt=100+reset))
            self.assertEqual(quotas({"x": info}, 100), {})

    @patch("scripts.status.read")
    def test_partial_failure_and_same_name_sessions(self, read):
        agents = [dict(agent="pi", orcaSessionId=i, lastAssistantMessage="secret")
                  for i in ("one", "two")]
        read.side_effect = [{"agents": [{"id": "pi"}]}, RuntimeError("offline"),
                            {"agents": agents}]
        result = snapshot("path:/project")
        self.assertEqual(result["errors"], {"quota": "offline"})
        self.assertEqual(read.call_args.args[-2:], ("--worktree", "path:/project"))
        self.assertEqual([a["orcaSessionId"] for a in result["sessions"]["items"]],
                         ["one", "two"])
        self.assertNotIn("secret", str(result))

    @patch("scripts.status.read")
    def test_status_never_sends_or_enumerates_other_workspaces(self, read):
        read.side_effect = [{"agents": []}, {"rateLimits": {}}]
        self.assertNotIn("sessions", snapshot(None))
        self.assertEqual([c.args for c in read.call_args_list],
                         [("agent", "installed", "--environment", "local"),
                          ("account", "list")])


@patch("scripts.status.read")
class RecoveryTests(unittest.TestCase):
    selector = ["--worktree", "path:/order"]

    @staticmethod
    def worker(path="/order", host="local", dispatch="ctx_2"):
        return {"runId": "run_x", "dispatchId": dispatch, "taskId": "task_x",
                "dispatchStatus": "completed",
                "projection": {"host": {"kind": host}, "workspace": {"id": "repo::"+path},
                               "provider": {"id": "pi", "model": "group/pro"},
                               "evidence": {"raw": "private"}}}

    def test_project_search_is_read_only_and_scoped(self, read):
        read.side_effect = [
            {"workers": [self.worker(), self.worker("/order2"), self.worker(host="remote")],
             "page": {"nextCursor": "more"}, "scope": {"source": "bound"}},
            {"hits": [{"agent": "pi", "cwd": "/order", "sessionId": "private",
                       "evidence": {"snippet": "private"}},
                      {"agent": "pi", "cwd": "/order", "structuredSession": {"sessionId": "chat"}},
                      {"cwd": "/other", "title": "private"}], "page": {}},
        ]
        report = main(self.selector + ["--find", "order key"])
        self.assertEqual(len(report["workers"]["items"]), 1)
        self.assertTrue(report["workers"]["truncated"])
        self.assertEqual([x["chatId"] for x in report["history"]["items"]], [None, "chat"])
        self.assertNotIn("private", str(report))
        self.assertEqual(read.call_args.args[:7],
                         ("search", "--query", "order key", "--scope", "conversation", "--path", "/order"))
        self.assertEqual([c.args[0] for c in read.call_args_list], ["orchestration", "search"])
        for call in read.call_args_list:
            args = call.args
            self.assertEqual(args[args.index("--environment")+1], "local")

    def test_offline_index_does_not_lose_worker_evidence(self, read):
        read.side_effect = [{"workers": [self.worker()], "page": {}}, RuntimeError("disabled")]
        report = main(self.selector + ["--find", "order"])
        self.assertEqual(report["errors"], {"history": "disabled"})
        self.assertEqual(report["workers"]["items"][0]["dispatchId"], "ctx_2")

    def test_run_is_not_rebound_or_conflated_by_terminal(self, read):
        read.side_effect = [
            {"workers": [self.worker(), self.worker(dispatch="ctx_1")], "page": {}},
            {"tasks": [{"id": "task_x", "title": "refund", "spec": "private"}]},
        ]
        report = main(self.selector + ["--run", "run_x"])
        self.assertEqual([(r["title"], r["dispatchId"]) for r in report["workers"]["items"]],
                         [("refund", "ctx_2"), ("refund", "ctx_1")])
        self.assertNotIn("private", str(report))
        self.assertEqual([c.args[1] for c in read.call_args_list], ["worker-list", "task-list"])

    def test_followup_and_requested_vs_reported(self, read):
        data = self.worker()
        data["dispatch"] = dict(id="ctx_2", runId="run_x", taskId="task_x",
                                followUpOf="ctx_1", status="completed")
        launch = {"requested": {"model": "not-proven"}, "effective": {"model": "group/pro"}}
        data["worker"] = {"startOptions": {"launch": launch}}
        data["projection"]["provider"]["model"] = None
        read.return_value = data
        result = main(self.selector + ["--dispatch", "ctx_2"])["assignment"]
        self.assertEqual(result["followUpOf"], "ctx_1")
        self.assertEqual(result["launchModel"], "group/pro")
        self.assertIsNone(result["reportedModel"])
        self.assertNotIn("not-proven", str(result))
        for arg in [["--worktree", "path:/other", "--dispatch", "ctx_2"],
                    self.selector + ["--dispatch", "ctx_3"]]:
            self.assertIn("errors", main(arg))

    def test_never_search_unscoped(self, read):
        with redirect_stderr(StringIO()):
            for args in [["--find", "x"], ["--worktree", "current", "--find", "x"],
                         self.selector + ["--run", "not an id"], self.selector + ["--find", " "]]:
                with self.assertRaises(SystemExit):
                    main(args)
        read.assert_not_called()

    def test_symlink_worktree_normalization(self, read):
        with tempfile.TemporaryDirectory() as tmp:
            real_proj = Path(tmp) / "real_proj"
            real_proj.mkdir()
            link_proj = Path(tmp) / "link_proj"
            link_proj.symlink_to(real_proj)
            read.side_effect = [
                {"workers": [self.worker(path=str(real_proj))], "page": {}, "scope": {"source": "all"}},
                {"hits": [{"agent": "pi", "cwd": str(real_proj),
                           "structuredSession": {"sessionId": "chat_sym"}}], "page": {}},
            ]
            report = main(["--worktree", f"path:{link_proj}", "--find", "sym"])
            self.assertEqual(len(report["workers"]["items"]), 1)
            self.assertEqual(report["history"]["items"][0]["chatId"], "chat_sym")


class RoleResolutionTests(unittest.TestCase):
    @staticmethod
    def write_json(path, data):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data), encoding="utf-8")

    @patch("scripts.status.read")
    def test_zero_config_fallback_and_readonly_shared_arch(self, read):
        read.side_effect = [{"agents": [{"id": "codex"}]}, {"rateLimits": {}}]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            proj = root / "repo"
            proj.mkdir()
            cfg_home = root / "cfg"
            cache_home = root / "cache"
            with patch.dict(os.environ, {"XDG_CONFIG_HOME": str(cfg_home),
                                         "XDG_CACHE_HOME": str(cache_home)}):
                report = main(["--worktree", f"path:{proj}", "--role", "architect", "--agent", "codex"])
            self.assertNotIn("errors", report)
            self.assertEqual(report["resolved"], {
                "role": "architect",
                "roleGuide": "references/roles/architect.md",
                "agent": "codex",
                "agentSource": "explicit",
                "model": None,
                "effort": None,
                "modelSource": "agent_default",
            })
            arch_path = Path(report["sharedArch"]["path"])
            self.assertFalse(report["sharedArch"]["exists"])
            self.assertTrue(arch_path.is_relative_to(cache_home))
            self.assertFalse(cache_home.exists())
            self.assertEqual(report["installed"], ["codex"])

    @patch("scripts.status.read")
    def test_agent_default_and_role_override_and_project_merge(self, read):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            proj = root / "repo"
            proj.mkdir()
            cfg_home = root / "cfg"
            cache_home = root / "cache"
            self.write_json(cfg_home / "orca-link" / "models.json", {
                "defaults": {"review": "antigravity", "implement": "pi"},
                "agents": {
                    "antigravity": {"default": {"model": "gemini-4-neon", "effort": "high"}},
                    "codex": {
                        "default": {"model": "gpt-6.2-sol", "effort": "medium"},
                        "architect": {"model": "gpt-6.3-astra", "effort": "high"},
                    },
                },
            })
            self.write_json(proj / ".orca-link.json", {
                "defaults": {"implement": "codex"},
                "agents": {"codex": {"architect": {"model": "gpt-6.3-astra", "effort": "xhigh"}}},
            })
            with patch.dict(os.environ, {"XDG_CONFIG_HOME": str(cfg_home),
                                         "XDG_CACHE_HOME": str(cache_home)}):
                read.side_effect = [{"agents": [{"id": "antigravity"}]}, {"rateLimits": {}}]
                rev = main(["--worktree", f"path:{proj}", "--role", "review"])["resolved"]
                self.assertEqual((rev["agent"], rev["agentSource"], rev["model"], rev["effort"], rev["modelSource"]),
                                 ("antigravity", "global:defaults.review", "gemini-4-neon", "high",
                                  "global:agents.antigravity.default"))

                read.side_effect = [{"agents": [{"id": "codex"}]}, {"rateLimits": {}}]
                impl = main(["--worktree", f"path:{proj}", "--role", "implement"])["resolved"]
                self.assertEqual((impl["agent"], impl["agentSource"], impl["model"], impl["effort"], impl["modelSource"]),
                                 ("codex", "project:defaults.implement", "gpt-6.2-sol", "medium",
                                  "global:agents.codex.default"))

                read.side_effect = [{"agents": [{"id": "codex"}]}, {"rateLimits": {}}]
                arch = main(["--worktree", f"path:{proj}", "--role", "architect", "--agent", "codex"])["resolved"]
                self.assertEqual((arch["agent"], arch["agentSource"], arch["model"], arch["effort"], arch["modelSource"]),
                                 ("codex", "explicit", "gpt-6.3-astra", "xhigh",
                                  "project:agents.codex.architect"))

    @patch("scripts.status.read")
    def test_no_cross_agent_model_bleed(self, read):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            proj = root / "repo"
            proj.mkdir()
            cfg_home = root / "cfg"
            cache_home = root / "cache"
            self.write_json(cfg_home / "orca-link" / "models.json", {
                "defaults": {"architect": "codex"},
                "agents": {
                    "codex": {"architect": {"model": "gpt-6.3-astra", "effort": "high"}},
                    "pi": {"default": {"model": "deepseek/deepseek-v4.1-flash", "effort": "medium"}},
                },
            })
            with patch.dict(os.environ, {"XDG_CONFIG_HOME": str(cfg_home),
                                         "XDG_CACHE_HOME": str(cache_home)}):
                read.side_effect = [{"agents": [{"id": "pi"}]}, {"rateLimits": {}}]
                pi_arch = main(["--worktree", f"path:{proj}", "--role", "architect", "--agent", "pi"])["resolved"]
                self.assertEqual((pi_arch["agent"], pi_arch["model"], pi_arch["effort"], pi_arch["modelSource"]),
                                 ("pi", "deepseek/deepseek-v4.1-flash", "medium", "global:agents.pi.default"))

                read.side_effect = [{"agents": [{"id": "grok"}]}, {"rateLimits": {}}]
                grok_arch = main(["--worktree", f"path:{proj}", "--role", "architect", "--agent", "grok"])["resolved"]
                self.assertEqual((grok_arch["agent"], grok_arch["model"], grok_arch["effort"], grok_arch["modelSource"]),
                                 ("grok", None, None, "agent_default"))

    def test_shared_arch_exists_flag(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            proj = root / "repo"
            proj.mkdir()
            cache_home = root / "cache"
            with patch.dict(os.environ, {"XDG_CACHE_HOME": str(cache_home)}):
                before = shared_arch(str(proj))
                self.assertFalse(before["exists"])
                arch_file = Path(before["path"])
                arch_file.parent.mkdir(parents=True, exist_ok=True)
                arch_file.write_text("# Blueprint", encoding="utf-8")
                after = shared_arch(str(proj))
                self.assertTrue(after["exists"])
                self.assertEqual(after["path"], before["path"])

    @patch("scripts.status.read")
    def test_invalid_config_and_private_field_isolation(self, read):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            proj = root / "repo"
            proj.mkdir()
            cfg_home = root / "cfg"
            cache_home = root / "cache"
            cfg_file = cfg_home / "orca-link" / "models.json"
            bad_payloads = [
                "{broken json",
                {"defaults": {"unknown_role": "codex"}},
                {"agents": {"codex": {"default": {"effort": "high"}}}},
                {"agents": {"codex": {"default": {"model": "-bad-flag"}}}},
            ]
            with patch.dict(os.environ, {"XDG_CONFIG_HOME": str(cfg_home),
                                         "XDG_CACHE_HOME": str(cache_home)}):
                for bad in bad_payloads:
                    cfg_file.parent.mkdir(parents=True, exist_ok=True)
                    cfg_file.write_text(bad if isinstance(bad, str) else json.dumps(bad), encoding="utf-8")
                    read.side_effect = [{"agents": [{"id": "codex"}]}, {"rateLimits": {}}]
                    report = main(["--worktree", f"path:{proj}", "--role", "architect"])
                    self.assertIn("resolved", report.get("errors", {}))
                    self.assertIn("sharedArch", report)
                    self.assertEqual(report["installed"], ["codex"])

                self.write_json(cfg_file, {
                    "agents": {"codex": {"ultra": {"model": "secret-val", "effort": "high"}}},
                })
                read.side_effect = [{"agents": [{"id": "codex"}]}, {"rateLimits": {}}]
                slot_err = main(["--worktree", f"path:{proj}", "--role", "architect"])
                err = slot_err["errors"]["resolved"]
                self.assertEqual(err["code"], "invalid_global_config_slot")
                self.assertEqual(err["path"], str(cfg_file))
                self.assertEqual(err["agent"], "codex")
                self.assertEqual(err["slot"], "ultra")
                self.assertEqual(err["allowedSlots"], ["default", "deep", "explore", "architect", "review", "implement"])
                self.assertNotIn("secret-val", str(slot_err))

                self.write_json(cfg_file, {
                    "secret": "private",
                    "agents": {"codex": {"default": {"model": "gpt-6.2-sol", "secret": "private"}}},
                })
                read.side_effect = [{"agents": [{"id": "codex"}]}, {"rateLimits": {}}]
                clean = main(["--worktree", f"path:{proj}", "--role", "implement", "--agent", "codex"])
                self.assertNotIn("errors", clean)
                self.assertNotIn("private", str(clean))

    @patch("scripts.status.read")
    def test_role_arg_validation(self, read):
        with redirect_stderr(StringIO()):
            for args in [
                ["--worktree", "path:/order", "--agent", "codex"],
                ["--worktree", "path:/order", "--role", "unknown"],
                ["--worktree", "path:/order", "--role", "architect", "--agent", "-bad"],
                ["--worktree", "current", "--role", "architect"],
            ]:
                with self.assertRaises(SystemExit):
                    main(args)
        read.assert_not_called()


class DirectTests(unittest.TestCase):
    @patch("scripts.status.read")
    def test_named_skips_accounts_preserves_role(self, read):
        read.return_value = {"agents": [{"id": "pi"}, {"id": "other"}]}
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"XDG_CONFIG_HOME": tmp}):
            args = ["--worktree", "path:" + tmp, "--role", "implement", "--direct", "--agent"]
            report = main(args + ["pi"])
            self.assertTrue(report["available"])
            self.assertEqual(report["resolved"]["agent"], "pi")
            self.assertIn("# Role: Implement", report["rules"])
            self.assertNotIn("quota", report)
            self.assertNotIn("installed", report)
            read.assert_called_once_with("agent", "installed", "--environment", "local")
            self.assertFalse(main(args + ["unknown"])["available"])
            read.side_effect = RuntimeError("offline")
            self.assertEqual(main(args + ["pi"])["errors"], {"available": "offline"})

    def test_direct_requires_explicit_role_and_agent(self):
        with redirect_stderr(StringIO()), self.assertRaises(SystemExit):
            main(["--worktree", "path:/tmp", "--role", "review", "--direct"])


class LaunchArgsTests(unittest.TestCase):
    @patch("scripts.status.read")
    def test_neon_xhigh_only_changes_launch_flags(self, read):
        read.return_value = {"agents": [{"id": "antigravity"}], "rateLimits": {}}
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"XDG_CONFIG_HOME": tmp}):
            profile = {"model": "gemini-4-neon", "effort": "xhigh"}
            config = Path(tmp) / ".orca-link.json"
            data = json.dumps({"agents": {"antigravity": {"review": profile}}})
            config.write_text(data)
            args = ["--worktree", "path:" + tmp, "--role", "review", "--agent", "antigravity"]
            for flags in ([], ["--direct"]):
                report = main(args + flags)
                self.assertEqual(report["launchArgs"], ["--model", "gemini-4-neon-xhigh"])
                self.assertEqual({k: report["resolved"][k] for k in profile}, profile)
            self.assertEqual(config.read_text(), data)

    def test_no_cross_provider_rewrite_or_guessed_suffix(self):
        from scripts.status import launch_args

        for agent, model, effort in (("codex", "gemini-4-neon", "xhigh"),
                                     ("antigravity", "gemini-4-carbon", "xhigh"),
                                     ("antigravity", "gemini-4-neon", "low")):
            self.assertEqual(launch_args(dict(agent=agent, model=model, effort=effort)),
                             ["--model", model, "--effort", effort])
        self.assertEqual(launch_args(dict(agent="pi", model=None, effort=None)), [])
        self.assertEqual(launch_args(dict(agent="antigravity", model="gemini-4-neon-xhigh",
                                          effort=None)), ["--model", "gemini-4-neon-xhigh"])
