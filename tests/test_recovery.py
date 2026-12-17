import unittest
from unittest.mock import patch

from scripts.status import recover


class RecoveryTests(unittest.TestCase):
    def resolve(self, links, *, scope="all", truncated=False, runs=None):
        rows = [dict(dispatchId=k, taskId="task_"+k, runId=(runs or {}).get(k, "run_a"))
                for k in links]
        tasks = [dict(id=r["taskId"], title="Refund" if i == 0 or runs else "repair")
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

    def test_ambiguous_or_incomplete_never_selects(self):
        for links in ({"a": "missing"}, {"a": "b", "b": "a"}, {"a": None, "b": None},
                      {"a": None, "b": "a", "c": "a"}, {"a": None, "b": "b"}):
            self.assertNotIn("head", self.resolve(links))
        self.assertNotIn("head", self.resolve({"a": None}, scope="bound"))
        self.assertNotIn("head", self.resolve({"a": None}, truncated=True))
        self.assertNotIn("head", self.resolve({"a": None, "b": None}, runs={"b":"run_b"}))
