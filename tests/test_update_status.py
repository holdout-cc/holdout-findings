"""Unit tests for scripts/update_status.py and scripts/check.py. Offline; run with
    python -m unittest discover -s tests
from the repository root."""
import copy
import io
import json
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import check  # noqa: E402
import update_status as us  # noqa: E402

OWNER = "acme/env"
ISSUE_URL = "https://github.com/acme/env/issues/7"


def pr(number, *, repo=OWNER, private=False, merged=False, state="OPEN", draft=False, author="someone",
       title="Refactor", body="", reviews=(), comments=(), association="NONE"):
    return {"url": f"https://github.com/{repo}/pull/{number}", "number": number, "state": state,
            "authorAssociation": association,
            "merged": merged, "isDraft": draft, "title": title, "body": body, "author": {"login": author},
            "repository": {"nameWithOwner": repo, "isPrivate": private},
            "reviews": {"nodes": list(reviews)}, "comments": {"nodes": list(comments)}}


def xref(node, will_close=False):
    return {"__typename": "CrossReferencedEvent", "willCloseTarget": will_close, "source": node}


def issue(*, timeline=(), closing=(), state="OPEN", reason=None, comments=()):
    return {"url": ISSUE_URL, "title": "Grader bug", "state": state, "stateReason": reason,
            "createdAt": "2026-10-22T10:00:00Z", "author": {"login": "us"},
            "repository": {"nameWithOwner": OWNER}, "comments": {"nodes": list(comments)},
            "closedByPullRequestsReferences": {"nodes": list(closing)},
            "timelineItems": {"nodes": list(timeline)}}


def maintainer(login="maint"):
    return {"authorAssociation": "MEMBER", "author": {"login": login, "__typename": "User"}}


class FixPrDetection(unittest.TestCase):
    def test_fix_wording_counts_and_plain_mention_does_not(self):
        fixing = pr(10, body="Fixes #7")
        mention = pr(11, body="Related to #7")
        prs, _, _ = us.fix_prs(issue(timeline=[xref(fixing), xref(mention)]), {"us"})
        self.assertEqual([p["number"] for p in prs], [10])

    def test_private_repository_pull_request_is_never_recorded(self):
        private = pr(16, repo="acme/private-notes", private=True, merged=True, state="MERGED",
                     body="Fixes https://github.com/acme/env/issues/7", author="us")
        public = pr(12, body="Fixes #7")
        prs, nodes, found = us.fix_prs(issue(timeline=[xref(private, True), xref(public)], closing=[private]),
                                       {"us"})
        self.assertEqual([p["url"] for p in prs], [public["url"]])
        self.assertNotIn(private["url"], found)
        self.assertNotIn(private, nodes)

    def test_private_pull_request_review_does_not_count_as_engagement(self):
        private = pr(16, repo="acme/private-notes", private=True, body="Fixes acme/env#7", reviews=[maintainer()])
        rec = {"url": ISSUE_URL}
        us.refresh(rec, issue(timeline=[xref(private, True)]))
        self.assertFalse(rec["maintainer_engaged"])
        self.assertEqual(rec["fix_prs"], [])
        self.assertEqual(rec["status"], "open")

    def test_pull_request_from_another_of_our_accounts_is_ours(self):
        mine = pr(10, body="Fixes #7", author="mila-holdout")
        other = pr(11, body="Fixes #7", author="someone")
        rec = {"url": ISSUE_URL}
        us.refresh(rec, issue(timeline=[xref(mine), xref(other)]))
        self.assertEqual([(p["number"], p["is_ours"]) for p in rec["fix_prs"]], [(10, True), (11, False)])

    def test_maintainer_written_fix_is_labelled_maintainer_not_community(self):
        by_maintainer = pr(10, body="Fixes #7", association="COLLABORATOR", merged=True, state="MERGED")
        by_outsider = pr(11, body="Fixes #7", association="CONTRIBUTOR")
        by_us = pr(12, body="Fixes #7", author="us", association="MEMBER")
        rec = {"url": ISSUE_URL, "org": "acme", "repo": "env", "number": 7, "environment": "env",
               "finding_folder": None, "pattern_tags": [], "pattern_slugs": [], "severity": "high"}
        us.refresh(rec, issue(timeline=[xref(by_maintainer), xref(by_outsider), xref(by_us)]))
        self.assertEqual([us.author_kind(p) for p in rec["fix_prs"]], ["maintainer", "community", "ours"])
        self.assertIn("(maintainer, merged)", us.table([rec]))
        self.assertIn("fixed by maintainer PR [#10]", us.fixed_list([rec]))

    def test_maintainer_review_of_a_partial_fix_counts_as_engagement(self):
        partial = pr(14, body="Part of #7", author="us", merged=True, state="MERGED", reviews=[maintainer()])
        rec = {"url": ISSUE_URL, "partial_fix_prs": [partial["url"]]}
        us.refresh(rec, issue(timeline=[xref(partial)]))
        self.assertEqual(rec["fix_prs"], [])
        self.assertTrue(rec["maintainer_engaged"])
        self.assertEqual(rec["status"], "acknowledged")

    def test_excluded_and_included(self):
        fixing = pr(10, body="Fixes #7")
        silent = pr(13, merged=True, state="MERGED")
        rec = {"url": ISSUE_URL, "excluded_prs": [10], "included_prs": [silent["url"]]}
        us.refresh(rec, issue(timeline=[xref(fixing), xref(silent)]))
        self.assertEqual([p["number"] for p in rec["fix_prs"]], [13])
        self.assertEqual(rec["status"], "fixed")


class Visibility(unittest.TestCase):
    """repo_is_public must give a definite answer or raise; a transient failure never counts as private."""

    def lookup(self, returncode, stdout=b"", stderr=b""):
        us._PUBLIC.clear()
        self.addCleanup(us._PUBLIC.clear)
        done = mock.Mock(returncode=returncode, stdout=stdout, stderr=stderr)
        with mock.patch.object(us.subprocess, "run", return_value=done):
            return us.repo_is_public("acme", "env")

    def test_public_private_and_not_found(self):
        self.assertTrue(self.lookup(0, b'{"private": false, "visibility": "public"}'))
        self.assertFalse(self.lookup(0, b'{"private": true, "visibility": "private"}'))
        self.assertFalse(self.lookup(1, b'{"message": "Not Found"}', b"gh: Not Found (HTTP 404)"))

    def test_other_failures_raise_without_naming_the_repository(self):
        for stderr in (b"gh: API rate limit exceeded (HTTP 403)", b"error connecting to api.github.com",
                       b"To get started with GitHub CLI, please run:  gh auth login"):
            with self.assertRaises(RuntimeError) as ctx:
                self.lookup(1, b"", stderr)
            self.assertNotIn("acme", str(ctx.exception))


class Status(unittest.TestCase):
    def base(self, **kw):
        rec = {"state": "open", "state_reason": None, "fix_prs": [], "maintainer_engaged": False,
               "closed_without_fix": False}
        rec.update(kw)
        return rec

    def test_statuses(self):
        self.assertEqual(us.status_of(self.base()), "open")
        self.assertEqual(us.status_of(self.base(maintainer_engaged=True)), "acknowledged")
        self.assertEqual(us.status_of(self.base(fix_prs=[{"merged": True}])), "fixed")
        self.assertEqual(us.status_of(self.base(state="closed", state_reason="completed")), "fixed")
        self.assertEqual(us.status_of(self.base(state="closed", state_reason="completed",
                                                closed_without_fix=True)), "closed")
        self.assertEqual(us.status_of(self.base(state="closed", state_reason="not_planned")), "closed")


def unavailable_record(**kw):
    rec = us.stub(ISSUE_URL)
    rec.update({"title": "Grader bug", "environment": "env", "severity": "high", "filed": "2026-10-22",
                "state": "open", "status": "open", "needs_writeup": False,
                "issue_unavailable": "the repository disabled issues; issue state as last read on 2026-11-22"})
    rec.update(kw)
    return rec


class Unavailable(unittest.TestCase):
    def setUp(self):
        patcher = mock.patch.object(us, "repo_is_public", lambda owner, name: (owner, name) == ("acme", "env"))
        patcher.start()
        self.addCleanup(patcher.stop)

    def fake_fetch(self, nodes):
        by_url = {n["url"]: n for n in nodes}
        return lambda url: by_url[url]

    def test_included_merged_pr_makes_it_fixed_and_issue_state_is_kept(self):
        merged = pr(22, merged=True, state="MERGED")
        rec = unavailable_record(included_prs=[merged["url"]])
        us.refresh_unavailable(rec, {"us"}, fetch_pr=self.fake_fetch([merged]))
        self.assertEqual(rec["status"], "fixed")
        self.assertEqual(rec["state"], "open")
        self.assertEqual(rec["fix_prs"], [{"url": merged["url"], "number": 22, "is_ours": False,
                                           "by_maintainer": False, "state": "merged", "merged": True, "draft": False}])

    def test_known_fix_prs_are_reread_and_excluded_and_private_ones_dropped(self):
        old = pr(5, author="us")
        excluded = pr(6)
        private = pr(8, repo="acme/private-notes", private=True)
        rec = unavailable_record(
            fix_prs=[{"url": old["url"], "number": 5, "is_ours": True, "state": "open", "merged": False,
                      "draft": False}],
            excluded_prs=[6], included_prs=[excluded["url"], private["url"]])
        old_now = dict(old, state="CLOSED")
        us.refresh_unavailable(rec, {"us"}, fetch_pr=self.fake_fetch([old_now, excluded, private]))
        self.assertEqual([(p["number"], p["state"], p["is_ours"]) for p in rec["fix_prs"]], [(5, "closed", True)])
        self.assertEqual(rec["status"], "open")

    def test_engagement_is_kept_and_can_come_from_a_fix_pr_review(self):
        reviewed = pr(9, reviews=[maintainer()])
        rec = unavailable_record(included_prs=[reviewed["url"]])
        us.refresh_unavailable(rec, {"us"}, fetch_pr=self.fake_fetch([reviewed]))
        self.assertTrue(rec["maintainer_engaged"])
        self.assertEqual(rec["status"], "acknowledged")
        rec = unavailable_record(maintainer_engaged=True)
        us.refresh_unavailable(rec, {"us"}, fetch_pr=self.fake_fetch([]))
        self.assertTrue(rec["maintainer_engaged"])

    def test_note_is_shown_in_the_fixed_list_and_the_status_line(self):
        rec = unavailable_record(issue_unavailable=None, status="fixed", finding_folder="findings/x/",
                                 note="the fix is opt-in", fix_prs=[
            {"url": "https://github.com/acme/env/pull/3", "number": 3, "is_ours": True, "state": "merged",
             "merged": True, "draft": False}])
        self.assertIn("Note: the fix is opt-in.", us.fixed_list([rec]))
        self.assertIn("; note: the fix is opt-in", us.finding_status(rec, "2026-11-30"))
        rec["note"] = None
        self.assertNotIn("ote:", us.fixed_list([rec]) + us.finding_status(rec, "2026-11-30"))

    def test_rendering_marks_the_issue(self):
        rec = unavailable_record(finding_folder="findings/x/")
        self.assertIn("(no longer public)", us.table([rec]))
        self.assertIn("issue no longer public: the repository disabled issues", us.finding_status(rec, "2026-11-30"))
        rec["issue_unavailable"] = None
        self.assertNotIn("no longer public", us.table([rec]))
        self.assertNotIn("no longer public", us.finding_status(rec, "2026-11-30"))


class FixedList(unittest.TestCase):
    def test_lists_fixed_and_partial_only(self):
        fixed = unavailable_record(status="fixed", issue_unavailable=None, fix_prs=[
            {"url": "https://github.com/acme/env/pull/3", "number": 3, "is_ours": False, "state": "merged",
             "merged": True, "draft": False}])
        partial = unavailable_record(number=8, url="https://github.com/acme/env/issues/8", issue_unavailable=None,
                                     status="acknowledged", partial_fix_prs=[
            {"url": "https://github.com/acme/env/pull/4", "number": 4, "is_ours": True, "state": "merged",
             "merged": True, "draft": False}])
        still_open = unavailable_record(number=9, url="https://github.com/acme/env/issues/9", issue_unavailable=None)
        text = us.fixed_list([fixed, partial, still_open])
        lines = text.splitlines()
        self.assertEqual(len(lines), 2)
        self.assertIn("fixed by community PR [#3](https://github.com/acme/env/pull/3)", lines[0])
        self.assertIn("partly fixed by our PR [#4]", lines[1])
        self.assertIn("still open upstream", lines[1])
        self.assertEqual(us.fixed_list([still_open]), "None yet.")


class ReproSentence(unittest.TestCase):
    def test_counts_folders_with_a_script_and_names_the_others(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        recs = []
        for n, files in ((1, ["README.md", "repro.py", "output.txt"]), (2, ["README.md"]),
                         (3, ["README.md", "repro.sh"])):
            folder = tmp / "findings" / f"f{n}"
            folder.mkdir(parents=True)
            for f in files:
                (folder / f).write_text("x", encoding="utf-8")
            recs.append(unavailable_record(number=n, url=f"https://github.com/acme/env/issues/{n}",
                                           org="acme", repo="env", finding_folder=f"findings/f{n}/"))
        text = us.repro_sentence(recs, tmp)
        self.assertTrue(text.startswith("2 of them include the reproduction script posted in the issue, "
                                        "1 of those with its posted output. The other 1 "), text)
        self.assertIn("([acme/env#2](https://github.com/acme/env/issues/2)) describe", text)
        self.assertNotIn("#1]", text)


class Main(unittest.TestCase):
    """main() against a temporary copy of the data, with GitHub replaced by canned answers."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        readable = unavailable_record(issue_unavailable=None, finding_folder=None)
        gone = unavailable_record(number=8, url="https://github.com/acme/env/issues/8", finding_folder=None)
        self.data = {"generated_at": "2026-11-17T00:00:00Z", "totals": {}, "issues": [readable, gone]}
        (self.tmp / "findings.json").write_text(json.dumps(self.data), encoding="utf-8")
        (self.tmp / "issues.txt").write_text("", encoding="utf-8")
        (self.tmp / "README.md").write_text(
            "".join(f"<!-- {n}:start --><!-- {n}:end -->\n" for n in ("counts", "repros", "status", "fixed", "table",
                                                                       "severity")),
            encoding="utf-8")

    def run_main(self, data):
        (self.tmp / "findings.json").write_text(json.dumps(data), encoding="utf-8")

        def fetch(org, repo, number):
            if number == 7:
                return issue()
            raise RuntimeError("gh: Could not resolve to an Issue with the number of 8.")

        with mock.patch.multiple(us, DATA=self.tmp / "findings.json", README=self.tmp / "README.md",
                                 ISSUES=self.tmp / "issues.txt", ROOT=self.tmp, fetch=fetch,
                                 repo_is_public=lambda owner, name: (owner, name) == ("acme", "env")), \
                redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as err:
            us.main()
        return err.getvalue()

    def test_unreadable_issue_with_note_keeps_its_state(self):
        self.run_main(self.data)
        out = json.loads((self.tmp / "findings.json").read_text(encoding="utf-8"))
        gone = [r for r in out["issues"] if r["number"] == 8][0]
        self.assertEqual(gone["state"], "open")
        self.assertTrue(gone["issue_unavailable"])
        self.assertIn("(no longer public)", (self.tmp / "README.md").read_text(encoding="utf-8"))

    def test_private_urls_in_hand_written_fields_never_reach_the_output(self):
        data = copy.deepcopy(self.data)
        secret = "https://github.com/acme/private-notes/pull/16"
        merged = {"url": secret, "number": 16, "is_ours": True, "state": "merged", "merged": True, "draft": False}
        rec = data["issues"][0]
        rec["included_prs"] = [secret]
        rec["partial_fix_prs"] = [secret, dict(merged)]
        rec["excluded_prs"] = [secret, 3]
        rec["fix_prs"] = [dict(merged)]
        data["issues"][1]["included_prs"] = [secret]
        data["issues"][1]["fix_prs"] = [dict(merged)]
        self.run_main(data)
        text = (self.tmp / "findings.json").read_text(encoding="utf-8")
        self.assertNotIn("private-notes", text)
        self.assertNotIn("private-notes", (self.tmp / "README.md").read_text(encoding="utf-8"))
        out = {r["number"]: r for r in json.loads(text)["issues"]}
        self.assertNotIn("private-notes", json.dumps(out[7]))
        self.assertNotIn("private-notes", json.dumps(out[8]))
        self.assertEqual(out[7]["excluded_prs"], [3])
        self.assertEqual(out[7]["status"], "open")
        self.assertEqual(out[8]["status"], "open")

    def test_refuses_to_write_when_the_issue_repository_is_not_public(self):
        data = copy.deepcopy(self.data)
        data["issues"][1].update({"repo": "private-notes", "url": "https://github.com/acme/private-notes/issues/8"})
        before = json.dumps(data)
        with self.assertRaises(SystemExit) as ctx:
            self.run_main(data)
        self.assertIn("refusing to write findings.json", str(ctx.exception.code))
        self.assertNotIn("private-notes", str(ctx.exception.code))
        self.assertEqual((self.tmp / "findings.json").read_text(encoding="utf-8"), before)

    def test_a_failed_visibility_lookup_changes_nothing(self):
        data = copy.deepcopy(self.data)
        data["issues"][0]["excluded_prs"] = ["https://github.com/other/repo/pull/36"]
        before = json.dumps(data)

        def flaky(owner, name):
            if owner == "other":
                raise RuntimeError("could not confirm a repository's visibility (gh failed); nothing was changed")
            return True

        (self.tmp / "findings.json").write_text(before, encoding="utf-8")
        with mock.patch.object(us, "repo_is_public", flaky), self.assertRaises(SystemExit) as ctx:
            with mock.patch.multiple(us, DATA=self.tmp / "findings.json", README=self.tmp / "README.md",
                                     ISSUES=self.tmp / "issues.txt", ROOT=self.tmp,
                                     fetch=lambda o, r, n: issue() if n == 7 else (_ for _ in ()).throw(
                                         RuntimeError("gone"))), \
                    redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                us.main()
        self.assertIn("could not confirm", str(ctx.exception.code))
        self.assertEqual((self.tmp / "findings.json").read_text(encoding="utf-8"), before)

    def test_unreadable_issue_without_note_fails_and_writes_nothing(self):
        data = copy.deepcopy(self.data)
        data["issues"][1]["issue_unavailable"] = None
        before = json.dumps(data)
        with self.assertRaises(SystemExit) as ctx:
            self.run_main(data)
        self.assertEqual(ctx.exception.code, 1)
        self.assertEqual((self.tmp / "findings.json").read_text(encoding="utf-8"), before)


def PUBLIC(owner, name):
    """Stand-in for GitHub's answer in the check tests: only the owner acme-private is non-public."""
    return owner.lower() != "acme-private"


class Check(unittest.TestCase):
    """scripts/check.py passes on this repository and fails on a tampered copy."""

    def copy_repo(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        for name in ("findings.json", "issues.txt", "README.md"):
            shutil.copy(ROOT / name, tmp / name)
        shutil.copytree(ROOT / "findings", tmp / "findings")
        return tmp

    def test_repository_is_consistent(self):
        self.assertEqual(check.problems(ROOT, PUBLIC), [])

    def test_detects_a_changed_severity(self):
        tmp = self.copy_repo()
        data = json.loads((tmp / "findings.json").read_text(encoding="utf-8"))
        rec = next(r for r in data["issues"] if r["severity"] == "high")
        rec["severity"] = "low"
        (tmp / "findings.json").write_text(json.dumps(data), encoding="utf-8")
        found = check.problems(tmp, PUBLIC)
        self.assertTrue(any("Severity line" in p for p in found), found)
        self.assertTrue(any("totals" in p for p in found), found)

    def test_detects_a_stale_status_and_a_missing_file(self):
        tmp = self.copy_repo()
        data = json.loads((tmp / "findings.json").read_text(encoding="utf-8"))
        rec = next(r for r in data["issues"] if r["status"] == "fixed")
        rec["status"] = "open"
        (tmp / "findings.json").write_text(json.dumps(data), encoding="utf-8")
        folder = tmp / next(r for r in data["issues"]
                             if r["finding_folder"] and (ROOT / r["finding_folder"] / "output.txt").exists())["finding_folder"]
        (folder / "output.txt").unlink()
        found = check.problems(tmp, PUBLIC)
        self.assertTrue(any("but the record gives 'fixed'" in p for p in found), found)
        self.assertTrue(any("Files section lists" in p for p in found), found)

    def test_detects_a_private_repository_url_anywhere(self):
        tmp = self.copy_repo()
        data = json.loads((tmp / "findings.json").read_text(encoding="utf-8"))
        data["issues"][0]["excluded_prs"].append("https://github.com/acme-private/notes/pull/1")
        (tmp / "findings.json").write_text(json.dumps(data), encoding="utf-8")
        found = check.problems(tmp, PUBLIC)
        self.assertTrue(any(p.startswith("findings.json: names a repository") for p in found), found)

    def test_detects_an_issue_missing_from_issues_txt(self):
        tmp = self.copy_repo()
        lines = (tmp / "issues.txt").read_text(encoding="utf-8").splitlines()
        (tmp / "issues.txt").write_text("\n".join(lines[:-1]) + "\n", encoding="utf-8")
        self.assertTrue(any("issues.txt and findings.json differ" in p for p in check.problems(tmp, PUBLIC)))


if __name__ == "__main__":
    unittest.main()
