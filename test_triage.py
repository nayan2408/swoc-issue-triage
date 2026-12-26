import io
import json
import unittest
from contextlib import redirect_stdout, redirect_stderr
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit

import triage

REPO = "octocat/Hello-World"
WEB = "https://github.com/" + REPO
API = "https://api.github.com/repos/" + REPO


def issue(number, **changes):
    return dict({
        "number": number, "title": "Fix résumé rendering", "state": "open",
        "html_url": f"{WEB}/issues/{number}",
        "comments_url": f"{API}/issues/{number}/comments", "comments": 3,
        "labels": [{"id": 123, "name": "help wanted", "color": "008672"},
                   {"id": 456, "name": "C++ & docs", "color": "ffffff"}],
        "assignees": [], "assignee": None,
    }, **changes)


USER = {"login": "octocat", "id": 1}
ROWS = [issue(42), issue(43, assignee=USER, assignees=[USER, {"login": "hubot"}],
                         labels=[]),
        issue(44, pull_request={"url": API + "/pulls/44"}, html_url=WEB + "/pull/44"),
        issue(45, state="closed")]


class TriageTests(unittest.TestCase):
    def run_cli(self, *args, rows=ROWS, link=""):
        response = io.BytesIO(json.dumps(rows).encode())
        response.headers = {"Link": link}
        output = io.StringIO()
        with patch("triage.urlopen", return_value=response) as fetch, redirect_stdout(output), \
                patch("sys.argv", ["triage.py", REPO, *args]):
            self.assertEqual(triage.main(), 0)
        fetch.assert_called_once()
        request = fetch.call_args.args[0]
        self.assertEqual(request.get_method(), "GET")
        self.assertFalse(request.has_header("Authorization"))
        self.assertEqual(request.full_url.split("?")[0], API + "/issues")
        return output.getvalue(), parse_qs(urlsplit(request.full_url).query)

    def test_default(self):
        out, params = self.run_cli()
        self.assertEqual(params["state"], ["open"])
        self.assertNotIn("assignee", params)
        self.assertNotIn("labels", params)
        for item in ("#42  Fix résumé rendering", "#43", "help wanted, C++ & docs",
                     "Labels: none", "@octocat, @hubot", "Assignees: none",
                     f"Issue discussion on GitHub (comments: 3): {WEB}/issues/42",
                     WEB + "/contribute", "Unassigned does not mean unclaimed",
                     "comments, linked PRs", "project's rules"):
            self.assertIn(item, out)
        self.assertNotIn("api.github.com", out)
        self.assertNotIn("#44", out)
        self.assertNotIn("#45", out)

    def test_discussion_without_comments(self):
        out, _ = self.run_cli(rows=[issue(47, comments=0)])
        self.assertIn(f"Issue discussion on GitHub (comments: 0): {WEB}/issues/47", out)
        self.assertNotIn("api.github.com", out)
        self.assertNotIn("JSON", out)

    def test_filters(self):
        out, params = self.run_cli("--label", "C++ & docs", "--unassigned")
        self.assertEqual(params["labels"], ["C++ & docs"])
        self.assertEqual(params["assignee"], ["none"])
        self.assertIn("#42", out)
        self.assertNotIn("#43", out)

    def test_pr_only_page(self):
        out, _ = self.run_cli(rows=[ROWS[2]], link=f'<{API}/issues?page=2>; rel="next"')
        self.assertIn("page: 0", out)
        self.assertIn("Additional API pages", out)

    def test_invalid_input(self):
        for args in [["../bad"], [REPO, "--label", "one,two"]]:
            with patch("sys.argv", ["triage.py", *args]), patch("triage.urlopen") as fetch, \
                    redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                triage.main()
            fetch.assert_not_called()

    def test_http_error(self):
        err = io.StringIO()
        with patch("sys.argv", ["triage.py", REPO]), redirect_stderr(err), \
                patch("triage.urlopen", side_effect=HTTPError(API, 403, "Forbidden", {}, None)):
            self.assertEqual(triage.main(), 1)
        self.assertIn("403", err.getvalue())


if __name__ == "__main__":
    unittest.main()
