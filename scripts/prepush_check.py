# checklist to run before every push. read-only: it only looks at git, never changes anything.
#   1. nothing under data/ is tracked, and no .env
#   2. the 20 largest tracked files (anything over 20 MB fails)
#   3. secrets in the tracked files and in every commit of the history
#   4. every commit is by one author and has no co-author lines
# exits 1 if any check fails.
#
# usage: python scripts/prepush_check.py

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
MAX_MB = 20
SECRETS = {
    "google api key": r"AIza[0-9A-Za-z_\-]{35}",
    "google oauth token": r"ya29\.[0-9A-Za-z_\-]+",
    "github token": r"gh[pousr]_[0-9A-Za-z]{30,}|github_pat_[0-9A-Za-z_]{30,}",
    "slack token": r"xox[abpr]-[0-9A-Za-z\-]{10,}",
    "aws key": r"AKIA[0-9A-Z]{16}",
    "private key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "service account": r"\"type\":\s*\"service_account\"",
    "client secret": r"client_secret\"?\s*[:=]",
    "password or token assigned": r"(?i)\b(password|passwd|secret|api_key|apikey|token)\s*=\s*[\"'][^\"']{6,}",
    "earth engine project in code": r"GEE_PROJECT\s*=\s*[\"'][a-z][a-z0-9\-]{4,}",
}
# hits already looked at: (where it starts with, text it contains) -> why it's fine
KNOWN = {
    ("tree tests/test_config.py", "my-project"): "made-up value in a test",
    ("commit 69e8ed7", "my-project"): "made-up value in a test",
    ("commit 08ca190", "GEE_PROJECT"): "old earth engine project id, moved to .env in 69e8ed7, "
                                       "stays in history (not rewritten on purpose)",
}
SKIP = re.compile(r"\.(png|jpg|jpeg|gif|tif|tiff|pth|pt|npz)$", re.I)


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", check=True).stdout


def check_untracked_data() -> bool:
    tracked = [f for f in git("ls-files").splitlines()
               if f.startswith("data/") or Path(f).name == ".env"]
    print(f"1. data/ and .env tracked: {len(tracked)}")
    for f in tracked[:20]:
        print(f"   ! {f}")
    return not tracked


def check_sizes() -> bool:
    rows = []
    for line in git("ls-files", "-s").splitlines():
        meta, path = line.split("\t", 1)
        size = int(git("cat-file", "-s", meta.split()[1]).strip())
        rows.append((size, path))
    rows.sort(reverse=True)
    total = sum(s for s, _ in rows)
    print(f"2. {len(rows)} tracked files, {total / 1e6:.1f} MB. 20 largest:")
    for size, path in rows[:20]:
        print(f"   {size / 1e6:6.2f} MB  {path}")
    big = [p for s, p in rows if s > MAX_MB * 1e6]
    for p in big:
        print(f"   ! over {MAX_MB} MB: {p}")
    return not big


def scan(text: str, where: str, hits: list):
    for name, pattern in SECRETS.items():
        for m in re.finditer(pattern, text):
            why = next((v for (w, t), v in KNOWN.items()
                        if where.startswith(w) and t in m.group(0)), None)
            hits.append((f"{where}: {name}: {m.group(0)[:40]}", why))


def check_secrets() -> bool:
    hits: list[tuple[str, str | None]] = []
    for f in git("ls-files").splitlines():
        if SKIP.search(f) or f.endswith("prepush_check.py"):
            continue
        p = ROOT / f
        if p.is_file():
            scan(p.read_text(encoding="utf-8", errors="ignore"), f"tree {f}", hits)
    commits = git("rev-list", "--all").split()
    for c in commits:
        # only lines a commit added, so each secret shows up once, where it came in
        diff = git("show", "--format=", "--unified=0", "--no-color", c)
        added = "\n".join(l for l in diff.splitlines() if l.startswith("+")
                          and not l.startswith("+++"))
        scan(added, f"commit {c[:7]}", hits)
    new = [h for h, why in hits if why is None]
    print(f"3. secrets: {len(new)} new hits, {len(hits) - len(new)} known "
          f"(tracked files + {len(commits)} commits)")
    for h, why in hits:
        print(f"   {'~ known' if why else '!'} {h}{f'  ({why})' if why else ''}")
    return not new


def check_authors() -> bool:
    authors = set(git("log", "--all", "--format=%an <%ae>").splitlines())
    coauth = [l for l in git("log", "--all", "--format=%h %B").splitlines()
              if "co-authored-by" in l.lower()]
    print(f"4. authors: {', '.join(sorted(authors))}. co-author lines: {len(coauth)}")
    for l in coauth:
        print(f"   ! {l}")
    return len(authors) == 1 and not coauth


def main():
    print(f"branch: {git('branch', '--show-current').strip()}")
    ok = [check_untracked_data(), check_sizes(), check_secrets(), check_authors()]
    print("all checks passed" if all(ok) else "SOME CHECKS FAILED")
    sys.exit(0 if all(ok) else 1)


if __name__ == "__main__":
    main()
