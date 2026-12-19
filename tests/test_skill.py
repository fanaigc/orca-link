"""Package checks. Never launch a worker or evaluate a command from Markdown."""

import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from urllib.parse import urlsplit

import yaml

from scripts.status import MODES, TIERS, ROLES, validate_config_data


ROOT = Path(__file__).resolve().parents[1]
SKILL = (ROOT / "SKILL.md").read_text(encoding="utf-8")
READMES = [ROOT / "README.md", ROOT / "README.zh-CN.md"]
CONTRIBUTING = (ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")
EXAMPLES = [line for doc in (SKILL, CONTRIBUTING) for line in doc.splitlines() if line.startswith("ORCA ")]


class PackageTests(unittest.TestCase):
    def test_discovery_and_picker(self):
        self.assertTrue(SKILL.startswith("---\n"))
        header, body = SKILL.removeprefix("---\n").split("\n---\n", 1)
        self.assertTrue(body.strip())
        meta = yaml.safe_load(header)
        self.assertEqual(meta["name"], "orca-link")
        self.assertEqual(meta["license"], "MIT")
        self.assertTrue(0 < len(meta["description"].strip()) <= 1024)

        picker = (ROOT / "agents/openai.yaml").read_text(encoding="utf-8")
        interface = yaml.safe_load(picker)["interface"]
        self.assertTrue(interface["display_name"].strip())
        self.assertTrue(25 <= len(interface["short_description"]) <= 64)
        self.assertIn("$" + meta["name"], interface["default_prompt"])

    def test_local_document_links(self):
        for doc in [*READMES, ROOT / "CONTRIBUTING.md", ROOT / "SKILL.md",
                    *(ROOT / "references").rglob("*.md")]:
            contents = doc.read_text(encoding="utf-8")
            for target in re.findall(r"\]\(([^)]+)\)", contents):
                url = urlsplit(target)
                if url.scheme or not url.path:
                    continue
                with self.subTest(doc=doc.name, target=target):
                    path = (doc.parent / url.path).resolve()
                    self.assertTrue(path.is_relative_to(ROOT) and path.exists())

    def test_install_instructions_agree(self):
        def snippets(doc):
            return re.findall(r"```sh\n(.*?)\n```", doc.read_text(encoding="utf-8"), re.S)

        english, chinese = map(snippets, READMES)
        self.assertTrue(english)
        self.assertEqual(english, chinese)

    def test_local_examples_pin_the_destination(self):
        # Otherwise a caller's ORCA_ENVIRONMENT could send the task elsewhere.
        self.assertTrue(EXAMPLES)
        for line in EXAMPLES:
            with self.subTest(line=line):
                args = shlex.split(line)
                self.assertEqual(args.count("--environment"), 1)
                self.assertEqual(args[args.index("--environment") + 1], "local")

    def test_cli_examples_match_installed_orca(self):
        default = "orca-ide" if sys.platform.startswith("linux") else "orca"
        if os.environ.get("ORCA_DEV_REPO_ROOT"):
            default = "orca-dev"
        cli = shutil.which(os.environ.get("ORCA_CLI_COMMAND") or default)
        if not cli:
            self.skipTest("Orca CLI not installed; no live CLI contract check")

        # Only these literal help calls are allowed, even for untrusted PRs.
        commands = [
            "status", "worktree current", "agent installed", "agent models", "search",
            "orchestration worker-list", "orchestration task-list", "orchestration worker-show",
            "orchestration brief", "orchestration worker-start", "orchestration send",
            "orchestration run-show", "orchestration run-use",
        ]
        for command in commands:
            with self.subTest(command=command):
                matches = [line for line in EXAMPLES if line.startswith(f"ORCA {command} ")]
                self.assertTrue(matches, "Missing CLI example")
                help_text = subprocess.check_output(
                    [cli, *command.split(), "--help"], text=True, timeout=15
                )
                supported = set(re.findall(r"--[a-z][a-z0-9-]*", help_text))
                for line in matches:
                    flags = {word for word in shlex.split(line) if word.startswith("--")}
                    self.assertFalse(flags - supported, f"Unknown options: {flags - supported}")

    def test_role_guides_and_example_model_config(self):
        for role in ROLES:
            guide = ROOT / "references" / "roles" / f"{role}.md"
            self.assertTrue(guide.is_file(), f"Missing role guide: {guide}")
            self.assertTrue(guide.read_text(encoding="utf-8").strip())

        example = json.loads((ROOT / "config/models.example.json").read_text(encoding="utf-8"))
        defaults, agents = validate_config_data(example, "example")
        self.assertFalse(defaults)
        self.assertTrue(agents)
        for slots in agents.values():
            self.assertEqual(set(slots), set(TIERS))
        for mode in MODES:
            self.assertTrue((ROOT / "references/modes" / f"{mode}.md").read_text().strip())
