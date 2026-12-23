#!/usr/bin/env python3
"""Tests for the setup's guards, hooks and scripts, in throwaway folders. Run: python3 test_setup.py [-k name]"""
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
HOOKS = Path(__file__).resolve().parent
BIN = HOOKS.parent / "bin"

class Setup(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()
        (self.home / ".claude" / "bin").mkdir(parents=True)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("HEAVY", "CLEAN", "SYNC", "SETUP"))}
        self.env |= {"HOME": str(self.home), "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "me@x.y",
                     "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "me@x.y", "PYTHONDONTWRITEBYTECODE": "1"}

    def run_it(self, *args, given=None, cwd=None, **env):
        return subprocess.run([str(a) for a in args], input=json.dumps(given) if given is not None else None, capture_output=True,
                              text=True, cwd=cwd or self.home, env={**self.env, **env}, timeout=60)

    def write(self, path, text="x"):
        path = self.home / path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return path

    def repo(self, name, branches=("main",)):
        path = self.home / name
        path.mkdir(parents=True)
        self.run_it("git", "init", "-q", "-b", "main", cwd=path)
        self.run_it("git", "commit", "-q", "--allow-empty", "-m", "one", cwd=path)
        for b in branches:
            self.run_it("git", "update-ref", f"refs/remotes/origin/{b}", "HEAD", cwd=path)
        return path

class Guards(Setup):
    def shell(self, command, cwd=None):
        return self.run_it(HOOKS / "guard_shell.py", given={"tool_input": {"command": command}, "cwd": str(cwd or self.home)})

    def check(self, refused, allowed, cwd=None):
        for wanted, commands in ((2, refused), (0, allowed)):
            for c in commands:
                with self.subTest(c):
                    r = self.shell(c, cwd)
                    self.assertEqual(r.returncode, wanted, r.stderr or "was let through")

    def test_commands_that_lose_work(self):
        self.check(["git push --force", "git push -f origin x", "git push origin +x", "git -C a push --force-with-lease", "git reset --hard HEAD~1",
                    "git clean -fd", "git stash drop", "git stash clear", "git push --no-verify", "gh repo delete a/b", "cd x && git reset --hard",
                    "bash -c 'git reset --hard'"],
                   ["git push -u origin fix/one", "git reset --soft HEAD~1", "git clean -n", "git stash list", "git status",
                    "git commit -m 'never use git reset --hard here'", "grep -rn 'git push --force' docs", "echo 'git clean -fd'",
                    "cat > a.md <<'EOF'\ngit reset --hard\nEOF"])

    def test_the_chrome_app_and_the_mac_s_language(self):
        self.write("shots.py", "browser.launch(channel=" + "'chrome')")
        self.write("own.py", "browser.launch()")
        self.check(["open -a 'Google Chrome' x.html", "'/Applications/Google Chrome.app" + "/Contents/MacOS/Google Chrome' --headless",
                    "python3 shots.py", "defaults write -g AppleLanguages '(ar)'", "defaults write NSGlobalDomain AppleLocale ar"],
                   ["open x.html", "python3 own.py", "defaults read -g AppleLanguages", "defaults write com.example.app Key 1",
                    "xcrun simctl spawn booted defaults write -g AppleLanguages '(ar)'"])

    def test_heavy_jobs_go_through_the_queue(self):
        self.write(".claude/bin/heavy")
        self.check(["xcodebuild -scheme App build", "cd android && ./gradlew assembleDebug", "FOO=1 ./gradlew testDebugUnitTest", "Blender -b file.blend -a"],
                   ["~/.claude/bin/heavy xcodebuild -scheme App build", "~/.claude/bin/heavy ./gradlew test", "xcodebuild -list", "xcodebuild -version",
                    "./gradlew --stop", "./gradlew tasks", "grep xcodebuild Makefile", "flutter analyze"])

    def test_without_the_queue_nothing_changes(self):
        self.check([], ["xcodebuild -scheme App build", "xcrun simctl create Test x"])

    def test_devices(self):
        self.write(".claude/bin/device")
        self.check(["xcrun simctl create Test iPhone-18", "xcrun simctl erase all", "xcrun simctl delete ABC", "avdmanager create avd -n x",
                    "rm -rf ~/.android/avd/x.avd"],
                   ["xcrun simctl list", "xcrun simctl boot ABC", "~/.claude/bin/device list", "emulator -list-avds"])

    def test_main_is_moved_by_a_release_where_develop_exists(self):
        two, one = self.repo("two", ("main", "develop")), self.repo("one")
        self.check(["git push origin main", "git push", "git push origin HEAD:main", "git push origin HEAD:refs/heads/main"],
                   ["git push origin develop", "git push origin v1.0"], cwd=two)
        self.check([], ["git push origin main", "git push"], cwd=one)
        self.check([f"git -C {two} push origin main", f"cd {two} && git push"], [f"git -C {one} push origin main"])

    def test_pull_requests_go_through_the_gate(self):
        repo = self.repo("app")
        self.write("app/scripts/gate.py")
        (repo / "android").mkdir()
        self.check(["gh pr create --fill", "gh pr merge 3", "cd android && gh pr merge 3", "gh pr ready 3"],
                   ["gh pr create --draft --fill", "gh pr view 3", "gh pr list", "scripts/gate.py merge 3"], cwd=repo)
        self.check([], ["gh pr create --fill", "gh pr merge 3"])

    def test_generated_files(self):
        self.write("app/project.yml")
        made = self.write("app/Made.swift", "// Code generated by a tool. DO NOT EDIT.\n")
        own = self.write("app/Own.swift", "import Foundation\n")
        for path, wanted in ((made, 2), (own, 0), (self.home / "app/App.xcodeproj/project.pbxproj", 2), (self.home / "app/build.g.dart", 2),
                             (self.home / "app/package-lock.json", 2), (self.home / "app/New.kt", 0)):
            with self.subTest(path.name):
                self.assertEqual(self.run_it(HOOKS / "guard_files.py", given={"tool_input": {"file_path": str(path)}}).returncode, wanted)

class Builder(Setup):
    def setUp(self):
        super().setUp()
        self.scratch, self.queue = self.home / "run/scratch/one", self.home / "run/queue/one"
        self.scratch.mkdir(parents=True)
        self.queue.mkdir(parents=True)
        (self.home / ".claude/bin/clean").write_text((BIN / "clean").read_text())
        (self.home / ".claude/bin/clean").chmod(0o755)
        self.brief = f"Build it.\nScratch: {self.scratch}\nQueue: {self.queue}\n"

    def stop(self, brief=None, last="Done."):
        log = self.write("agent.jsonl", json.dumps({"type": "user", "message": {"content": [{"type": "text", "text": brief or self.brief}]}}) + "\n")
        r = self.run_it(HOOKS / "builder_stop.py", given={"agent_transcript_path": str(log), "last_assistant_message": last})
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)["reason"] if r.stdout.strip() else ""

    def test_the_briefs_come_in_order_and_once(self):
        for name in ("02-b.md", "01-a.md", "00-fixes.md"):
            (self.queue / name).write_text("x")
        got = [self.stop() for _ in range(4)]
        self.assertEqual([next((n for n in ("00-fixes", "01-a", "02-b") if n in g), "") for g in got], ["00-fixes", "01-a", "02-b", ""])
        self.assertTrue((self.queue / "taken/01-a.md").exists())

    def test_it_stops(self):
        (self.queue / "01-a.md").write_text("x")
        self.assertEqual(self.stop(last="**BLOCKED**: a question"), "")
        self.assertEqual(self.stop(last="Status: blocked"), "")
        self.assertEqual(self.stop(brief="No queue here."), "")
        (self.queue / "STOP").write_text("")
        self.assertEqual(self.stop(), "")

    def test_its_own_output_goes_and_nothing_else(self):
        for name in ("DerivedData/a", "Run.xcresult/b", "App.app/c"):
            self.write(self.scratch / name)
        kept = [self.write(self.scratch / "report.md"), self.write(self.home / "run/scratch/two/DerivedData/a")]
        long = self.write(self.scratch / "build.log", "line\n" * 300_000)
        started = subprocess.Popen(["sleep", "60"])
        self.addCleanup(started.kill)
        (self.scratch / "pids").write_text(f"{started.pid}\n")
        self.stop()
        self.assertFalse(any((self.scratch / n).exists() for n in ("DerivedData", "Run.xcresult", "App.app")))
        self.assertTrue(all(p.exists() for p in kept))
        self.assertLess(long.stat().st_size, 20_000)
        self.assertIsNotNone(started.wait(5))

    def test_a_process_it_did_not_start_lives(self):
        other = subprocess.Popen(["sleep", "60"])
        self.addCleanup(other.kill)
        time.sleep(1.1)
        late = self.home / "run/scratch/late"
        late.mkdir()
        time.sleep(3.1)
        (late / "pids").write_text(f"{other.pid}\n")
        os.utime(late / "pids", (time.time() - 60, time.time() - 60))
        self.run_it(self.home / ".claude/bin/clean", "builder", late)
        self.assertIsNone(other.poll())

    def test_only_a_builder_s_folder(self):
        for folder in (self.home, self.home / "run/scratch", self.home / "run"):
            self.assertNotEqual(self.run_it(BIN / "clean", "builder", folder).returncode, 0)

class Clean(Setup):
    def test_only_approved_kinds_go(self):
        for i, name in enumerate(("a.app", "b.app", "c.app", "keep.app")):
            path = self.write(f"apps/{name}")
            os.utime(path, (time.time() - 9000 + i, time.time() - 9000 + i))
        kinds = self.write("kinds.json", json.dumps({"never": ["~/apps/keep.app"], "kinds": [
            {"name": "apps", "what": "old apps", "globs": ["~/apps/*.app"], "keep_newest": 1, "approved": False}]}))
        def left():
            return sorted(p.name for p in (self.home / "apps").iterdir())
        self.run_it(BIN / "clean", "now", CLEAN_KINDS=str(kinds))
        self.assertEqual(len(left()), 4)
        self.assertIn("apps", self.run_it(BIN / "clean", "list", CLEAN_KINDS=str(kinds)).stdout)
        self.run_it(BIN / "clean", "approve", "apps", CLEAN_KINDS=str(kinds))
        self.run_it(BIN / "clean", "now", CLEAN_KINDS=str(kinds))
        self.assertEqual(left(), ["c.app", "keep.app"])

class Heavy(Setup):
    def test_two_at_a_time_and_the_exit_code(self):
        began = time.time()
        jobs = [subprocess.Popen([str(BIN / "heavy"), "sh", "-c", f"sleep 1.5; exit {n}"], env={**self.env, "HEAVY_DIR": str(self.home / "q")},
                                 stderr=subprocess.DEVNULL) for n in range(3)]
        time.sleep(0.8)
        shown = self.run_it(BIN / "heavy", "--status", HEAVY_DIR=str(self.home / "q")).stdout
        self.assertEqual((shown.count("runs"), shown.count("waits")), (2, 1), shown)
        self.assertEqual([j.wait() for j in jobs], [0, 1, 2])
        self.assertGreater(time.time() - began, 2.8)

    def test_a_job_inside_a_job_shares_its_place(self):
        r = self.run_it(BIN / "heavy", BIN / "heavy", "echo", "in", HEAVY_DIR=str(self.home / "q"), HEAVY_SLOTS="1")
        self.assertEqual((r.returncode, r.stdout), (0, "in\n"))

    def test_a_full_disk_stops_it(self):
        r = self.run_it(BIN / "heavy", "echo", "in", HEAVY_DIR=str(self.home / "q"), HEAVY_MIN_GB="999999")
        self.assertEqual((r.returncode, r.stdout), (75, ""))

class Sync(Setup):
    LOCAL = "<!-- local -->\nMine: secretname\n<!-- /local -->\n"

    def setUp(self):
        super().setUp()
        self.kit, self.team = self.repo("kit"), self.repo("team")
        self.text = "# Rules\n\nOne.\n\nTwo.\n"
        self.write("own/rules.md", self.text.replace("Two.", self.LOCAL + "\nTwo."))
        self.write("kit/rules.md", self.text)
        self.write("team/rules.md", self.text)
        self.conf = self.write("map.json", json.dumps({
            "copies": {"own": {"root": "~/own"}, "kit": {"root": "~/kit", "public": True}, "team": {"root": "~/team", "team": True}},
            "mine": ["me@x.y"], "private": ["secretname"], "files": {"rules": {"own": "rules.md", "kit": "rules.md", "team": "rules.md"}}}))
        self.commit_all()
        self.assertEqual(self.sync().returncode, 0)

    def commit_all(self, who="me@x.y"):
        for r in (self.kit, self.team):
            self.run_it("git", "add", "-A", cwd=r)
            self.run_it("git", "commit", "-q", "-m", "x", cwd=r, GIT_AUTHOR_EMAIL=who)

    def sync(self, *args):
        return self.run_it(BIN / "sync-setup", *args, SYNC_SETUP=str(self.conf))

    def read(self, copy):
        return (self.home / copy / "rules.md").read_text()

    def edit(self, copy, old, new):
        self.write(f"{copy}/rules.md", self.read(copy).replace(old, new))

    def test_a_change_reaches_the_others_and_local_parts_stay(self):
        self.edit("team", "One.", "One, changed.")
        self.assertEqual(self.sync("check").returncode, 1)
        r = self.sync()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(self.read("kit"), "# Rules\n\nOne, changed.\n\nTwo.\n")
        self.assertIn("One, changed.\n\n" + self.LOCAL, self.read("own"))
        self.assertEqual(self.sync("check").returncode, 0)

    def test_a_changed_local_part_is_not_a_difference(self):
        self.edit("own", "Mine:", "Still mine:")
        self.assertEqual(self.sync("check").returncode, 0)

    def test_two_changes_ask_the_owner(self):
        self.edit("own", "One.", "One of mine.")
        self.edit("kit", "One.", "One of the kit.")
        r = self.sync()
        self.assertEqual(r.returncode, 1)
        self.assertIn("ask the owner", r.stdout)
        self.assertIn("One of the kit.", self.read("kit"))
        self.assertEqual(self.sync("take", "rules", "own").returncode, 0)
        self.assertIn("One of mine.", self.read("team"))

    def test_a_teammate_s_change_is_shown_first(self):
        self.edit("team", "Two.", "Two, by somebody else.")
        self.commit_all("other@x.y")
        r = self.sync()
        self.assertEqual(r.returncode, 1)
        self.assertIn("teammate", r.stdout)
        self.assertNotIn("somebody else", self.read("own"))

    def test_nothing_private_reaches_the_public_copy(self):
        self.edit("own", "One.", "One for secretname.")
        r = self.sync()
        self.assertEqual(r.returncode, 2)
        self.assertNotIn("secretname", self.read("kit") + self.read("team"))
        self.write("kit/notes.md", "key AKIA" + "ABCDEFGHIJKLMNOP")
        self.assertEqual(self.sync("scan").returncode, 1)
        (self.kit / "notes.md").unlink()
        self.assertEqual(self.sync("scan").returncode, 0)

    def test_the_turn_ends_only_with_equal_copies(self):
        (self.home / ".claude/bin/sync-setup").write_text((BIN / "sync-setup").read_text())
        (self.home / ".claude/bin/sync-setup").chmod(0o755)
        (self.home / ".claude/sync-setup.json").write_text(self.conf.read_text())
        self.run_it(self.home / ".claude/bin/sync-setup")
        log = self.write("session.jsonl", '{"file_path":"own/rules.md"}')
        def stop(**more):
            return self.run_it(HOOKS / "setup_stop.py", given={"transcript_path": str(log), "stop_hook_active": False, **more}).stdout
        self.assertEqual(stop(), "")
        time.sleep(0.05)
        self.edit("own", "One.", "One, new.")
        self.assertIn("block", stop())
        self.assertEqual(stop(stop_hook_active=True), "")
        self.assertEqual(stop(transcript_path=str(self.write("other.jsonl", "nothing"))), "")

class Start(Setup):
    def test_it_says_where_the_work_stands(self):
        repo = self.repo("app")
        self.write("app/HANDOFF.md")
        out = self.run_it(HOOKS / "session_start.py", given={"cwd": str(repo)}).stdout
        self.assertIn("app: on main, 1 files not committed", out)
        self.assertIn("HANDOFF.md", out)

    def test_it_never_fails(self):
        for given in ({}, {"cwd": "/nowhere"}, {"cwd": str(self.home)}):
            self.assertEqual(self.run_it(HOOKS / "session_start.py", given=given).returncode, 0)

if __name__ == "__main__":
    unittest.main()
