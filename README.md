# SWoC issue triage

Find open issues in a public GitHub repository using Python 3.9+ and its standard library. No installation, account, or token is needed. The script makes an anonymous HTTPS GET request and prints results locally. It never posts comments, requests assignments, or modifies GitHub.

**Unassigned does not mean unclaimed.** Open the issue and inspect the comments for earlier requests, check linked pull requests for ongoing work, and read the project's contribution and assignment rules yourself.

## Usage

Run from this folder. Replace `python/cpython` with a public `owner/repo`.

```sh
python3 triage.py python/cpython
python3 triage.py python/cpython --unassigned
python3 triage.py python/cpython --label "good first issue" --unassigned
python3 triage.py python/cpython --help
```

By default, results include assigned and unassigned open issues. Both options work independently. Quote labels containing spaces. GitHub treats commas as label separators, so this version rejects commas.

Each entry shows the issue number, title, labels, assignees and comment count. Follow **Issue discussion on GitHub** to open the issue and read its comments in your browser. The repository's /contribute page is a starting point for guidance. If it lacks instructions, check the README, CONTRIBUTING file and program rules.

## Limits and troubleshooting

- Only the newest page is fetched, up to 100 API entries after GitHub applies the filters. Pull requests occupy slots and are removed locally. Even an empty page can have older matches. A notice appears when GitHub links to another page.
- The tool does not fetch discussions, inspect linked PRs, verify guidance links or determine availability.
- Anonymous requests are rate limited. Check the repository name and public visibility for a 404. For a rate limit error, wait before retrying.
- If Python cannot verify GitHub's certificate on macOS and the system CA bundle exists at the path below, use it for this command. Keep TLS verification enabled.

```sh
SSL_CERT_FILE=/etc/ssl/cert.pem python3 triage.py python/cpython --unassigned
```

## Offline tests

```sh
python3 -B -m unittest -v
```

The tests mock GitHub with sample JSON for open and closed issues, multiple assignees, labels and a pull request. They also check request parameters, output links, pagination warnings, invalid arguments and HTTP error handling.
