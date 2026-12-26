"""Read-only triage of public GitHub issues."""
import argparse
import json
import re
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def repository(value):
    if (not re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+", value)
            or value.split("/")[1] in (".", "..")):
        raise argparse.ArgumentTypeError("expected owner/repo")
    return value


def issues(repo, label=None, unassigned=False):
    params = {"state": "open", "per_page": 100, "sort": "created", "direction": "desc"}
    if label:
        params["labels"] = label
    if unassigned:
        params["assignee"] = "none"
    url = f"https://api.github.com/repos/{repo}/issues?{urlencode(params)}"
    request = Request(url, headers={"Accept": "application/vnd.github+json",
                                    "User-Agent": "swoc-issue-triage"})
    with urlopen(request, timeout=15) as response:
        rows = json.load(response)
        more = 'rel="next"' in response.headers.get("Link", "")
    return [row for row in rows if "pull_request" not in row
            and row["state"] == "open" and not (unassigned and row["assignees"])], more


def report(repo, rows, more):
    print("Unassigned does not mean unclaimed. Inspect comments, linked PRs, "
          "and the project's rules yourself.")
    print(f"Contribution guidance: https://github.com/{repo}/contribute")
    print(f"Open issues on the first API page: {len(rows)}")
    for row in rows:
        labels = ", ".join(item["name"] for item in row["labels"])
        people = ", ".join("@" + user["login"] for user in row["assignees"])
        url = row["html_url"]
        print(f"\n#{row['number']}  {row['title']}")
        print(f"  Labels: {labels or 'none'} | Assignees: {people or 'none'}")
        print(f"  Issue discussion on GitHub (comments: {row['comments']}): {url}")
    if more:
        print("\nAdditional API pages exist and were not searched.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=repository, help="public owner/repo")
    parser.add_argument("--label", help="one label, e.g. 'good first issue'")
    parser.add_argument("--unassigned", action="store_true", help="only issues without assignees")
    args = parser.parse_args()
    if args.label is not None and (not args.label.strip() or "," in args.label):
        parser.error("provide one nonempty label without commas")
    try:
        report(args.repo, *issues(args.repo, args.label, args.unassigned))
    except HTTPError as error:
        print(f"GitHub HTTP {error.code}: {error.reason}. Check repository visibility "
              "and anonymous request limits.", file=sys.stderr)
        return 1
    except (URLError, OSError, ValueError, KeyError, TypeError) as error:
        print(f"Could not read GitHub issues: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
