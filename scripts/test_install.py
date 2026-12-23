#!/usr/bin/env python3
"""Tests for the installer, in throwaway folders and with a stand-in for the claude command. Run: python3 test_install.py"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLAUDE = """#!/bin/sh
echo "$*" >> "$HOME/calls"
case "$*" in *list*) cat "$HOME/there" 2>/dev/null ;; *install*) [ ! -e "$HOME/broken" ] ;; esac
"""

class Install(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()
        self.at = self.home / ".claude"
        self.write("cli/claude", CLAUDE).chmod(0o755)
        self.env = {**os.environ, "HOME": str(self.home), "PATH": f"{self.home / 'cli'}:{os.environ['PATH']}", "PYTHONDONTWRITEBYTECODE": "1"}

    def write(self, path, text="x"):
        path = self.home / path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return path

    def go(self, *args):
        return subprocess.run([ROOT / "install.sh", *args], capture_output=True, text=True, env=self.env, stdin=subprocess.DEVNULL, timeout=60)

    def conf(self):
        return json.loads((self.at / "settings.json").read_text())

    def test_a_first_install_and_a_second(self):
        r = self.go("--yes", "--model", "opus")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("plugin install kit@harness-kit", (self.home / "calls").read_text())
        self.assertEqual((self.at / "CLAUDE.md").read_text().count("/kit/global-CLAUDE.md"), 1)
        self.assertEqual((self.conf()["model"], self.conf()["outputStyle"]), ("opus", "kit:Concise"))
        self.assertNotIn("hooks", self.conf())
        self.assertTrue((self.at / "bin" / "dev").exists())
        self.write("there", "harness-kit kit@harness-kit")
        self.assertIn("Nothing to add or update", self.go("--yes").stdout)

    def test_looking_changes_nothing(self):
        self.assertEqual(self.go("--dry-run").returncode, 0)
        self.assertNotEqual(self.go().returncode, 0)  # not a terminal, and no --yes
        self.assertFalse(self.at.exists())

    def test_what_the_person_wrote_stays(self):
        self.write(".claude/CLAUDE.md", "# Mine\n\n## Naming\nShort.\n")
        self.write(".claude/settings.json", json.dumps({"effortLevel": "medium", "permissions": {"deny": ["Read(x)"]},
                                                        "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "~/.claude/hooks/mine.sh"}]}]}}))
        self.write(".claude/agents/builder.md", "my own builder")
        r = self.go("--yes")
        self.assertIn("KEEP     agents/builder.md", r.stdout)
        self.assertEqual((self.at / "agents" / "builder.md").read_text(), "my own builder")
        self.assertTrue((self.at / "CLAUDE.md").read_text().startswith("# Mine\n\n## Naming\nShort.\n"))
        self.assertEqual(self.conf()["effortLevel"], "medium")
        self.assertIn("Read(x)", self.conf()["permissions"]["deny"])
        self.assertIn("mine.sh", json.dumps(self.conf()["hooks"]))

    def test_copies_of_an_earlier_version_move_to_the_backup(self):
        old = {"agents/scout.md": "kit/agents/scout.md", "hooks/guard_shell.py": "kit/hooks/guard_shell.py", "skills/graph/SKILL.md": "kit/skills/graph/SKILL.md"}
        for to, at in old.items():
            first = subprocess.run(["git", "-C", ROOT, "log", "--diff-filter=A", "--format=%H", "--", at], capture_output=True, text=True).stdout.split()[-1]
            self.write(f".claude/{to}", subprocess.run(["git", "-C", ROOT, "show", f"{first}:{at}"], capture_output=True, text=True).stdout)
        self.write(".claude/settings.json", json.dumps({"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [
            {"type": "command", "command": "~/.claude/hooks/guard_shell.py"}, {"type": "command", "command": "~/.claude/hooks/mine.sh"}]}]}}))
        self.write(".claude/CLAUDE.md", "Mine\n<!-- claude-code-harness-kit:start -->\n## Writing\nOld.\n<!-- claude-code-harness-kit:end -->\nMine too\n")
        r = self.go("--yes")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        backup = next((self.at / "backups").iterdir())
        for to in old:
            self.assertFalse((self.at / to).exists(), to)
            self.assertTrue((backup / to).exists(), to)
        self.assertEqual([h["command"] for h in self.conf()["hooks"]["PreToolUse"][0]["hooks"]], ["~/.claude/hooks/mine.sh"])
        page = (self.at / "CLAUDE.md").read_text()
        self.assertNotIn("Old.", page)
        self.assertTrue(page.startswith("Mine\n") and page.endswith("Mine too\n"))

    def test_without_the_plugin_nothing_old_leaves(self):
        self.write("broken")
        self.write(".claude/hooks/guard_shell.py", (ROOT / "kit/hooks/guard_shell.py").read_text())
        before = json.dumps({"hooks": {"PreToolUse": [{"hooks": [{"type": "command", "command": "~/.claude/hooks/guard_shell.py"}]}]}})
        self.write(".claude/settings.json", before)
        self.assertNotEqual(self.go("--yes").returncode, 0)
        self.assertEqual((self.at / "settings.json").read_text(), before)
        self.assertTrue((self.at / "hooks" / "guard_shell.py").exists())

    def test_the_guards_stay_when_the_settings_stay(self):
        self.write(".claude/hooks/guard_shell.py", (ROOT / "kit/hooks/guard_shell.py").read_text())
        self.go("--yes", "--no-settings")
        self.assertTrue((self.at / "hooks" / "guard_shell.py").exists())

    def test_a_settings_file_it_cannot_read_stops_it(self):
        self.write(".claude/settings.json", "{")
        r = self.go("--yes")
        self.assertIn("not valid JSON", r.stderr)
        self.assertNotIn("install kit", (self.home / "calls").read_text())

if __name__ == "__main__":
    unittest.main()
