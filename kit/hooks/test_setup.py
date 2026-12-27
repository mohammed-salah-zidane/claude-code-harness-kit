#!/usr/bin/env python3
"""Tests for the setup's guards, hooks and scripts, in throwaway folders. Run: python3 test_setup.py [-k name]"""
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
HOOKS = Path(__file__).resolve().parent
BIN = HOOKS.parent / "bin"

DEVICE = "-".join(("1" * 8, "2" * 4, "4" * 4, "8" * 4, "5" * 12))      # no real one: it only has the shape of a simulator's id

class Setup(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()
        (self.home / ".claude" / "bin").mkdir(parents=True)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("HEAVY", "CLEAN", "SYNC", "SETUP", "KIT_", "CLAUDE_CODE_SESSION"))}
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
                    "./gradlew --stop", "./gradlew tasks", "grep xcodebuild Makefile", "flutter analyze",
                    "python3 - <<'E'\npage = \"cd a && ./gradlew test\"\nE"])
        self.check(["python3 - <<'E'\nprint(1)\nE\n./gradlew test", "bash <<'E'\n./gradlew test\nE"], ["cat > a.py <<'E'\nx = 'a && xcodebuild test'\nE"])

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

    def team(self, name="team", rule='{"merge": "review"}', **pull):
        """A project that waits for reviews, and a GitHub that answers with this pull request."""
        repo = self.repo(name)
        self.write(f"{name}/.claude/kit.json", rule)
        node = lambda login, state, at="new", kind="User": {"state": state, "commit": {"oid": at}, "author": {"login": login, "__typename": kind}}
        answer = {"headRefOid": "new", "author": {"login": "author"}, "latestOpinionatedReviews": {"nodes": [node(*r) for r in pull.get("reviews", [])]},
                  "reviewThreads": {"nodes": [{"isResolved": False}] * pull.get("open", 0)}}
        self.write("answer.json", json.dumps({"data": {"repository": {"pullRequest": answer}}}))
        gh = self.write("fake/gh", f'#!/bin/sh\ncase "$1" in pr) echo \'{{"url":"https://github.com/a/b/pull/3"}}\';; *) cat "{self.home}/answer.json";; esac\n')
        gh.chmod(0o755)
        self.env["PATH"] = f"{gh.parent}:{self.env['PATH']}"
        return repo

    def test_a_team_s_merge_waits_for_a_teammate(self):
        merge = ["gh pr merge 3 --squash", "gh pr merge", "gh pr merge -t 'All of it' 3 -d"]
        cases = {"nobody": [], "the author": [("author", "APPROVED")], "a bot": [("helper", "APPROVED", "new", "Bot")],
                 "older code": [("mona", "APPROVED", "old")], "a no": [("mona", "APPROVED"), ("sam", "CHANGES_REQUESTED")]}
        for name, reviews in cases.items():
            with self.subTest(name):
                self.check(merge, ["gh pr view 3", "gh pr create --fill", "git push -u origin fix/one"], cwd=self.team(name.replace(" ", ""), reviews=reviews))
        approved = [("mona", "APPROVED")]
        self.check(merge[:1], [], cwd=self.team("open", reviews=approved, open=2))
        self.check(["gh pr merge 3 --auto", "gh pr merge 3 --admin", "gh pr review 4 --approve", "gh pr review 4 -a", "git push origin main", "git push",
                    "gh api -X PUT repos/a/b/pulls/3/merge", "glab mr merge 3"],
                   [*merge, "gh pr review 4 --comment -b 'Reads well'", "gh api repos/a/b/pulls/3"], cwd=self.team("ready", reviews=approved))
        self.check(["gh pr -R a/b merge 3", "gh pr --repo=a/b merge 3"], [], cwd=self.team("named"))
        self.check(merge[:1], [], cwd=self.team("none", '{"merge": "review", "approvals": 0}'))
        self.check(merge[:1], [], cwd=self.team("two", '{"merge": "review", "approvals": 2}', reviews=approved))
        self.check([], merge[:1], cwd=self.team("both", '{"merge": "review", "approvals": 2}', reviews=[*approved, ("sam", "APPROVED")]))

    def test_one_person_s_merge_is_as_before(self):
        commands = ["gh pr merge 3", "gh pr merge 3 --auto", "git push origin main", "gh pr review 4 --approve"]
        for name, rule in (("solo", '{"merge": "auto"}'), ("word", '{"merge": "owner"}'), ("empty", "{}")):
            self.check([], commands, cwd=self.team(name, rule))
        self.check([], commands, cwd=self.repo("none"))

    def test_the_team_s_rule_cannot_be_switched_off_in_a_branch(self):
        repo = self.team("app")
        self.run_it("git", "add", "-A", cwd=repo)
        self.run_it("git", "commit", "-q", "-m", "rule", cwd=repo)
        self.run_it("git", "update-ref", "refs/remotes/origin/main", "HEAD", cwd=repo)
        self.write("app/.claude/kit.json", '{"merge": "auto"}')
        self.check(["gh pr merge 3"], [], cwd=repo)
        (repo / ".claude/kit.json").unlink()
        self.check(["gh pr merge 3"], [], cwd=repo)
        self.check(["gh pr merge 3"], [], cwd=self.team("typo", '{"merge": "reviews"}', reviews=[("mona", "APPROVED")]))

    def test_the_gate_and_the_merge_tools_wait_too(self):
        repo = self.team("gated")
        self.write("gated/scripts/gate.py")
        self.check(["scripts/gate.py merge 3", "python3 scripts/gate.py -C . merge 3", "scripts/gate.py merge -C . 3", f"{repo}/scripts/gate.py merge 3"], ["scripts/gate.py check"], cwd=repo)
        solo = self.repo("solo")
        for tool, given, wanted in (("mcp__github__merge_pull_request", {"owner": "a", "repo": "b", "pullNumber": 3}, 2),
                                    ("mcp__ccd_pr__set_auto_merge", {"enabled": True}, 2), ("mcp__ccd_pr__set_auto_merge", {"enabled": False}, 0),
                                    ("mcp__github__pull_request_review_write", {"event": "APPROVE"}, 2),
                                    ("mcp__github__pull_request_review_write", {"event": "COMMENT"}, 0)):
            for where, code in ((repo, wanted), (solo, 0)):
                with self.subTest(f"{tool} {given} {code}"):
                    r = self.run_it(HOOKS / "merge_rule.py", given={"tool_name": tool, "tool_input": given, "cwd": str(where)})
                    self.assertEqual(r.returncode, code, r.stderr)

    def test_without_an_answer_from_github_a_teammate_merges(self):
        repo = self.team("offline", reviews=[("mona", "APPROVED")])
        self.write("fake/gh", "#!/bin/sh\nexit 1\n")
        r = self.shell("gh pr merge 3", repo)
        self.assertEqual(r.returncode, 2)
        self.assertIn("could not be read", r.stderr)

    def test_generated_files(self):
        self.write("app/project.yml")
        made = self.write("app/Made.swift", "// Code generated by a tool. DO NOT EDIT.\n")
        own = self.write("app/Own.swift", "import Foundation\n")
        for path, wanted in ((made, 2), (own, 0), (self.home / "app/App.xcodeproj/project.pbxproj", 2), (self.home / "app/build.g.dart", 2),
                             (self.home / "app/package-lock.json", 2), (self.home / "app/New.kt", 0)):
            with self.subTest(path.name):
                self.assertEqual(self.run_it(HOOKS / "guard_files.py", given={"tool_input": {"file_path": str(path)}}).returncode, wanted)

class Release(Setup):
    """main moves to develop only where the project allows it, forward, and after its checks."""

    def site(self, name, rule='{"release": ["test -f page"]}', files=("page",)):
        self.run_it("git", "init", "-q", "--bare", "-b", "main", self.home / f"{name}.git")
        repo = self.repo(name, branches=())
        self.run_it("git", "remote", "add", "origin", self.home / f"{name}.git", cwd=repo)
        self.run_it("git", "push", "-q", "origin", "main", "main:develop", cwd=repo)
        self.run_it("git", "switch", "-q", "-c", "develop", cwd=repo)
        for file in files:
            self.write(f"{name}/{file}")
        if rule:
            self.write(f"{name}/.claude/kit.json", rule)
        self.commit(repo, "the new page")
        self.run_it("git", "push", "-q", "origin", "develop", cwd=repo)
        return repo

    def commit(self, repo, text):
        self.run_it("git", "add", ".", cwd=repo)
        self.run_it("git", "commit", "-q", "--allow-empty", "-m", text, cwd=repo)

    def at(self, repo, branch):
        return self.run_it("git", "ls-remote", "origin", f"refs/heads/{branch}", cwd=repo).stdout.split("\t")[0]

    def test_it_shows_then_moves(self):
        repo = self.site("site")
        old, new = self.at(repo, "main"), self.at(repo, "develop")
        shown = self.run_it(BIN / "release-main", cwd=repo)
        self.assertEqual((shown.returncode, self.at(repo, "main")), (0, old), shown.stderr)
        self.assertIn("the new page", shown.stdout)
        self.assertIn(f"release-main go {new[:9]}", shown.stdout)
        moved = self.run_it(BIN / "release-main", "-C", repo, "go", new[:9])
        self.assertEqual((moved.returncode, self.at(repo, "main")), (0, new), moved.stderr)
        self.assertIn("already", self.run_it(BIN / "release-main", "go", new[:9], cwd=repo).stdout)

    def test_it_says_when_actions_start(self):
        repo = self.site("site", files=("page", "sub/page", ".github/workflows/ci.yml"))
        for folder in (repo, repo / "sub"):
            self.assertIn("GitHub Actions may start", self.run_it(BIN / "release-main", "-C", folder).stdout)
        self.commit(repo, "words [skip ci]")
        self.run_it("git", "push", "-q", "origin", "develop", cwd=repo)
        self.assertNotIn("GitHub Actions", self.run_it(BIN / "release-main", cwd=repo).stdout)

    def test_only_the_commit_that_was_shown(self):
        repo = self.site("site")
        old, shown = self.at(repo, "main"), self.at(repo, "develop")
        self.commit(repo, "nobody saw this")
        self.run_it("git", "push", "-q", "origin", "develop", cwd=repo)
        for words in (("go",), ("go", shown), ("go", self.at(repo, "develop")[:3])):
            with self.subTest(words):
                r = self.run_it(BIN / "release-main", *words, cwd=repo)
                self.assertEqual((r.returncode, self.at(repo, "main")), (1, old), r.stdout)
                self.assertIn("said yes to", r.stderr)

    def test_it_refuses(self):
        def ahead(repo):
            self.run_it("git", "switch", "-q", "main", cwd=repo)
            self.commit(repo, "only on main")
            self.run_it("git", "push", "-q", "origin", "main", cwd=repo)
            self.run_it("git", "switch", "-q", "develop", cwd=repo)
        def hidden(repo):
            self.run_it("git", "config", "status.showUntrackedFiles", "no", cwd=repo)
            self.write("hidden/note")
        for name, given, change, why in (
                ("no-rule", {"rule": ""}, None, "does not allow"), ("no-checks", {"rule": '{"release": []}'}, None, "does not allow"),
                ("one-word", {"rule": '{"release": "true"}'}, None, "does not allow"), ("broken", {"rule": "not json"}, None, "cannot be read"),
                ("red", {"files": ("other",)}, None, "failed, so main stays"), ("team", {"rule": '{"release": ["true"], "merge": "review"}'}, None, "teammate"),
                ("changed", {}, lambda repo: self.write("changed/page", "new"), "nothing changed"), ("hidden", {}, hidden, "nothing changed"),
                ("rewrites", {"rule": '{"release": ["echo good > page", "grep -q good page"]}'}, None, "changed this folder"),
                ("allowed-only-here", {"rule": ""}, lambda repo: self.write("allowed-only-here/.claude/kit.json", '{"release": ["true"]}'), "does not allow"),
                ("behind", {}, lambda repo: self.commit(repo, "not pushed"), "nothing changed"), ("ahead", {}, ahead, "develop does not")):
            with self.subTest(name):
                repo = self.site(name, **given)
                if change:
                    change(repo)
                old = self.at(repo, "main")
                r = self.run_it(BIN / "release-main", "go", self.at(repo, "develop"), cwd=repo)
                self.assertEqual((r.returncode, self.at(repo, "main")), (1, old), r.stdout)
                self.assertIn(why, r.stderr)

class Review(Setup):
    """A pull request with code waits for its /code-review, in every project."""

    def task(self, name="app", file="a.swift"):
        repo = self.repo(name)
        self.run_it("git", "switch", "-q", "-c", "fix/one", cwd=repo)
        self.write(f"{name}/{file}")
        self.run_it("git", "add", ".", cwd=repo)
        self.run_it("git", "commit", "-q", "-m", "two", cwd=repo)
        return repo

    def log(self, *rows, path="log.jsonl", later=60):
        at = time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(time.time() + later))
        file = self.write(path, "".join(json.dumps({"timestamp": at, **r}) + "\n" for r in rows))
        os.utime(file, (time.time() + later, time.time() + later))
        return file

    called = {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Skill", "input": {"skill": "code-review", "args": "high"}}]}}
    typed = {"type": "user", "message": {"content": "<command-name>/code-review</command-name> <command-args>high</command-args>"}}
    spoken = {"type": "assistant", "message": {"content": [{"type": "text", "text": 'I skip the "code-review"'}]}}

    def asks(self, command, repo, log):
        return self.run_it(HOOKS / "guard_shell.py", given={"tool_input": {"command": command}, "cwd": str(repo), "transcript_path": str(log)}).returncode

    def test_code_waits_for_its_review(self):
        repo = self.task()
        self.assertEqual(self.asks("gh pr create --fill", repo, self.log(self.spoken)), 2)
        self.assertEqual(self.asks("cd /tmp && cd " + str(repo) + " && gh pr create --fill", self.home, self.log(self.spoken)), 2)
        self.assertEqual(self.asks("gh pr create --draft --fill", repo, self.log(self.spoken)), 0)
        self.run_it("git", "switch", "-q", "main", cwd=repo)
        self.assertEqual(self.asks("gh pr create --head me:fix/one --fill", repo, self.log(self.spoken)), 2)
        self.assertEqual(self.asks("gh pr create --fill", repo, self.log(self.spoken)), 0)
        self.run_it("git", "switch", "-q", "fix/one", cwd=repo)
        for row in (self.called, self.typed):
            self.assertEqual(self.asks("gh pr create --fill", repo, self.log(row)), 0)

    def test_the_gate_waits_too_and_one_review_serves_two_repositories(self):
        ios, android = self.task("ios"), self.task("ios/android", "a.kt")
        self.write("ios/scripts/gate.py")
        create = "python3 scripts/gate.py {}create --title x --body-file y"
        self.assertEqual(self.asks(create.format("-C android "), ios, self.log(self.spoken)), 2)
        self.assertEqual(self.asks("scripts/gate.py check", ios, self.log(self.spoken)), 0)
        log = self.log(self.called)
        self.assertEqual([self.asks(create.format(w), ios, log) for w in ("", "-C android ")], [0, 0])

    def test_the_review_of_the_last_work_is_not_the_review_of_this_one(self):
        repo = self.task()
        self.assertEqual(self.asks("gh pr create --fill", repo, self.log(self.called)), 0)
        opened = self.home / ".claude/state/kit-reviews/opened.jsonl"
        row = json.loads(opened.read_text())
        opened.write_text(json.dumps(row | {"at": time.time() - 100}) + "\n")
        self.run_it("git", "switch", "-q", "-c", "fix/two", cwd=repo)
        self.assertEqual(self.asks("gh pr create --fill", repo, self.log(self.called, later=-200)), 2)
        self.assertEqual(self.asks("gh pr create --fill", repo, self.log(self.called, later=-50)), 0)

    def test_another_session_of_the_project_or_an_agent_may_have_reviewed(self):
        repo, log = self.task(), self.log(self.spoken)
        folder = re.sub(r"[^A-Za-z0-9]", "-", str(repo))
        self.log(self.called, path=f".claude/projects/{folder}--worktree/other.jsonl")
        self.assertEqual(self.asks("gh pr create --fill", repo, log), 0)
        other = self.task("app-two")
        self.assertEqual(self.asks("gh pr create --fill", other, log), 2)
        self.log(self.called, path="log/subagents/agent-1.jsonl")
        self.assertEqual(self.asks("gh pr create --fill", other, log), 0)

    def test_a_gate_may_name_its_repository_after_the_word(self):
        docs, log = self.repo("docs"), self.log(self.spoken)
        self.task("back end")
        for command in ('gate.py create -C "../back end" --title x', "gate.py -C '../back end' create --title x", "gate.py create -C ../back\\ end --title x",
                        "python3 \"/x/My Docs/gate.py\" create -C '../back end' --title x", "/x/My\\ Docs/gate.py create -C '../back end' --title x"):
            self.assertEqual(self.asks(command, docs, log), 2, command)

    def test_a_session_of_the_project_around_it_may_have_reviewed(self):
        outer, log = self.repo("outer"), self.log(self.spoken)
        inner = self.task("outer/inner")
        self.assertEqual(self.asks("gh pr create --fill", inner, log), 2)
        self.log(self.called, path=f".claude/projects/{re.sub(r'[^A-Za-z0-9]', '-', str(outer))}/one.jsonl")
        self.assertEqual(self.asks("gh pr create --fill", inner, log), 0)

    def test_the_tools_of_an_mcp_server(self):
        repo = self.task()
        self.run_it("git", "remote", "add", "origin", "https://github.com/me/app.git", cwd=repo)
        def tool(log, **given):
            return self.run_it(HOOKS / "review_rule.py", given={"tool_name": "mcp__github__create_pull_request", "cwd": str(repo), "transcript_path": str(log),
                               "tool_input": {"owner": "me", "repo": "app", "head": "fix/one", **given}}).returncode
        log = self.log(self.spoken)
        self.assertEqual([tool(log), tool(log, draft=True), tool(log, repo="other")], [2, 0, 0])
        self.assertEqual(tool(self.log(self.called)), 0)

    def test_what_needs_no_review(self):
        log = self.log(self.spoken)
        self.assertEqual(self.asks("gh pr create --fill", self.task("words", "a.md"), log), 0)
        off = self.task("off")
        self.write("off/.claude/kit.json", '{"review": false}')
        self.assertEqual(self.asks("gh pr create --fill", off, log), 0)
        release = self.task("release")
        self.run_it("git", "branch", "-m", "release/1.2", cwd=release)
        self.assertEqual(self.asks("gh pr create --fill", release, log), 0)
        self.assertEqual(self.asks("gh pr create --fill", self.home, log), 0)
        self.assertEqual(self.asks("gh pr create --fill", self.task("nolog"), self.home / "none.jsonl"), 0)

    def test_a_merge(self):
        repo, log = self.task(), self.log(self.spoken)
        gh = self.write("fake/gh", '#!/bin/sh\necho \'{"headRefName":"\'$HEAD\'","files":[{"path":"a.swift"}]}\'\n')
        gh.chmod(0o755)
        self.env["PATH"] = f"{gh.parent}:{self.env['PATH']}"
        self.env["HEAD"] = "somebody/else"
        self.assertEqual(self.asks("gh pr merge 3 --squash", repo, log), 0)
        self.env["HEAD"] = "fix/one"
        for command in ("gh pr merge 3 --squash", "gh pr merge 3 --squash -d", "gh pr merge", "gh pr ready 3"):
            self.assertEqual(self.asks(command, repo, log), 2, command)
        self.run_it("git", "remote", "add", "origin", "git@github.com:me/app.git", cwd=repo)
        for command, wanted in (("gh pr merge 3 -R me/website", 0), ("gh pr -R me/website merge 3", 0), ("gh pr -R me/app merge 3", 2), ("gh pr merge 3 --repo=me/app", 2)):
            self.assertEqual(self.asks(command, repo, log), wanted, command)
        self.assertEqual(self.asks("gh pr create --fill", repo, self.log(self.called)), 0)
        self.assertEqual(self.asks("gh pr merge 3 --squash", repo, self.log(self.spoken)), 0)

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
    def test_without_a_list_nothing_is_approved(self):
        r = self.run_it(BIN / "clean", "list")
        self.assertIn("ask ", r.stdout)
        self.assertNotIn("approved", r.stdout)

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

    def test_work_inside_an_old_folder_keeps_it(self):
        old = time.time() - 9 * 86400
        for name in ("busy", "idle"):
            path = self.write(f"dd/{name}/deep/file")
            for p in (path, path.parent, path.parent.parent):
                os.utime(p, (old, old))
        self.write("dd/busy/deep/file", "new")
        kinds = self.write("kinds.json", json.dumps({"never": [], "kinds": [{"name": "dd", "what": "x", "globs": ["~/dd/*"], "older_days": 7, "approved": True}]}))
        self.run_it(BIN / "clean", "now", CLEAN_KINDS=str(kinds))
        self.assertEqual([p.name for p in (self.home / "dd").iterdir()], ["busy"])

class Heavy(Setup):
    def setUp(self):
        super().setUp()
        self.memory(1)
        self.env |= {"HEAVY_IDLE": "0", "HEAVY_MIN_GB": "0.1"}

    def memory(self, level):
        """What macOS says about its memory: 1 is enough, 2 and 4 are short."""
        self.env["HEAVY_PRESSURE"] = str(level)

    def job(self, who, command, **env):
        """One job of one Claude session, started after the ones before it had time to queue."""
        time.sleep(0.4)
        return subprocess.Popen([str(BIN / "heavy"), "sh", "-c", command], stderr=subprocess.DEVNULL,
                                env={**self.env, "HEAVY_DIR": str(self.home / "q"), "CLAUDE_CODE_SESSION_ID": who, **env})

    def shown(self):
        time.sleep(0.4)
        text = self.run_it(BIN / "heavy", "--status", HEAVY_DIR=str(self.home / "q")).stdout
        return text.count("runs "), text.count("waits")

    def order(self):
        return (self.home / "order").read_text().split()

    def test_the_session_with_nothing_running_goes_first(self):
        q = {"HEAVY_MORE": "0"}
        jobs = [self.job("a", "sleep 5", **q), self.job("b", "sleep 2.8", **q)]
        jobs += [self.job(name[0], f"echo {name} >> {self.home}/order; sleep 0.5", **q) for name in ("a1", "a2", "c1")]
        self.assertEqual([j.wait(30) for j in jobs], [0] * 5)
        self.assertEqual(self.order(), ["c1", "a1", "a2"])

    def test_a_full_session_leaves_the_third_place_to_another(self):
        jobs = [self.job("a", f"echo a >> {self.home}/order; sleep 4") for _ in range(4)]
        self.assertEqual(self.shown(), (2, 2))
        jobs.append(self.job("b", f"echo b >> {self.home}/order"))
        self.assertEqual([j.wait(30) for j in jobs], [0] * 5)
        self.assertEqual(self.order(), ["a", "a", "b", "a", "a"])

    def test_short_memory_keeps_the_third_place_closed(self):
        self.memory(2)
        jobs = [self.job(who, "sleep 2.5") for who in "abc"]
        self.assertEqual(self.shown(), (2, 1))
        self.assertEqual([j.wait(20) for j in jobs], [0] * 3)

    def test_two_at_a_time_and_the_exit_code(self):
        began = time.time()
        jobs = [subprocess.Popen([str(BIN / "heavy"), "sh", "-c", f"sleep 1.5; exit {n}"], env={**self.env, "HEAVY_DIR": str(self.home / "q")},
                                 stderr=subprocess.DEVNULL) for n in range(3)]
        time.sleep(0.8)
        shown = self.run_it(BIN / "heavy", "--status", HEAVY_DIR=str(self.home / "q")).stdout
        self.assertEqual((shown.count("runs"), shown.count("waits")), (2, 1), shown)
        self.assertEqual([j.wait() for j in jobs], [0, 1, 2])
        self.assertGreater(time.time() - began, 2.8)

    def test_dev_tells_the_wait_from_the_run(self):
        (self.home / ".claude/bin/heavy").write_text((BIN / "heavy").read_text())
        (self.home / ".claude/bin/heavy").chmod(0o755)
        self.write("app/.claude/dev.json", json.dumps({"parts": {"a": {"dir": ".", "build": "true", "queued": {"build": True}}}}))
        q = {"HEAVY_DIR": str(self.home / "q"), "HEAVY_SLOTS": "1", "SETUP_HOME": str(self.home / ".claude"), "DEV_RUNS": str(self.home / "runs"),
             "CLAUDE_CODE_SESSION_ID": "one"}                               # another session would get the place that is kept free
        first = subprocess.Popen([str(BIN / "heavy"), "sleep", "6"], env={**self.env, **q}, stderr=subprocess.DEVNULL)
        until = time.time() + 20
        while time.time() < until and not self.shown()[0]:               # a busy machine starts it late
            pass
        self.assertRegex(self.run_it(BIN / "dev", "build", cwd=self.home / "app", **q).stdout, r"a build: passed in \d+ s after waiting [1-9]\d* s")
        first.wait()

    def test_a_job_inside_a_job_shares_its_place(self):
        r = self.run_it(BIN / "heavy", BIN / "heavy", "echo", "in", HEAVY_DIR=str(self.home / "q"), HEAVY_SLOTS="1")
        self.assertEqual((r.returncode, r.stdout), (0, "in\n"))

    def test_a_limit_counts_the_run_and_not_the_wait(self):
        q = {"HEAVY_DIR": str(self.home / "q"), "HEAVY_SLOTS": "1"}
        first = subprocess.Popen([str(BIN / "heavy"), "sleep", "2"], env={**self.env, **q}, stderr=subprocess.DEVNULL)
        time.sleep(0.4)
        r = self.run_it(BIN / "heavy", "--limit", "0.02", "echo", "in", **q)
        self.assertEqual((r.returncode, r.stdout, first.wait()), (0, "in\n", 0))
        began = time.time()
        self.assertEqual(self.run_it(BIN / "heavy", "--limit", "0.02", "sleep", "20", **q).returncode, 124)
        self.assertLess(time.time() - began, 6)
        self.assertEqual(self.run_it(BIN / "heavy", "--list", **q).returncode, 2)

    def test_stopping_a_job_stops_all_it_started(self):
        def alive():
            return subprocess.run(["pgrep", "-f", "^sleep 47.31"], capture_output=True).returncode == 0
        q = {"HEAVY_DIR": str(self.home / "q")}
        self.assertEqual(self.run_it(BIN / "heavy", "--limit", "0.02", "bash", "-c", "true && sleep 47.31; true", **q).returncode, 124)
        self.assertFalse(alive())
        job = subprocess.Popen([str(BIN / "heavy"), "bash", "-c", "true && sleep 47.31; true"], env={**self.env, **q}, stderr=subprocess.DEVNULL)
        time.sleep(1)
        self.assertTrue(alive())
        job.terminate()
        self.assertNotEqual(job.wait(10), 0)
        self.assertFalse(alive())

    def test_a_short_job_does_not_wait_behind_long_ones(self):
        log = "".join(json.dumps({"ran": 1, "waited": 0, "command": "sh -c echo quick >> /x/order"}) + "\n" for _ in range(3))
        for level, places in ((1, 3), (2, 2)):
            self.memory(level)
            self.write("q/log.jsonl", log)                              # without the runs of the round before
            jobs = [self.job(who, "sleep 4") for who in "abcd"]
            self.assertEqual(self.shown(), (places, 4 - places))
            self.assertEqual(self.job("e", f"echo quick >> {self.home}/order").wait(2.5), 0)
            self.assertEqual([j.wait(30) for j in jobs], [0] * 4)
        self.memory(4)
        jobs = [self.job(who, "sleep 3") for who in "ab"] + [self.job("e", f"echo quick >> {self.home}/order")]
        self.assertEqual(self.shown(), (2, 1))
        self.assertEqual([j.wait(30) for j in jobs], [0] * 3)

    def test_an_idle_processor_starts_more_one_after_the_other(self):
        jobs = [self.job(who, "sleep 6", HEAVY_IDLE="0.9") for who in "abcde"]
        self.assertEqual(self.shown(), (3, 2))                          # the last one started a moment ago
        for slot in (self.home / "q").glob("slot-*"):
            with slot.open("r+") as f:
                job = json.loads(f.read())
                f.seek(0)
                f.write(json.dumps({**job, "since": job["since"] - 30}))
        self.assertEqual(self.shown(), (4, 1))
        self.assertEqual([j.wait(40) for j in jobs], [0] * 5)

    def test_two_tests_on_one_simulator_wait_for_each_other_and_others_go_past(self):
        one, two = DEVICE, DEVICE.replace("1", "9")
        def test(who, device, seconds="3"):
            return self.job(who, f"sleep {seconds}; : xcodebuild -destination platform=iOS,id={device} test-without-building")
        jobs = [test("a", one), test("b", one, "0.1"), test("c", two, "0.1")]
        text = self.run_it(BIN / "heavy", "--status", HEAVY_DIR=str(self.home / "q")).stdout
        self.assertIn(f"both use {one}", text)
        self.assertEqual(jobs[2].wait(2), 0)
        self.assertIsNone(jobs[1].poll())
        self.assertEqual([j.wait(20) for j in jobs], [0] * 3)

    def test_two_tests_that_start_in_the_same_moment_never_share_a_simulator(self):
        one = DEVICE
        command = f"mkdir {self.home}/busy || echo clash >> {self.home}/order; sleep 0.4; rmdir {self.home}/busy; : xcodebuild -destination id={one} test"
        jobs = [subprocess.Popen([BIN / "heavy", "sh", "-c", command], stderr=subprocess.DEVNULL,
                                 env={**self.env, "HEAVY_DIR": str(self.home / "q"), "CLAUDE_CODE_SESSION_ID": who}) for who in "abcdef"]
        self.assertEqual([j.wait(40) for j in jobs], [0] * 6)
        self.assertFalse((self.home / "order").exists())

    def test_a_device_belongs_to_one_session_at_a_time(self):
        def heavy(who, *args):
            return self.run_it(BIN / "heavy", *args, HEAVY_DIR=str(self.home / "q"), CLAUDE_CODE_SESSION_ID=who).returncode
        one = DEVICE
        self.assertEqual([heavy("a", "--hold", one, "30"), heavy("a", "--hold", one), heavy("b", "--hold", one.lower()), heavy("b", "--free", one)], [0, 0, 4, 4])
        kept = json.loads((self.home / f"q/hold-{one}").read_text())["until"] - time.time()
        self.assertGreater(kept, 25 * 60)                               # a later, shorter hold does not cut it
        job = self.job("b", f": xcodebuild -destination id={one} test")
        self.assertEqual(self.shown(), (0, 1))
        self.assertEqual(heavy("a", "--free", one), 0)
        self.assertEqual(job.wait(10), 0)
        job = self.job("a", f"sleep 2; : xcodebuild -destination id={one} test")
        time.sleep(0.4)
        self.assertEqual((heavy("b", "--hold", one), heavy("a", "--hold", one), job.wait(10), heavy("b", "--hold", one)), (4, 4, 0, 0))
        both = [subprocess.Popen([BIN / "heavy", "--hold", "emulator-5554"], env={**self.env, "HEAVY_DIR": str(self.home / "q"), "CLAUDE_CODE_SESSION_ID": who}, stderr=subprocess.DEVNULL) for who in "cdefgh"]
        self.assertEqual(sorted(p.wait(20) for p in both), [0, 4, 4, 4, 4, 4])   # asked at the same moment

    def test_what_a_command_uses(self):
        rules = self.rules()
        one = DEVICE
        for command, wanted in ((f"xcodebuild -scheme A -destination id={one} test", {one, "build /a"}), (f"xcodebuild -destination id={one} build", {"build /a"}),
                                (f"timeout 9 xcodebuild test-without-building -destination platform=iOS Simulator,id={one}", {one}),
                                ("xcodebuild -derivedDataPath /d/x build-for-testing -scheme test", {"build /d/x"}), ("npm test", set()),
                                ("xcodebuild build -derivedDataPath out", {"build /a/out"}),
                                ("sh connected.sh emulator-5554", {"emulator-5554"}), ("./gradlew test", set())):
            self.assertEqual(rules.uses({"command": command, "at": "/a"}), wanted, command)

    def rules(self):
        from importlib.machinery import SourceFileLoader
        from importlib.util import module_from_spec, spec_from_loader
        loader = SourceFileLoader("heavy_rules", str(BIN / "heavy"))
        module = module_from_spec(spec_from_loader("heavy_rules", loader))
        loader.exec_module(module)
        return module

    def test_a_still_job_gives_its_place_away_and_goes_on(self):
        rules = self.rules()
        def job(who, **more):
            return {"pid": 1, "who": who, "since": 0, "command": "x", **more}
        machine = rules.Machine()
        machine.roomy, machine.light, machine.wide, machine.idle = True, True, False, 0
        self.assertFalse(rules.may(job("d"), [job(w) for w in "abc"], machine, 999))
        self.assertTrue(rules.may(job("d"), [job("a", quiet=5), job("b"), job("c")], machine, 999))
        self.assertFalse(rules.may(job("d"), [job(w, quiet=5) for w in "abcefg"], machine, 999))
        old, new = job("a", since=100), job("b", since=650)
        self.assertLess(rules.rank(new, [job("a")], 660), rules.rank(old, [job("a")], 660))
        self.assertLess(rules.rank(old, [job("a")], 701), rules.rank(new, [job("a")], 701))   # ten minutes of waiting
        out = self.write("out")
        code = ("import importlib.machinery as m, os, time, subprocess, sys\n"
                f"h = m.SourceFileLoader('h', {str(BIN / 'heavy')!r}).load_module(); h.QUIET = 1\n"
                "def still(command, busy=0):\n    p = subprocess.Popen(command, shell=True); s = h.Still(p.pid); time.sleep(1.6)\n    while sum(h.worked([p.pid]).values()) < busy: time.sleep(0.1)\n    r = s.look(); p.kill(); return bool(r)\n"
                "a, b, c = still('exec sleep 9'), still('exec python3 -c \"while 1: pass\"', 1.5), None\n"
                "s = h.Still(os.getpid()); real = h.tree, h.daemons; h.tree = lambda pid: []; h.daemons = lambda pids: [7]; h.worked = lambda pids: {str(p): 60 * s.n for p in pids}\n"
                "s.n = 1; s.look(); time.sleep(1.2); s.n = 2; d = s.look(); time.sleep(1.2); e = s.look()\n"
                "h.tree, h.daemons = real; s = h.Still(1); h.worked = lambda pids: s.now\nfor s.now in {'1': 90}, {'2': 3}, {'3': 3}: c = s.look(); time.sleep(1.2)\nprint(a, b, c, d, bool(e), file=sys.stderr)\n")
        with out.open("w") as f:
            r = subprocess.run([sys.executable, "-W", "ignore", "-c", code], stdout=f, stderr=subprocess.PIPE, text=True, env=self.env)
        self.assertEqual(r.stderr.strip(), "True False 0 0 True")

    def test_gradle_inside_a_script_and_a_job_half_written(self):
        rules = self.rules()
        daemon, script, other = [subprocess.Popen(["sh", "-c", c, name]) for c, name in (("sleep 20; :", "org.gradle.launcher.daemon"), ("sh -c 'sleep 20; :' ./gradlew; :", "test.sh"), ("sleep 20; :", "npm"))]
        time.sleep(1)
        self.assertIn(daemon.pid, rules.daemons(rules.tree(script.pid)))
        self.assertEqual(rules.daemons(rules.tree(other.pid)), [])
        for p in (daemon, script, other):
            rules.tell(rules.tree(p.pid), 15)
            p.wait(5)
        rules.RUN = self.home / "q"
        job = self.job("a", "sleep 6")
        self.assertEqual(self.shown(), (1, 0))
        half = (self.write("q/slot-5", "")).open("r+")
        import fcntl
        fcntl.flock(half, fcntl.LOCK_EX)
        self.assertEqual([j["who"] for j in rules.running_jobs()], ["a"])
        half.close()
        self.assertEqual(job.wait(20), 0)

    def test_memory_is_read_on_linux_too(self):
        rules = self.rules()
        os.environ["HEAVY_MEMINFO"] = str(self.write("meminfo", "MemTotal:       16000 kB\nMemFree: 1 kB\nMemAvailable:    2000 kB\n"))
        self.addCleanup(os.environ.pop, "HEAVY_MEMINFO")
        self.assertEqual(rules.memory_left(), 12)
        self.assertFalse(rules.Machine().look().wide)

    def test_who_waited_longest_goes_first(self):
        env = {**self.env, "HEAVY_DIR": str(self.home / "q"), "HEAVY_SLOTS": "1"}
        def job(command):
            time.sleep(0.4)
            return subprocess.Popen([str(BIN / "heavy"), "sh", "-c", command], env=env, stderr=subprocess.DEVNULL)
        jobs = [job("sleep 2.5"), *(job(f"echo {n} >> {self.home}/order") for n in range(4))]
        self.assertEqual([j.wait(20) for j in jobs], [0] * 5)
        self.assertEqual((self.home / "order").read_text().split(), ["0", "1", "2", "3"])

    def test_a_full_disk_stops_it(self):
        r = self.run_it(BIN / "heavy", "echo", "in", HEAVY_DIR=str(self.home / "q"), HEAVY_MIN_GB="999999")
        self.assertEqual((r.returncode, r.stdout), (75, ""))

class Device(Setup):
    """The hand-test helper, on a saved screen or with stand-ins for the device's own tools."""
    HELPER = HOOKS.parent / "skills" / "ship-ticket" / "scripts" / "device.py"
    ONE = DEVICE

    def device(self, *args, **env):
        return self.run_it(self.HELPER, self.ONE, *args, PATH=f"{self.home}/bin:{os.environ['PATH']}", HEAVY_DIR=str(self.home / "q"), **env)

    def test_a_whole_list_plays_in_one_step(self):
        screen = json.dumps([{"type": "Button", "AXLabel": "Save", "frame": {"x": 1, "y": 1, "width": 9, "height": 9}}])
        self.write("bin/axe", f"#!/bin/sh\n[ $1 = describe-ui ] && echo '{screen}'; exit 0\n").chmod(0o755)
        self.write("bin/xcrun", f'#!/bin/sh\necho "$@" >> {self.home}/calls\n[ $3 = screenshot ] || [ $4 = screenshot ] && echo picture > "$5"; [ "$4" != "my://broken" ]\n').chmod(0o755)
        cases = self.write("cases.txt", '# 1 it is saved\nopen my://add\nwait "Save"\nshot one.png\n\n# 2 it says so\nwait "Saved for good" 0.1\nshot never.png\n# 3 the door\nopen my://broken\n# 4 a tap\ngo Save Save 1\n# 5 nobody wrote it\n# 6 a cut-off screen\ntree [\n')
        r = self.device("play", cases, self.home / "out")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertEqual([row[:7] for row in r.stdout.splitlines()], ["PASS  1", "FAIL  2", "FAIL  3", "PASS  4", "FAIL  5", "FAIL  6", "2 of 6 "], r.stdout)
        self.assertEqual({f.name for f in (self.home / "out").iterdir()}, {"one.png", "fail-2.txt", "fail-2.png", "fail-3.txt", "fail-3.png", "fail-5.txt", "fail-5.png", "fail-6.txt", "fail-6.png"})
        self.assertIn("Save", (self.home / "out/fail-2.txt").read_text())
        self.assertIn("openurl " + self.ONE + " my://add", (self.home / "calls").read_text())
        again = self.device("play", cases, self.home / "out", "1,4")
        self.assertEqual((again.returncode, again.stdout.splitlines()[-1]), (0, "2 of 2 cases passed"))
        self.assertEqual(self.device("play", cases, self.home / "out", "9").returncode, 1)

    def test_a_device_of_another_session_is_refused(self):
        self.write("bin/axe", "#!/bin/sh\necho '[]'\n").chmod(0o755)
        self.assertEqual(self.device("tree", CLAUDE_CODE_SESSION_ID="a").returncode, 0)
        r = self.device("tree", CLAUDE_CODE_SESSION_ID="b")
        self.assertEqual(r.returncode, 4)
        self.assertIn("another session", r.stdout)
        self.assertEqual(self.device("tree", CLAUDE_CODE_SESSION_ID="a").returncode, 0)

class Dev(Setup):
    """One command for every project. The projects here are made of small scripts, so nothing real is built."""

    def setUp(self):
        super().setUp()
        self.app = self.repo("app")
        self.write("app/Makefile", "build:\n\t@echo built\n\ntest: gen\n\t@echo 'Ran 3 tests in 0.1s'; echo x >> runs\n\ngen:\n\t@true\n\n"
                                   "analyze:\n\t@echo 'a.c:1: error: no such name'; exit 1\n\nship:\n\t@git push origin main\n\nclean:\n\t@rm -rf /nowhere\n")
        self.write("app/.gitignore", "runs\n")
        self.write("app/web/package.json", json.dumps({"scripts": {"test": "echo 'Tests  1 failed | 4 passed (5)'; exit 1", "dev": "vite", "deploy": "wrangler deploy", "say": "echo"}}))
        self.write("app/web/node_modules/x/package.json", "{}")

    def dev(self, *args, where="app"):
        return self.run_it(BIN / "dev", *args, cwd=self.home / where, DEV_RUNS=str(self.home / "runs"), SETUP_HOME=str(self.home / ".claude"))

    def runs(self):
        return len((self.home / "app/runs").read_text().split()) if (self.home / "app/runs").exists() else 0

    def test_it_finds_the_parts_and_their_words(self):
        shown = self.dev().stdout
        self.assertIn("make build", shown)
        self.assertIn("lint   make analyze", shown)
        self.assertIn("run    npm run --silent dev", shown)
        for word in ("ship", "clean", "deploy", "node_modules"):
            self.assertNotIn(word, shown)

    def test_the_result_and_the_lines_that_matter(self):
        good, bad, web = self.dev("build", "make"), self.dev("lint", "make"), self.dev("test", where="app/web")
        self.assertEqual((good.returncode, "passed" in good.stdout, "built" in good.stdout), (0, True, False), good.stdout + good.stderr)
        self.assertEqual((bad.returncode != 0, "no such name" in bad.stdout), (True, True), bad.stdout + bad.stderr)
        self.assertEqual((web.returncode != 0, "5 tests, 1 failed" in web.stdout, "make" in web.stdout), (True, True, False), web.stdout + web.stderr)
        self.assertIn("no such name", self.dev("last", "make").stdout)

    def test_full_tests_run_once_on_the_same_files(self):
        first, second = self.dev("test", "make"), self.dev("test", "make")
        self.assertEqual((first.returncode, second.returncode, self.runs()), (0, 0, 1), first.stdout + second.stdout)
        self.assertIn("exactly these files", second.stdout)
        self.dev("test", "make", "--again")
        self.assertEqual(self.runs(), 2)
        self.write("app/new.txt", "1")
        self.dev("test", "make")
        self.assertEqual(self.runs(), 3)

    def test_the_size_of_a_change_names_its_path(self):
        git = lambda *a: subprocess.run(["git", "-C", str(self.home / "app"), *a], check=True, capture_output=True)
        size = lambda: self.dev("size", "start").stdout
        for name in ("src/list.swift", "src/SyncManager.swift", "docs/a.md"):
            self.write(f"app/{name}", "one\n")
        git("add", "-A"); git("-c", "user.name=a", "-c", "user.email=a@b", "commit", "-qm", "start"); git("branch", "start")
        self.assertIn("nothing has changed", size())
        self.write("app/docs/a.md", "two\n")
        self.assertTrue(size().startswith("words:"), size())
        self.write("app/src/list.swift", "two\n")
        self.assertTrue(size().startswith("quick: 1 code file,"), size())
        self.write("app/Tests/ListTests.swift", "a test\n" * 400)
        self.assertTrue(size().startswith("quick:"), size())  # tests never make a change bigger
        self.write("app/src/list.swift", 'run("DELETE FROM notes")\n')
        self.assertTrue(size().startswith("careful:"), size())
        self.write("app/src/list.swift", "two\n")
        self.write("app/.claude/kit.json", '{"careful": ["^src/list"]}')
        self.assertTrue(size().startswith("careful:"), size())
        (self.home / "app/.claude/kit.json").unlink()
        self.write("app/src/SyncManager.swift", "two\n")
        self.assertIn("SyncManager.swift", size())
        git("add", "-A"); git("-c", "user.name=a", "-c", "user.email=a@b", "commit", "-qm", "the fix")
        self.assertTrue(size().startswith("careful:"), size())
        self.write("app/src/new.swift", "line\n" * 151)
        self.assertTrue(size().startswith("full:"), size())
        self.assertEqual(self.dev("size", "nowhere").returncode, 2)

    def test_what_counts_as_code_and_whose_change_it_is(self):
        git = lambda *a, where="app": subprocess.run(["git", "-c", "user.name=a", "-c", "user.email=a@b", "-C", str(self.home / where), *a], check=True, capture_output=True)
        git("add", "-A"); git("commit", "-qm", "start"); git("branch", "start")
        for name, path in {"bin/tool": "quick", "docs/openapi.yaml": "quick", "src/FetchLatest.swift": "quick", "Dockerfile": "quick",
                           "web/tests/a.js": "quick", "docs/page.html": "words", "requirements.txt": "quick", "docs/specs/payments.yaml": "careful", "spec/pay_spec.rb": "quick", "notes.txt": "words", "l10n/de.json": "words", "a.png": "words"}.items():
            file = self.write(f"app/{name}", "one\n")
            self.assertTrue(self.dev("size", "start").stdout.startswith(path), f"{name}: {self.dev('size', 'start').stdout}")
            file.unlink()
        self.write("app/src/FetchLatest.swift", "line\n" * 200)
        self.assertTrue(self.dev("size", "start").stdout.startswith("full:"))
        inner = self.repo("app/other")
        self.write("app/other/package.json", json.dumps({"scripts": {"test": "true"}}))
        git("add", "-A", where="app/other"); git("commit", "-qm", "start", where="app/other"); git("branch", "start", where="app/other")
        self.assertTrue(inner.is_dir())
        self.assertIn("nothing has changed", self.dev("size", "other", "start").stdout)
        self.assertEqual(self.dev("size", "start", "main").returncode, 2)

    def test_it_never_deploys_cleans_or_guesses(self):
        for args in (["deploy"], ["clean"], ["ship"], ["build", "nowhere"], ["test", "--fast"], ["run", "x"]):
            r = self.dev(*args)
            self.assertEqual(r.returncode, 2, f"{args}: {r.stdout}{r.stderr}")
        self.write("app/.claude/dev.json", json.dumps({"parts": {"make": {"dir": ".", "ship": "git push origin main"}}}))
        self.assertIn("on purpose", self.dev("ship", "make").stdout)

    def test_the_project_s_own_file_wins(self):
        self.write("app/.claude/dev.json", json.dumps({"default": ["own"], "parts": {"own": {"dir": ".", "build": "echo mine", "one": "echo {tests}", "each": "-t {}", "gen": False}}}))
        self.assertIn("own build: echo mine", self.dev("build", "--dry").stdout)
        self.assertIn("own test: echo -t A/b", self.dev("test", "A/b", "--dry").stdout)
        self.assertNotIn("gen ", self.dev().stdout.split("web")[0])
        r = self.dev("test", "A/b")
        self.assertEqual((r.returncode, "no test ran" in r.stdout), (1, True), r.stdout)

    def web(self, **scripts):
        self.write("site/package.json", json.dumps({"scripts": scripts}))

    def test_two_parts_of_the_file_may_share_a_folder(self):
        for names in (("ios", "android"), ("app", "make"), ("make", "app")):
            with self.subTest(names):
                self.write("app/.claude/dev.json", json.dumps({"only_these": names[0] == "ios", "parts": {n: {"dir": ".", "build": f"echo {n}"} for n in names}}))
                shown = self.dev().stdout
                self.assertEqual([n for n in names if f"build  echo {n}\n" in shown], list(names), shown)

    def test_what_a_script_really_does_decides(self):
        self.web(build="rm -rf dist && echo ok", ship="npm run build && npm run deploy", out="./scripts/deploy.sh", deploy="x",
                 dev="remotion studio", test="echo 'Tests  2 passed (2)' # serve")
        self.assertEqual(self.dev("build", where="site").returncode, 0)
        for word in ("ship", "out"):
            self.assertEqual(self.dev(word, where="site").returncode, 2, word)
        self.assertNotIn("keeps running", self.dev("test", where="site").stdout)
        self.assertIn("2 tests, 0 failed", self.dev("test", "--again", where="site").stdout)
        self.web(dev="echo the address")
        self.assertIn("the address", self.dev("run", where="site").stdout)

    def test_options_reach_the_script(self):
        self.web(test="playwright test")
        self.write(".claude/bin/heavy")
        self.assertIn("test -- --grep login   (in ., in the queue)", self.dev("test", "--dry", "--", "--grep", "login", where="site").stdout)

    def started(self):
        """Waits until the build itself runs; on a busy machine that takes longer than any fixed pause."""
        end = time.time() + 40
        while not (self.home / "app/started").exists() and time.time() < end:
            time.sleep(0.05)

    def test_two_runs_at_once_keep_their_own_result(self):
        self.write("app/Makefile", "test:\n\t@cat n; touch started; sleep 1.5; echo\n")
        env = {**self.env, "DEV_RUNS": str(self.home / "runs"), "SETUP_HOME": str(self.home / ".claude")}
        self.write("app/n", "Ran 5 tests in 1s")
        one = subprocess.Popen([str(BIN / "dev"), "test", "make"], cwd=self.app, env=env, stdout=subprocess.PIPE, text=True)
        self.started()
        self.write("app/n", "Ran 2 tests in 1s")
        two = self.dev("test", "make")
        self.assertIn("5 tests", one.communicate()[0])
        self.assertIn("2 tests", two.stdout)

    def test_android_never_reaches_a_phone_nobody_named(self):
        self.write("phone/gradlew", "#!/bin/sh\necho installed\n").chmod(0o755)
        r = self.dev("run", where="phone")
        self.assertEqual((r.returncode, "installed" in r.stdout), (2, False), r.stdout + r.stderr)

    def test_an_unchanged_android_test_passes(self):
        self.write("phone/gradlew", "#!/bin/sh\necho 'Task :domain:test UP-TO-DATE'\n").chmod(0o755)
        self.assertIn("name an Android test", self.dev("test", "domain:", where="phone").stderr)
        self.assertIn("adds two amounts", self.dev("--dry", "test", "domain:MoneyTest.adds two amounts", where="phone").stdout)
        r = self.dev("test", "domain:MoneyTest", where="phone")
        self.assertEqual((r.returncode, "nothing changed" in r.stdout), (0, True), r.stdout + r.stderr)

    def test_two_android_tests_of_one_module_both_run(self):
        self.write("phone/gradlew", "#!/bin/sh\n:\n").chmod(0o755)
        shown = self.dev("--dry", "test", "domain:MoneyTest", "data:RowTest", "domain:RateTest", where="phone").stdout
        self.assertIn(":domain:test --tests '*MoneyTest*' --tests '*RateTest*' :data:test --tests '*RowTest*'", shown)
        self.assertEqual(shown.count(":domain:test"), 1, shown)

    def test_a_phone_that_belongs_to_another_project_comes_last(self):
        phones = [{"udid": "A", "name": "iPhone 1", "state": "Shutdown"}, {"udid": "B", "name": "iPhone 2", "state": "Booted"}]
        self.write("fake/xcrun", f"#!/bin/sh\necho '{json.dumps({'devices': {'x': phones}})}'\n").chmod(0o755)
        self.write(".claude/devices.json", json.dumps({"main": [{"id": "A", "kind": "ios", "use": "Other"}]}))
        self.write("new/project.yml", "name: New\n")
        r = self.run_it(BIN / "dev", "test", "--dry", cwd=self.home / "new", SETUP_HOME=str(self.home / ".claude"), PATH=f"{self.home}/fake:{os.environ['PATH']}")
        self.assertIn("id=B", r.stdout)

    def test_the_home_folder_is_no_project(self):
        self.assertIn("not a project", self.dev("build", where=".").stderr)
        self.run_it("git", "init", "-q", cwd=self.home)
        self.write("fresh/Makefile", "build:\n\t@true\n")
        self.assertEqual(self.dev("build", where="fresh").returncode, 0)

    def test_the_name_of_a_test_is_no_deploy(self):
        self.write("py/.claude/dev.json", json.dumps({"parts": {"py": {"dir": ".", "one": "echo 'Ran 1 test in 0s'; echo {tests}", "each": "{}"}}}))
        self.assertEqual(self.dev("test", "tests/test_upload.py", where="py").returncode, 2)
        self.write("py/pytest.ini")
        self.assertEqual(self.dev("test", "tests/test_upload.py", where="py").returncode, 0)

    def test_stopping_it_stops_the_build(self):
        self.write("app/Makefile", "build:\n\t@touch started; sleep 59.3; true\n")
        job = subprocess.Popen([str(BIN / "dev"), "build", "make"], cwd=self.app, stdout=subprocess.DEVNULL,
                               env={**self.env, "DEV_RUNS": str(self.home / "runs"), "SETUP_HOME": str(self.home / ".claude")})
        self.started()
        job.terminate()
        self.assertEqual(job.wait(40), 143)
        self.assertNotEqual(subprocess.run(["pgrep", "-f", "^sleep 59.3"], capture_output=True).returncode, 0)

    def test_an_empty_folder(self):
        self.write("empty/a.txt", "")
        self.assertIn("nothing here", self.dev(where="empty").stdout)
        self.assertEqual(self.dev("build", where="empty").returncode, 2)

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

    def test_without_a_list_it_says_so(self):
        r = self.run_it(BIN / "sync-setup", "check")
        self.assertEqual(r.returncode, 2)
        self.assertIn("does not exist", r.stderr)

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

class Agents(Setup):
    def hook(self, word, cwd=None, session="s1", **more):
        return self.run_it(HOOKS / "agent_limit.py", word, given={"session_id": session, "cwd": str(cwd or self.home), "tool_name": "Agent", **more})

    def ask(self, **more):
        return self.hook("--start", **more).returncode == 0

    def runs(self, name, **more):
        self.assertTrue(self.ask(**more))
        self.hook("--began", agent_id=name, agent_type="kit:scout", **more)

    def agents(self, *words, session="s1", **env):
        return self.run_it(BIN / "agents", *words, CLAUDE_CODE_SESSION_ID=session, **env)

    def test_without_a_setting_there_is_no_limit(self):
        for n in range(25):
            self.runs(f"a{n}")
        self.assertIn("no limit", self.agents().stdout)
        self.assertIn("25 work now", self.agents().stdout)

    def test_a_limit_set_while_agents_work(self):
        self.runs("a")
        self.runs("b")
        self.assertIn("At most 2", self.agents("2").stdout)
        r = self.hook("--start")
        self.assertEqual(r.returncode, 2)
        self.assertIn("2 work now", r.stderr)
        self.assertTrue(self.ask(session="s2"))                          # another session has its own
        self.hook("--stop", agent_id="a", agent_type="kit:scout")
        self.assertTrue(self.ask())
        self.assertFalse(self.ask())                                     # the place is taken before the agent starts
        self.agents("all")
        self.assertTrue(self.ask())

    def test_the_session_wins_over_its_start_and_over_the_project(self):
        repo = self.repo("app")
        self.write("app/.claude/kit.json", '{"agents": 1}')
        self.write("app/src/x")
        self.runs("a", cwd=repo / "src")
        self.assertFalse(self.ask(cwd=repo / "src"))
        env = {"KIT_AGENTS": "2"}
        given = {"session_id": "s1", "cwd": str(repo)}
        self.assertEqual(self.run_it(HOOKS / "agent_limit.py", "--start", given=given, **env).returncode, 0)
        self.assertEqual(self.run_it(HOOKS / "agent_limit.py", "--start", given=given, **env).returncode, 2)
        self.agents("3")
        self.assertEqual(self.run_it(HOOKS / "agent_limit.py", "--start", given=given, **env).returncode, 0)
        self.assertIn("At most 1 agents", self.run_it(HOOKS / "session_start.py", given={"cwd": str(repo)}).stdout)

    def test_many_at_the_same_moment(self):
        self.agents("3")
        given = json.dumps({"session_id": "s1", "cwd": str(self.home)})
        started = [subprocess.Popen([str(HOOKS / "agent_limit.py"), "--start"], stdin=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, env=self.env) for _ in range(8)]
        for p in started:
            p.stdin.write(given)
            p.stdin.close()
        self.assertEqual(sorted(p.wait() for p in started), [0] * 3 + [2] * 5)

    def test_a_lost_agent_gives_its_place_back(self):
        self.agents("1")
        self.runs("a")
        file = self.home / ".claude/state/kit-agents/s1.json"
        data = json.loads(file.read_text())
        data["works"]["a"]["at"] -= 3 * 3600
        file.write_text(json.dumps(data))
        self.assertTrue(self.ask())
        data = json.loads(file.read_text())
        data["asked"] = [time.time() - 300]
        file.write_text(json.dumps(data))
        self.assertTrue(self.ask())

    def test_a_builder_with_a_next_brief_keeps_its_place(self):
        queue = self.home / "queue"
        queue.mkdir()
        (queue / "01-a.md").write_text("x")
        log = self.write("agent.jsonl", json.dumps({"type": "user", "message": {"content": f"Queue: {queue}\n"}}) + "\n")
        given = {"session_id": "s1", "agent_id": "b", "agent_type": "kit:builder", "agent_transcript_path": str(log), "last_assistant_message": "Done."}
        self.agents("1")
        self.runs("b")
        for left in ("1 work now", "0 work now"):
            self.hook("--stop", **{k: v for k, v in given.items() if k != "session_id"})
            self.assertEqual(self.run_it(HOOKS / "builder_stop.py", given=given).returncode, 0)
            self.assertIn(left, self.agents().stdout)

    def test_odd_words_change_nothing(self):
        self.agents("2")
        for words in (("many",), ("-1",), ("2", "3"), ("1.5",)):
            self.assertNotEqual(self.agents(*words).returncode, 0, words)
        self.assertIn("At most 2", self.agents().stdout)
        self.write("app/.claude/kit.json", "not json")
        self.assertTrue(self.ask(cwd=self.home / "app", session="s3"))
        self.assertNotEqual(self.run_it(BIN / "agents", "2").returncode, 0)

class Start(Setup):
    def test_it_says_where_the_work_stands(self):
        repo = self.repo("app")
        self.write("app/HANDOFF.md")
        out = self.run_it(HOOKS / "session_start.py", given={"cwd": str(repo)}).stdout
        self.assertIn("app: on main, 1 files not committed", out)
        self.assertIn("HANDOFF.md", out)
        self.assertIn("one /code-review high", out)

    def log(self, count, cost=2, work=600):
        """A conversation that was compacted `count` times: `work` seconds of work, then a pause of `cost` seconds before it goes on."""
        now, rows = 1.79e9, []
        def row(kind, seconds, **more):
            nonlocal now
            now += seconds
            rows.append(json.dumps({"type": kind, "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(now)) + ".000Z", **more}, separators=(",", ":")))
        for _ in range(count):
            row("assistant", work, message={"content": [{"type": "text", "text": "done"}]})
            row("system", 0, subtype="compact_boundary")
            row("assistant", cost, message={"content": [{"type": "tool_use", "name": "Edit", "input": {}}]})
        return self.write("projects/p/one.jsonl", "\n".join(rows) + "\n")

    def long(self, log, source="compact", where=None, **more):
        given = {"cwd": str(where or self.home), "source": source, "transcript_path": str(log), "session_id": "one", **more}
        return next((x for x in self.run_it(HOOKS / "session_start.py", given=given).stdout.splitlines() if x.startswith("This conversation is long")), "")

    def test_a_long_conversation_is_asked_for_a_handoff(self):
        self.assertIn("(40 or more compactions, and 0% of the time", self.long(self.log(300)))
        self.assertEqual(self.long(self.log(40), source="startup"), "")
        self.assertEqual(self.long(self.log(40), agent_id="a"), "")
        self.assertEqual(self.long(self.log(39)), "")
        self.assertEqual(self.long(self.log(19, cost=500)), "")                 # slow, but short
        self.assertIn("20 compactions", self.long(self.log(20, cost=500)))
        repo = self.repo("app")
        self.write("app/.claude/kit.json", '{"handoff": 10}')
        self.assertIn("a handoff is due", self.long(self.log(10), where=repo))
        self.write("app/.claude/kit.json", '{"handoff": false}')
        self.assertEqual(self.long(self.log(90), where=repo), "")

    def handoff(self, *args, cwd=None):
        return self.run_it(HOOKS.parent / "skills/handoff/scripts/handoff.py", *args, cwd=cwd, CLAUDE_CODE_SESSION_ID="one", HEAVY_DIR=str(self.home / "q"))

    def test_a_handoff_keeps_the_words_and_is_checked(self):
        repo, key = self.repo("app"), "ghp_" + "a" * 36
        self.run_it("git", "worktree", "add", "-q", self.home / "tree", cwd=repo)
        person = {"origin": {"kind": "human"}}
        rows = [{"type": "user", **person, "message": {"content": "build <b> the shop"}},
                {"type": "user", "message": {"content": "This session is being continued from before: build"}},
                {"type": "user", "isMeta": True, "message": {"content": "machine words"}},
                {"type": "user", "origin": {"kind": "task-notification"}, "message": {"content": "a task ended"}},
                {"type": "attachment", "attachment": {"type": "queued_command", **person, "prompt": [{"type": "text", "text": "<system-reminder>\nnoise\n</system-reminder>\nnever push"}]}},
                {"type": "user", **person, "message": {"content": [{"type": "text", "text": f"the key is {key}"}]}},
                {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "t", "name": "Bash", "input": {"command": "make x"}}]}},
                {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "t", "is_error": True, "content": [{"type": "text", "text": "Exit code 2\nno rule for x"}]}]}},
                {"type": "pr-link", "prUrl": "https://github.com/a/b/pull/9"}]
        self.write(".claude/projects/p/one.jsonl", "".join(json.dumps({**r, "timestamp": f"2026-12-25T10:{n:02}:00.000Z"}, separators=(",", ":")) + "\n" for n, r in enumerate(rows)))
        self.write(".claude/CLAUDE.md")
        r = self.handoff("collect", "shop", cwd=self.home / "tree")
        self.assertIn("3 messages", r.stdout, r.stderr)
        folder = repo / ".handoff/shop"                                   # in the main folder, not in the worktree
        words, trace = (folder / "WORDS.md").read_text(), (folder / "TRACE.md").read_text()
        self.assertEqual([w in words for w in ("build <b> the shop", "never push", "(a key, masked)", key, "noise", "machine", "a task ended", "continued")], [True] * 3 + [False] * 5)
        self.assertIn("1x Bash: make x | no rule for x", trace)
        self.assertIn("https://github.com/a/b/pull/9", trace)
        self.assertEqual(self.run_it("git", "status", "--porcelain", cwd=repo).stdout, "")
        self.assertEqual(self.handoff("check", folder).returncode, 1)
        for page in ("START.md", "MISTAKES.md", "PROMPT.md"):
            (folder / page).write_text(re.sub(r"\[\[fill in[^\]]*\]\]", "done", (folder / page).read_text()))
        r = self.handoff("check", folder)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.handoff("collect", "shop", cwd=repo)
        self.assertIn("done", (folder / "START.md").read_text())                 # what was written stays
        self.assertIn(f"Its handoff is in {folder}", self.long(self.log(40)))
        self.assertIn("handoff/shop/START.md", self.run_it(HOOKS / "session_start.py", given={"cwd": str(self.home / "tree")}).stdout)
        self.write("My App/main.py")
        (folder / "START.md").write_text((folder / "START.md").read_text() + f"\nWork in {self.home}/My App itself, see `{HOOKS}/session_start.py:12` and the routes `/api/v1/orders` and `/library/{{id}}/books`.\n")
        self.assertEqual(self.handoff("check", folder).returncode, 0)
        self.write("app/docs/run/keep")
        r = self.handoff("collect", "--in", repo / "docs/run", cwd=repo)
        self.assertEqual((r.returncode, "git does not ignore" in r.stderr, (repo / "docs/run/WORDS.md").exists()), (1, True, False))
        (folder / "START.md").write_text((folder / "START.md").read_text() + f"\nSee `{self.home}/gone/x.md`. {key}\n")
        r = self.handoff("check", folder)
        self.assertEqual((r.returncode, "does not exist" in r.stdout, "holds a key" in r.stdout), (1, True, True), r.stdout)

    def test_it_never_fails(self):
        for given in ({}, {"source": "compact", "transcript_path": "/nowhere"},  {"cwd": "/nowhere"}, {"cwd": str(self.home)}):
            self.assertEqual(self.run_it(HOOKS / "session_start.py", given=given).returncode, 0)

class Plugin(Setup):
    def links(self, kit=HOOKS.parent):
        return self.run_it(kit / "hooks" / "session_start.py", "--links")

    def copy(self, where):
        """The parts of the kit that the addresses need, in a folder as Claude Code keeps a downloaded version."""
        for part in ("hooks/session_start.py", "hooks/merge_rule.py", "hooks/agent_limit.py", "hooks/long_session.py", "bin/heavy", ".claude-plugin/plugin.json"):
            self.write(f"{where}/{part}", (HOOKS.parent / part).read_text()).chmod(0o755)
        return self.home / where

    def test_every_hook_it_names_can_run(self):
        listed = json.loads((HOOKS / "hooks.json").read_text())["hooks"]
        commands = [h["command"] for groups in listed.values() for g in groups for h in g["hooks"]]
        self.assertEqual(len(commands), 10)
        for c in commands:
            path = Path(c.split('"')[1].replace("${CLAUDE_PLUGIN_ROOT}", str(HOOKS.parent)))
            self.assertTrue(os.access(path, os.X_OK), c)

    def test_every_file_its_texts_name_exists(self):
        root, seen = HOOKS.parent, 0
        for page in root.rglob("*.md"):
            for at in re.findall(r"(?:\$\{CLAUDE_PLUGIN_ROOT\}|~/\.claude/kit)/([\w./-]*\w)", page.read_text()):
                seen += 1
                self.assertTrue((root / at).exists(), f"{page.name} names {at}")
            self.assertNotIn("~/.claude/skills/", page.read_text(), page.name)
        self.assertGreater(seen, 5)

    def test_the_fixed_addresses(self):
        self.write(".claude/bin/dev", "my own")
        self.links()
        self.assertEqual((self.home / ".claude/kit").resolve(), HOOKS.parent)
        self.assertEqual((self.home / ".claude/bin/heavy").resolve(), BIN / "heavy")
        self.assertEqual((self.home / ".claude/bin/dev").read_text(), "my own")

    def test_a_new_version_moves_the_addresses_and_a_folder_of_ones_own_stays(self):
        old, new = (self.copy(f".claude/plugins/cache/k/kit/{v}") for v in ("1", "2"))
        self.links(old)
        self.links(new)
        self.assertEqual((self.home / ".claude/bin/heavy").resolve(), new / "bin/heavy")
        mine = self.copy("work/kit")
        self.links(mine)                      # a session that loads the person's own folder takes the address
        self.links(new)                       # and a downloaded version does not take it back
        self.assertEqual((self.home / ".claude/kit").resolve(), mine)

    def test_a_session_starts_with_no_addresses_to_write(self):
        self.write(".claude/kit/notes.md")
        self.assertEqual(self.run_it(HOOKS / "session_start.py", given={"cwd": str(self.home)}).returncode, 0)
        self.assertFalse((self.home / ".claude/bin/heavy").exists())

if __name__ == "__main__":
    unittest.main()
