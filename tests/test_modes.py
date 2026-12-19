"""Exercise new launches and offline follow-ups without sending work."""
from contextlib import redirect_stderr
from io import StringIO
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import _skill  # noqa: F401
from scripts import config, status


class ModeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        env = patch.dict(os.environ, XDG_CONFIG_HOME=tmp.name, XDG_CACHE_HOME=tmp.name)
        env.start()
        self.addCleanup(env.stop)
        cli = patch("scripts.status.read", return_value={"agents": [{"id": "antigravity"}]})
        self.read = cli.start()
        self.addCleanup(cli.stop)
        self.base = ["--worktree", "path:" + tmp.name]
        self.project = self.root / ".orca-link.json"
        self.normal = {"model": "gemini-4-neon", "effort": "low"}
        self.deep = dict(self.normal, effort="xhigh")

    def profiles(self, **slots):
        self.project.write_text(json.dumps({"agents": {"antigravity": slots}}))

    def launch(self, mode, tier, *extra):
        return status.main(self.base + ["--agent", "antigravity", "--mode", mode,
                                        "--tier", tier, *extra])

    def test_modes_do_not_change_model_or_scan_accounts(self):
        self.profiles(default=self.normal, deep=self.deep)
        for mode in status.MODES:
            for tier, flags in (("default", ["--model", "gemini-4-neon", "--effort", "low"]),
                                ("deep", ["--model", "gemini-4-neon", "--effort", "xhigh"])):
                result = self.launch(mode, tier)
                self.assertTrue(result["available"])
                self.assertEqual(result["launchArgs"], flags)
                self.assertEqual(result["mode"], mode)
                self.assertNotIn("sharedArch", result)
                self.assertEqual(self.read.call_args.args, ("agent", "installed", "--environment", "local"))
        self.assertEqual(self.read.call_count, 6)

    def test_unconfigured_deep_and_legacy_config_rejection(self):
        self.assertEqual(self.launch("code", "default")["launchArgs"], [])
        self.profiles(default=self.normal)
        self.assertEqual(self.launch("code", "deep")["errors"]["resolved"], "deep_not_configured")

        self.profiles(architect=self.deep, review=self.deep)
        slot_err = self.launch("spec", "deep")["errors"]["resolved"]
        self.assertEqual(slot_err["code"], "invalid_project_config_slot")
        self.assertEqual(slot_err["allowedSlots"], ["default", "deep"])

        self.project.write_text(json.dumps({"defaults": {"review": "pi"}}))
        defaults_err = self.launch("readonly", "default")["errors"]["resolved"]
        self.assertEqual(defaults_err["code"], "invalid_project_config_defaults")
        self.assertEqual(defaults_err["reason"], "legacy_defaults_removed")

    def test_explicit_override_and_combined_model_id_passthrough(self):
        self.profiles(default=self.normal, deep={"model": "gemini-4-neon-xhigh"})
        self.assertEqual(self.launch("readonly", "deep")["launchArgs"], ["--model", "gemini-4-neon-xhigh"])

        before = self.project.read_bytes()
        args = self.base + ["--agent", "antigravity", "--mode", "readonly",
                            "--model", "gemini-4-neon", "--effort", "xhigh"]
        self.assertEqual(status.main(args)["launchArgs"], ["--model", "gemini-4-neon", "--effort", "xhigh"])
        self.assertEqual(before, self.project.read_bytes())
        with redirect_stderr(StringIO()), self.assertRaises(SystemExit):
            status.main(args + ["--tier", "default"])

    def test_offline_followup_never_resolves_a_model_or_reuses_old_rights(self):
        self.project.write_text("invalid config must not be needed")
        follow = self.base + ["--followup", "--mode"]
        fresh = status.main(follow + ["spec", "--new-task"])["sharedArch"]
        path = Path(fresh["path"])
        path.parent.mkdir(parents=True)
        path.write_text("first")
        key = fresh["task"]
        rev = status.main(self.base + ["--task", key])["sharedArch"]["revision"]
        args = ["--task", key + "@" + rev]
        for mode in status.MODES:
            r = status.main(follow + [mode] + args)
            self.assertEqual(set(r), {"mode", "rules", "sharedArch"})
            self.assertEqual("spec read only" in r["rules"], mode != "spec")
            self.assertEqual("after saving" in r["rules"], mode == "spec")
        path.write_text("second")
        stale = status.main(follow + ["code"] + args)
        self.assertEqual(stale["errors"]["sharedArch"], "spec_revision_changed")
        self.assertNotIn("rules", stale)
        self.read.assert_not_called()

    def test_invalid_combinations(self):
        for extra in (["--mode", "readonly", "--new-task"], ["--tier", "deep"],
                      ["--mode", "code", "--tier", "deep", "--followup"],
                      ["--mode", "spec", "--followup", "--agent", "pi"],
                      ["--mode", "code", "--followup", "--task", "unversioned"],
                      ["--mode", "code", "--role", "implement"],
                      ["--mode", "code", "--agent", "pi", "--direct"]):
            with redirect_stderr(StringIO()), self.assertRaises(SystemExit):
                status.main(self.base + extra)
        self.read.assert_not_called()

    def test_config_roundtrip_and_project_override(self):
        global_file = self.root / "orca-link/models.json"
        global_file.parent.mkdir()
        global_file.write_text(json.dumps({"agents": {"antigravity": {"default": self.normal}}}))
        self.read.return_value = {"models": [{"id": "gemini-4-neon",
                                              "efforts": [{"value": "xhigh"}]}]}
        result = config.main(["set", "--agent", "antigravity", "--slot", "deep",
                              "--model", "gemini-4-neon", "--effort", "xhigh"])
        self.assertTrue(result["ok"], result)
        data = json.loads(global_file.read_text())
        self.assertEqual(data["agents"]["antigravity"]["default"], self.normal)
        self.assertEqual(data["agents"]["antigravity"]["deep"], self.deep)
        self.profiles(deep={"model": "local"})
        resolved = status.resolve_tier(str(self.root), "antigravity", "deep")
        self.assertEqual((resolved["model"], resolved["effort"]), ("local", None))
        with self.assertRaisesRegex(RuntimeError, "deep_not_configured"):
            status.resolve_tier(str(self.root), "pi", "deep")
