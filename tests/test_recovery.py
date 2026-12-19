import unittest
from unittest.mock import patch

import _skill  # noqa: F401
from scripts.status import recover, workers


class RecoveryTests(unittest.TestCase):
    def resolve(self, links, *, scope="all", truncated=False, runs=None, same_title=False):
        rows = [dict(dispatchId=k, taskId="task_"+k, runId=(runs or {}).get(k, "run_a"))
                for k in links]
        tasks = [dict(id=r["taskId"], title="Refund" if i == 0 or runs or same_title else "repair")
                 for i, r in enumerate(rows)]
        def show(path, dispatch):
            return dict(next(r for r in rows if r["dispatchId"] == dispatch),
                        followUpOf=links[dispatch])
        with patch("scripts.status.workers", return_value=dict(items=rows, scope=scope,
                                                               truncated=truncated)), \
             patch("scripts.status.assignment", side_effect=show), \
             patch("scripts.status.read", return_value={"tasks": tasks}) as read:
            result = recover("/project", "refund")
            self.assertTrue(all(c.args[1] == "task-list" for c in read.call_args_list))
            return result

    def test_follow_up_changes_title_and_task_id(self):
        self.assertEqual(self.resolve({"old": None, "new": "old"})["head"]["dispatchId"], "new")

    def test_independent_chains_in_one_run(self):
        links = {"refund": None, "order": None, "next": "refund", "other": "order"}
        self.assertEqual(self.resolve(links)["head"]["dispatchId"], "next")
        self.assertNotIn("head", self.resolve(links, same_title=True))
        self.assertNotIn("head", self.resolve({"a": None, "b": None}, same_title=True))

    def test_ambiguous_or_incomplete_never_selects(self):
        for links in ({"a": "missing"}, {"a": "b", "b": "a"},
                      {"a": None, "b": "a", "c": "a"}, {"a": None, "b": "b"}):
            self.assertNotIn("head", self.resolve(links))
        self.assertNotIn("head", self.resolve({"a": None}, scope="bound"))
        self.assertNotIn("head", self.resolve({"a": None}, truncated=True))
        self.assertNotIn("head", self.resolve({"a": None, "b": None}, runs={"b":"run_b"}))

    def test_cross_worktree_retry_never_selects_stale_failed_or_completed_head(self):
        for prior_status in ("failed", "completed"):
            worker_rows = [
                {
                    "runId": "run_r",
                    "taskId": "task_2",
                    "dispatchId": "ctx_2",
                    "dispatchStatus": "completed",
                    "projection": {
                        "host": {"kind": "local"},
                        "workspace": {"id": "repo::/child"},
                        "provider": {"id": "pi", "model": "m"},
                    },
                },
                {
                    "runId": "run_r",
                    "taskId": "task_1",
                    "dispatchId": "ctx_1",
                    "dispatchStatus": prior_status,
                    "projection": {
                        "host": {"kind": "local"},
                        "workspace": {"id": "repo::/main"},
                        "provider": {"id": "pi", "model": "m"},
                    },
                },
            ]
            with patch(
                "scripts.status.read",
                side_effect=[
                    {"workers": worker_rows, "page": {}, "scope": {"source": "all"}},
                    {"tasks": [{"id": "task_1", "title": "Refund"}]},
                ],
            ):
                page = workers("/main", None)
                self.assertEqual(page["crossWorktreeRuns"], ["run_r"])

            with patch(
                "scripts.status.read",
                side_effect=[
                    {"workers": worker_rows, "page": {}, "scope": {"source": "all"}},
                    {"tasks": [{"id": "task_1", "title": "Refund"}]},
                ],
            ):
                result = recover("/main", "refund")
                self.assertNotIn("head", result)
                self.assertTrue(result["crossWorktree"])
                self.assertIn("hint", result)

    def test_failed_head_is_not_auto_selected(self):
        rows = [{"dispatchId": "ctx_1", "taskId": "task_1", "runId": "run_a"}]
        tasks = [{"id": "task_1", "title": "Refund"}]
        failed_assignment = {"runId": "run_a", "taskId": "task_1", "dispatchId": "ctx_1",
                             "followUpOf": None, "status": "failed"}
        with patch("scripts.status.workers", return_value={"items": rows, "scope": "all", "truncated": False}), \
             patch("scripts.status.assignment", return_value=failed_assignment), \
             patch("scripts.status.read", return_value={"tasks": tasks}):
            result = recover("/project", "refund")
            self.assertNotIn("head", result)
            self.assertIn("hint", result)
