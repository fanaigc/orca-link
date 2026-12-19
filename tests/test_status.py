from contextlib import redirect_stderr
from io import StringIO
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import _skill  # noqa: F401
from scripts.status import launch_args, main, quotas, snapshot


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
            info = dict(updatedAt=100 - age, weekly=dict(usedPercent=used, resetsAt=100 + reset))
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
                "projection": {"host": {"kind": host}, "workspace": {"id": "repo::" + path},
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
            self.assertEqual(args[args.index("--environment") + 1], "local")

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


class TierResolutionTests(unittest.TestCase):
    @staticmethod
    def write_json(path, data):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data), encoding="utf-8")

    @patch("scripts.status.read")
    def test_zero_config_default_and_no_account_scan(self, read):
        read.return_value = {"agents": [{"id": "codex"}]}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            proj = root / "repo"
            proj.mkdir()
            cfg_home = root / "cfg"
            with patch.dict(os.environ, {"XDG_CONFIG_HOME": str(cfg_home)}):
                report = main(["--worktree", f"path:{proj}", "--mode", "spec", "--agent", "codex"])
            self.assertNotIn("errors", report)
            self.assertEqual(report["resolved"], {
                "agent": "codex",
                "tier": "default",
                "modelSource": "agent_default",
                "model": None,
                "effort": None,
            })
            self.assertEqual(report["launchArgs"], [])
            self.assertTrue(report["available"])
            self.assertNotIn("quota", report)
            read.assert_called_once_with("agent", "installed", "--environment", "local")

    @patch("scripts.status.read")
    def test_global_project_merge_and_no_cross_agent_bleed(self, read):
        read.return_value = {"agents": [{"id": "codex"}, {"id": "pi"}]}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            proj = root / "repo"
            proj.mkdir()
            cfg_home = root / "cfg"
            self.write_json(cfg_home / "orca-link" / "models.json", {
                "agents": {
                    "codex": {
                        "default": {"model": "codex-std", "effort": "medium"},
                        "deep": {"model": "codex-deep", "effort": "high"},
                    },
                },
            })
            self.write_json(proj / ".orca-link.json", {
                "agents": {
                    "codex": {"deep": {"model": "codex-proj-deep", "effort": "xhigh"}},
                },
            })
            with patch.dict(os.environ, {"XDG_CONFIG_HOME": str(cfg_home)}):
                codex_def = main(["--worktree", f"path:{proj}", "--mode", "code", "--agent", "codex"])["resolved"]
                self.assertEqual((codex_def["model"], codex_def["effort"], codex_def["modelSource"]),
                                 ("codex-std", "medium", "global:agents.codex.default"))

                codex_deep = main(["--worktree", f"path:{proj}", "--mode", "readonly",
                                   "--agent", "codex", "--tier", "deep"])["resolved"]
                self.assertEqual((codex_deep["model"], codex_deep["effort"], codex_deep["modelSource"]),
                                 ("codex-proj-deep", "xhigh", "project:agents.codex.deep"))

                pi_def = main(["--worktree", f"path:{proj}", "--mode", "code", "--agent", "pi"])["resolved"]
                self.assertEqual((pi_def["model"], pi_def["effort"], pi_def["modelSource"]),
                                 (None, None, "agent_default"))

                pi_deep = main(["--worktree", f"path:{proj}", "--mode", "code", "--agent", "pi", "--tier", "deep"])
                self.assertEqual(pi_deep["errors"]["resolved"], "deep_not_configured")

    @patch("scripts.status.read")
    def test_invalid_config_and_private_field_isolation(self, read):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            proj = root / "repo"
            proj.mkdir()
            cfg_home = root / "cfg"
            cfg_file = cfg_home / "orca-link" / "models.json"
            bad_payloads = [
                "{broken json",
                {"defaults": {"review": "codex"}},
                {"agents": {"codex": {"default": {"effort": "high"}}}},
                {"agents": {"codex": {"default": {"model": "-bad-flag"}}}},
            ]
            with patch.dict(os.environ, {"XDG_CONFIG_HOME": str(cfg_home)}):
                for bad in bad_payloads:
                    cfg_file.parent.mkdir(parents=True, exist_ok=True)
                    cfg_file.write_text(bad if isinstance(bad, str) else json.dumps(bad), encoding="utf-8")
                    report = main(["--worktree", f"path:{proj}", "--mode", "spec", "--agent", "codex"])
                    self.assertIn("resolved", report.get("errors", {}))
                    read.assert_not_called()

                self.write_json(cfg_file, {
                    "agents": {"codex": {"architect": {"model": "secret-val", "effort": "high"}}},
                })
                slot_err = main(["--worktree", f"path:{proj}", "--mode", "spec", "--agent", "codex"])
                err = slot_err["errors"]["resolved"]
                self.assertEqual(err["code"], "invalid_global_config_slot")
                self.assertEqual(err["path"], str(cfg_file))
                self.assertEqual(err["agent"], "codex")
                self.assertEqual(err["slot"], "architect")
                self.assertEqual(err["allowedSlots"], ["default", "deep"])
                self.assertNotIn("secret-val", str(slot_err))

                self.write_json(cfg_file, {
                    "secret": "private",
                    "agents": {"codex": {"default": {"model": "codex-std", "secret": "private"}}},
                })
                read.return_value = {"agents": [{"id": "codex"}]}
                clean = main(["--worktree", f"path:{proj}", "--mode", "code", "--agent", "codex"])
                self.assertNotIn("errors", clean)
                self.assertNotIn("private", str(clean))

    @patch("scripts.status.read")
    def test_mode_arg_validation(self, read):
        with redirect_stderr(StringIO()):
            for args in [
                ["--worktree", "path:/order", "--agent", "codex"],
                ["--worktree", "path:/order", "--mode", "unknown", "--agent", "codex"],
                ["--worktree", "path:/order", "--mode", "spec", "--agent", "-bad"],
                ["--worktree", "current", "--mode", "spec", "--agent", "codex"],
                ["--worktree", "path:/order", "--role", "architect", "--agent", "codex"],
                ["--worktree", "path:/order", "--mode", "code", "--agent", "codex", "--direct"],
            ]:
                with self.assertRaises(SystemExit):
                    main(args)
        read.assert_not_called()


class LaunchArgsTests(unittest.TestCase):
    def test_generic_passthrough_without_provider_hardcoding(self):
        for agent, model, effort in (("codex", "gemini-4-neon", "xhigh"),
                                     ("antigravity", "gemini-4-neon", "xhigh"),
                                     ("antigravity", "gemini-4-carbon", "xhigh"),
                                     ("antigravity", "gemini-4-neon", "low")):
            self.assertEqual(launch_args(dict(agent=agent, model=model, effort=effort)),
                             ["--model", model, "--effort", effort])
        self.assertEqual(launch_args(dict(agent="pi", model=None, effort=None)), [])
        self.assertEqual(launch_args(dict(agent="antigravity", model="gemini-4-neon-xhigh",
                                          effort=None)), ["--model", "gemini-4-neon-xhigh"])
