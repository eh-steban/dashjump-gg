#!/usr/bin/env python3
"""Tests for scripts/learn. Usage: python3 scripts/tests/test_learn.py"""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

MODULE = "gitdir: ../.git/modules/private\n"
LEARN = Path(__file__).resolve().parents[1] / "learn"


class Learn(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        self.folder = self.root / "private/learnings"
        self.folder.mkdir(parents=True)
        (self.root / ".git").mkdir()
        (self.root / "private/.git").write_text(MODULE)
        (self.root / "scripts").mkdir()
        (self.root / "parser/src").mkdir(parents=True)
        self.tmp = self.root / "tmp"
        self.tmp.mkdir()
        self.script = self.root / "scripts/learn"
        shutil.copy(LEARN, self.script)

    def run_learn(self, *args, stdin=""):
        return subprocess.run(
            [sys.executable, str(self.script), *args],
            check=False,
            input=stdin,
            capture_output=True,
            text=True,
            env={"TMPDIR": str(self.tmp), "PATH": "/usr/bin:/bin"},
        )

    def add(self, slug="tick-rate", source="branch-a", paths="parser/src/**"):
        return self.run_learn(
            "add", slug, "--summary", "64 ticks", "--paths", paths,
            "--by", "rust-parser", "--source", source,
            "--evidence", "ran a probe",
        )

    def see(self, source, evidence="ran it again"):
        return self.run_learn(
            "see", "tick-rate", "--by", "x", "--source", source,
            "--evidence", evidence,
        )

    def hook(self, path="parser/src/main.rs", agent=None):
        event = {
            "session_id": "s1",
            "tool_input": {"file_path": str(self.root / path)},
        }
        if agent:
            event["agent_id"] = agent
        result = self.run_learn("hook", stdin=json.dumps(event))
        self.assertEqual(result.returncode, 0)
        if not result.stdout:
            return ""
        output = json.loads(result.stdout)["hookSpecificOutput"]
        return output["additionalContext"]

    def test_third_independent_sighting_reaches_the_owner(self):
        self.add()
        self.assertNotIn("READY", self.see("branch-b").stdout)
        self.assertIn("nothing waits", self.run_learn("review").stdout)
        self.assertIn("READY", self.see("branch-c").stdout)
        self.assertIn("READY tick-rate", self.run_learn("review").stdout)

    def test_same_source_counts_once(self):
        self.add()
        result = self.see("branch-a")
        self.assertEqual(result.returncode, 2)
        self.assertIn("already counted", result.stderr)

    def test_sighting_needs_evidence(self):
        self.add()
        self.assertEqual(self.see("branch-b", evidence=" ").returncode, 2)

    def test_sightings_never_confirm_without_the_owner(self):
        self.add()
        for source in ("b", "c", "d", "e"):
            self.see(source)
        text = (self.folder / "tick-rate.md").read_text()
        self.assertIn("status: noted", text)

    def test_promote_records_the_owners_words(self):
        self.add()
        bare = self.run_learn("promote", "tick-rate")
        self.assertNotEqual(bare.returncode, 0)
        self.run_learn("promote", "tick-rate", "--owner-said", "yes, do", "--early")
        text = (self.folder / "tick-rate.md").read_text()
        self.assertIn("status: confirmed", text)
        self.assertIn("yes, do", text)
        self.assertEqual(self.run_learn("check").returncode, 0)

    def test_hand_written_confirmation_fails_the_check(self):
        self.add()
        path = self.folder / "tick-rate.md"
        text = path.read_text()
        path.write_text(text.replace("status: noted", "status: confirmed"))
        self.assertIn("without the owner", self.run_learn("check").stdout)

    def test_one_dispute_reaches_the_owner(self):
        self.add()
        self.run_learn("promote", "tick-rate", "--owner-said", "yes", "--early")
        self.run_learn(
            "dispute", "tick-rate", "--by", "x", "--source", "b",
            "--evidence", "saw 60",
        )
        self.assertIn("DISPUTED tick-rate", self.run_learn("review").stdout)
        self.assertIn("DISPUTED", self.hook())

    def test_hook_tells_each_agent_once(self):
        self.add()
        self.assertIn("unverified, 1 sighting)", self.hook())
        self.assertEqual(self.hook(), "")
        self.assertIn("tick-rate", self.hook(agent="sub-1"))

    def test_hook_is_silent_elsewhere(self):
        self.add()
        self.assertEqual(self.hook("frontend/x.ts"), "")
        self.assertEqual(self.run_learn("hook", stdin="not json").returncode, 0)

    def test_hook_survives_a_broken_file(self):
        self.add()
        (self.folder / "broken.md").write_text("no frontmatter")
        self.assertIn("tick-rate", self.hook())
        self.assertEqual(self.run_learn("check").returncode, 1)

    def test_hook_shows_confirmed_first_and_limits_the_rest(self):
        for n in range(7):
            self.add(slug=f"note-{n}")
        self.run_learn("promote", "note-6", "--owner-said", "yes", "--early")
        context = self.hook()
        self.assertLess(context.index("note-6"), context.index("note-0"))
        self.assertIn("2 more", context)

    def test_replaced_findings_are_not_shown(self):
        self.add()
        self.run_learn("replace", "tick-rate", "--owner-said", "wrong")
        self.assertEqual(self.hook(), "")
        self.assertEqual(self.run_learn("find").stdout, "")

    def test_failed_save_keeps_the_finding(self):
        self.add()
        path = self.folder / "tick-rate.md"
        before = path.read_bytes()
        result = self.see("branch-b", evidence="bad \udcff byte")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(path.read_bytes(), before)

    def test_agents_recording_at_once_all_count(self):
        self.add(source="s0")
        with ThreadPoolExecutor(8) as pool:
            codes = list(pool.map(
                lambda n: self.see(f"s{n}").returncode, range(1, 25)))
        self.assertEqual(set(codes), {0})
        text = (self.folder / "tick-rate.md").read_text()
        self.assertEqual(text.count("| seen |"), 25)

    def test_respelled_source_counts_once(self):
        self.add(source="s1")
        for source in ("S1", "s1.", "s-1"):
            self.assertEqual(self.see(source).returncode, 2)

    def test_promote_needs_the_queue_unless_early(self):
        self.add()
        args = ("promote", "tick-rate", "--owner-said", "yes")
        self.assertEqual(self.run_learn(*args).returncode, 2)
        self.assertEqual(self.run_learn(*args, "--early").returncode, 0)

    def test_body_cannot_forge_sightings(self):
        result = self.run_learn(
            "add", "forged", "--summary", "x", "--paths", "parser/src/**",
            "--by", "a", "--source", "s", "--evidence", "e", "--body",
            "text\n## Sightings\n- 2026-01-01 | seen | b | t | e",
        )
        self.assertEqual(result.returncode, 2)
        self.assertFalse((self.folder / "forged.md").exists())

    def test_one_broken_file_does_not_hide_the_rest(self):
        self.add()
        (self.folder / "broken.md").write_text("no frontmatter")
        result = self.run_learn("find")
        self.assertIn("tick-rate", result.stdout)
        self.assertIn("broken.md", result.stderr)
        self.assertEqual(self.run_learn("check").returncode, 1)

    def test_worktree_inside_the_repo_does_not_use_its_findings(self):
        self.add()
        nested = self.root / ".claude/worktrees/n/scripts"
        nested.mkdir(parents=True)
        (nested.parent / ".git").write_text("gitdir: /r/.git/worktrees/n\n")
        self.script = nested / "learn"
        shutil.copy(LEARN, self.script)
        result = self.see("branch-b")
        self.assertEqual(result.returncode, 2)
        self.assertIn("not checked out", result.stderr)

    def test_file_inside_a_submodule_still_gets_findings(self):
        self.add(paths="private/specs/**")
        (self.root / "private/specs").mkdir()
        self.assertIn("tick-rate", self.hook("private/specs/a.md"))

    def other_checkout(self, listed):
        """Another folder that says it is worktree w of this repository."""
        other = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, other)
        shutil.copytree(self.folder, other / "private/learnings")
        module = self.root / ".git/worktrees/w/modules/private"
        (other / "private/.git").write_text(f"gitdir: {module}\n")
        (other / "parser/src").mkdir(parents=True)
        entry = self.root / ".git/worktrees/w"
        entry.mkdir(parents=True)
        (other / ".git").write_text(f"gitdir: {entry}\n")
        owner = other if listed else self.root / "elsewhere"
        (entry / "gitdir").write_text(f"{owner}/.git\n")
        return other

    def test_hook_ignores_a_folder_that_claims_to_be_a_worktree(self):
        self.add()
        other = self.other_checkout(listed=False)
        self.assertEqual(self.hook(other / "parser/src/main.rs"), "")

    def test_hook_serves_a_sibling_worktree(self):
        self.add()
        other = self.other_checkout(listed=True)
        self.assertIn("tick-rate", self.hook(other / "parser/src/main.rs"))

    def test_hook_run_from_a_worktree_serves_the_main_checkout(self):
        self.add()
        other = self.other_checkout(listed=True)
        (other / "scripts").mkdir()
        self.script = other / "scripts/learn"
        shutil.copy(LEARN, self.script)
        self.assertIn("tick-rate", self.hook())

    def test_hook_ignores_findings_that_are_not_the_submodule(self):
        self.add()
        (self.root / "private/.git").unlink()
        self.assertEqual(self.hook(), "")

    def test_replaced_finding_cannot_be_disputed_back(self):
        self.add()
        self.run_learn("replace", "tick-rate", "--owner-said", "wrong")
        result = self.run_learn(
            "dispute", "tick-rate", "--by", "x", "--source", "b",
            "--evidence", "e",
        )
        self.assertEqual(result.returncode, 2)
        self.assertEqual(self.hook(), "")

    def test_text_changed_after_promotion_is_not_confirmed(self):
        self.add()
        self.run_learn(
            "promote", "tick-rate", "--owner-said", "yes", "--early")
        path = self.folder / "tick-rate.md"
        self.assertEqual(self.run_learn("check").returncode, 0)
        path.write_text(path.read_text().replace("64 ticks", "60 ticks"))
        self.assertEqual(self.run_learn("check").returncode, 1)
        self.assertIn("(unverified", self.hook())

    def test_add_does_not_overwrite(self):
        self.add()
        self.see("branch-b")
        self.assertEqual(self.add(source="other").returncode, 2)
        text = (self.folder / "tick-rate.md").read_text()
        self.assertIn("branch-b", text)

    def test_slug_cannot_leave_the_folder(self):
        (self.root / "private/secret.md").write_text("---\na: b\n---\nx\n")
        self.assertEqual(self.run_learn("show", "../secret").returncode, 2)

    def test_replaced_finding_stays_replaced(self):
        self.add()
        self.run_learn("replace", "tick-rate", "--owner-said", "wrong")
        self.assertEqual(self.see("branch-b").returncode, 2)
        again = self.run_learn(
            "promote", "tick-rate", "--owner-said", "yes", "--early")
        self.assertEqual(again.returncode, 2)

    def test_replacement_must_exist_and_differ(self):
        self.add()
        for slug in ("missing", "tick-rate"):
            result = self.run_learn(
                "replace", "tick-rate", "--owner-said", "x", "--with", slug)
            self.assertEqual(result.returncode, 2)

    def test_separators_in_text_do_not_break_the_file(self):
        self.add()
        self.see("branch-b", evidence="a | b\n- c | d")
        self.assertEqual(self.run_learn("check").returncode, 0)
        self.assertIn("branch-b", self.run_learn("show", "tick-rate").stdout)

    def test_who_and_where_are_required(self):
        self.add()
        for by, source in ((" ", "s"), ("x", " "), ("x", "-")):
            result = self.run_learn(
                "see", "tick-rate", "--by", by, "--source", source,
                "--evidence", "e",
            )
            self.assertEqual(result.returncode, 2)

    def test_check_flags_each_missing_part(self):
        self.add()
        path = self.folder / "tick-rate.md"
        good = path.read_text()
        for old, new in (("status: noted", "status: maybe"),
                         ("summary: 64 ticks", "summary:"),
                         ("paths: parser/src/**", "paths:"),
                         ("| seen |", "| heard |")):
            with self.subTest(new=new):
                path.write_text(good.replace(old, new))
                self.assertEqual(self.run_learn("check").returncode, 1)

    def test_find_needs_every_word(self):
        self.add()
        self.assertIn("tick-rate", self.run_learn("find", "64").stdout)
        self.assertEqual(self.run_learn("find", "64", "zebra").stdout, "")

    def test_long_summary_is_cut_in_the_hook(self):
        self.run_learn(
            "add", "long", "--summary", "y" * 900, "--paths",
            "parser/src/**", "--by", "a", "--source", "s", "--evidence", "e")
        self.assertLess(len(self.hook()), 700)

    def test_unpromoted_confirmation_is_not_shown_as_confirmed(self):
        self.add()
        path = self.folder / "tick-rate.md"
        path.write_text(path.read_text().replace("noted", "confirmed"))
        self.assertIn("(unverified", self.hook())

    def test_double_star_matches_the_top_folder_too(self):
        self.add(paths="parser/**/*.rs")
        self.assertIn("tick-rate", self.hook("parser/top.rs"))

    def test_check_flags_a_path_that_matches_nothing(self):
        self.add(paths="gone/**")
        self.assertIn("matches nothing", self.run_learn("check").stdout)


if __name__ == "__main__":
    unittest.main()
