import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from scripts.status import main, shared_arch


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
            args = ["--worktree", f"path:{root}", "--role", "architect", "--new-task"]
            with patch("scripts.status.read", return_value={"agents": [], "rateLimits": {}}):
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
            self.assertFalse(shared_arch(str(root))["exists"])

    def test_reject_unsafe_or_case_ambiguous_keys(self):
        for key in ("", "..", "a/b", "A", "-key", "a"*65):
            with self.assertRaises(ValueError):
                shared_arch("/tmp", key)
