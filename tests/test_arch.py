from contextlib import redirect_stderr
import hashlib
from io import StringIO
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import _skill  # noqa: F401
from scripts.status import MODES, main, shared_arch


class BlueprintTests(unittest.TestCase):
    def test_linked_git_metadata_and_parallel_designs(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"XDG_CACHE_HOME": tmp}):
            root = Path(tmp) / "main repo"
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            # Minimal linked-checkout metadata; exercise actual git rev-parse.
            linked = Path(tmp) / "linked"
            linked.mkdir()
            meta = root / ".git/worktrees/linked"
            meta.mkdir(parents=True)
            (meta / "commondir").write_text("../..\n")
            (meta / "HEAD").write_text("ref: refs/heads/topic\n")
            (linked / ".git").write_text(f"gitdir: {meta}\n")
            args = ["--worktree", f"path:{root}", "--mode", "spec", "--agent", "codex", "--new-task"]
            with patch("scripts.status.read", return_value={"agents": [{"id": "codex"}]}):
                a, b = [main(args)["sharedArch"] for _ in range(2)]
            self.assertNotEqual(a["path"], b["path"])
            for design in (a, b):
                path = Path(design["path"])
                self.assertFalse(path.parent.exists())
                path.parent.mkdir(parents=True)
                path.write_text(design["task"])
            for design in (a, b):
                recovered = shared_arch(str(linked), design["task"])
                self.assertEqual(recovered["path"], design["path"])
                self.assertEqual(Path(recovered["path"]).read_text(), design["task"])
                pinned = design["task"] + "@" + recovered["revision"]
                self.assertEqual(main(["--worktree", f"path:{root}", "--task", pinned]),
                                 {"sharedArch": recovered})

    def test_reject_unsafe_or_case_ambiguous_keys(self):
        for key in (None, "", "..", "a/b", "A", "-key", "a" * 65):
            with self.assertRaises(ValueError):
                shared_arch("/tmp", key)


class HandoffTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "refund service"
        self.root.mkdir()
        env = patch.dict(os.environ, {"XDG_CACHE_HOME": str(self.root / "local cache"),
                                      "XDG_CONFIG_HOME": tmp.name})
        env.start()
        self.addCleanup(env.stop)
        self.project = ["--worktree", f"path:{self.root}"]
        self.lookup = patch("scripts.status.read")
        self.read = self.lookup.start()
        self.addCleanup(self.lookup.stop)
        self.read.return_value = {"agents": [{"id": "custom-cli"}, {"id": "pi"}]}

    def plan(self):
        spec = main(self.project + ["--new-task"])["sharedArch"]
        path = Path(spec["path"])
        self.assertFalse(path.parent.exists())
        path.parent.mkdir(parents=True)
        return spec["task"], path

    def test_direct_work_has_no_implicit_document(self):
        for mode in MODES:
            report = main(self.project + ["--mode", mode, "--agent", "custom-cli"])
            self.assertEqual(report["resolved"]["agent"], "custom-cli")
            self.assertEqual(report["mode"], mode)
            self.assertNotIn("sharedArch", report)
            self.assertNotIn("Spec:", report["rules"])

    def test_one_spec_multiple_modes_and_pinned_revision(self):
        start = main(self.project + ["--mode", "spec", "--agent", "custom-cli", "--new-task"])
        spec = start["sharedArch"]
        key, path = spec["task"], Path(spec["path"])
        self.assertIn(key, start["rules"])
        self.assertIn(str(path), start["rules"])
        self.assertFalse(path.parent.exists())
        # Simulate an author, not the lookup helper, creating and revising the design.
        path.parent.mkdir(parents=True)
        path.write_bytes("同一商户重复退款 → 只退款一次。\n".encode())
        self.read.reset_mock()
        first = main(self.project + ["--task", key])["sharedArch"]
        self.read.assert_not_called()
        self.assertEqual(first["revision"], hashlib.sha256(path.read_bytes()).hexdigest()[:12])
        base = key + "@" + first["revision"]
        worker = ["--agent", "custom-cli", "--task", base]
        for mode in MODES:
            report = main(self.project + worker + ["--mode", mode])
            guide = Path(__file__).resolve().parents[1] / "skills" / "orca-link" / "references" / "modes" / f"{mode}.md"
            self.assertEqual(report["rules"].rsplit("\n", 1)[0], guide.read_text().strip())
            self.assertEqual(report["sharedArch"], first)
            self.assertIn(base, report["rules"])
            self.assertIn(str(path), report["rules"])
            self.assertNotIn("同一商户", str(report))
        self.assertEqual(self.read.call_count, 3)
        for call in self.read.call_args_list:
            self.assertEqual(call.args, ("agent", "installed", "--environment", "local"))

        path.write_bytes(path.read_bytes() + b"Different merchants: independent.\n")
        self.read.reset_mock()
        implement = ["--agent", "pi", "--mode", "code", "--task"]
        stale = main(self.project + implement + [base])
        self.assertEqual(stale["errors"], {"sharedArch": "spec_revision_changed"})
        self.assertNotIn("rules", stale)
        self.read.assert_not_called()
        second = main(self.project + ["--task", key])["sharedArch"]
        self.assertNotEqual(second["revision"], first["revision"])
        current = main(self.project + implement + [key + "@" + second["revision"]])
        self.assertEqual(current["sharedArch"]["path"], str(path))
        self.assertEqual(current["resolved"]["agent"], "pi")
        self.assertIn(second["revision"], current["rules"])
        self.assertNotIn(first["revision"], current["rules"])

    def test_missing_invalid_or_colliding_specs_never_create_a_brief(self):
        key, path = self.plan()
        args = self.project + ["--mode", "code", "--agent", "pi", "--task", key]
        with redirect_stderr(StringIO()), self.assertRaises(SystemExit):
            main(args)
        pinned = self.project + ["--task", key]
        self.assertEqual(main(pinned)["errors"]["sharedArch"], "missing_spec")
        for data in (b" \t\n", b"\xef\xbb\xbf", b"\xff\xfe", b"abc\x00def"):
            path.write_bytes(data)
            result = main(pinned)
            self.assertIn("sharedArch", result["errors"])
            self.assertNotIn("rules", result)
            self.assertEqual(path.read_bytes(), data)
        path.write_bytes(b"Keep me")
        with patch("scripts.status.secrets.token_hex", return_value=key):
            collision = main(self.project + ["--mode", "spec", "--agent", "custom-cli", "--new-task"])
            self.assertEqual(collision["errors"]["sharedArch"], "spec_key_in_use")
            self.assertEqual(path.read_bytes(), b"Keep me")
        other_key, other_path = self.plan()
        other_path.symlink_to(path)
        self.assertEqual(main(self.project + ["--task", other_key])["errors"]["sharedArch"],
                         "expected_regular_spec_file")
        self.read.assert_not_called()

    def test_reject_ambiguous_or_unscoped_requests_before_lookups(self):
        for args in (["--task", "key"], self.project + ["--task", "key@"],
                     self.project + ["--task", "key@12notarevision"],
                     self.project + ["--task", "key", "--dispatch", "ctx_1"],
                     self.project + ["--new-task", "--mode", "readonly", "--agent", "pi"],
                     self.project + ["--new-task", "--mode", "code", "--agent", "pi"],
                     self.project + ["--task", "key", "--new-task"]):
            with self.subTest(args=args), redirect_stderr(StringIO()), self.assertRaises(SystemExit):
                main(args)
        self.read.assert_not_called()
