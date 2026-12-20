#!/usr/bin/env python3
"""Scan tracked files for emails, phone numbers and absolute home paths.

Extra terms come from the PRIVACY_DENYLIST environment variable (one regex per
line, matched case-insensitively). Hits print only file:line, never the text.

On GitHub Actions, pushes and same-repo pull requests fail when no denylist
terms load. Fork pull requests skip the denylist with a warning, because
GitHub does not pass repository secrets to those jobs.
"""
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
ALLOWED_EMAIL_DOMAINS = re.compile(r'@([a-z0-9-]+\.)*(example\.(com|org|net|invalid)|invalid|users\.noreply\.github\.com)$', re.I)
EMAIL = re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')
BUILTIN = {
    'phone': re.compile(r'(\+\d{2,3}[ .-]?)?\b[29]\d{2}[ .-]?\d{3}[ .-]?\d{3}\b'),
    'home path': re.compile(r'(/(home|Users)/[A-Za-z0-9_.-]+|[A-Za-z]:\\Users\\)'),
}
SKIP_SUFFIXES = {'.pdf', '.png', '.jpg', '.jpeg', '.gif', '.zip', '.sqlite'}


def tracked():
    out = subprocess.run(['git', 'ls-files', '-z'], cwd=ROOT, capture_output=True, check=True).stdout
    return [p for p in out.decode().split('\0') if p]


def denylist():
    raw = os.environ.get('PRIVACY_DENYLIST', '')
    return [re.compile(line.strip(), re.I) for line in raw.splitlines() if line.strip()]


def fork_pull_request():
    if os.environ.get('GITHUB_EVENT_NAME') != 'pull_request':
        return False
    path = os.environ.get('GITHUB_EVENT_PATH', '')
    if not path:
        return False
    try:
        event = json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return False
    head_repo = ((event.get('pull_request') or {}).get('head') or {}).get('repo') or {}
    if head_repo.get('fork') is True:
        return True
    head_name = head_repo.get('full_name')
    base_name = (event.get('repository') or {}).get('full_name') or os.environ.get('GITHUB_REPOSITORY')
    return bool(head_name and base_name and head_name != base_name)


def denylist_required():
    return os.environ.get('GITHUB_ACTIONS') == 'true' and not fork_pull_request()


def main():
    extra = denylist()
    if not extra and os.environ.get('GITHUB_ACTIONS') == 'true' and fork_pull_request():
        print('::warning::Fork pull request: no denylist terms loaded; skipping denylist checks')
        print('warning: fork pull request: no denylist terms loaded; skipping denylist checks')
    hits = []
    for rel in tracked():
        path = ROOT / rel
        if path.suffix.lower() in SKIP_SUFFIXES or not path.is_file():
            continue
        if extra and any(p.search(rel) for p in extra):
            hits.append((rel, 0, 'denylist'))
        for number, line in enumerate(path.read_text(encoding='utf-8', errors='replace').splitlines(), 1):
            for email in EMAIL.findall(line):
                if not ALLOWED_EMAIL_DOMAINS.search(email):
                    hits.append((rel, number, 'email'))
            for label, pattern in BUILTIN.items():
                if pattern.search(line):
                    hits.append((rel, number, label))
            if any(p.search(line) for p in extra):
                hits.append((rel, number, 'denylist'))
    for rel, number, label in hits:
        print(f'{rel}:{number}: {label}')
    print(f'{len(hits)} hit(s); denylist terms loaded: {len(extra)}')
    if not extra and denylist_required():
        print('no denylist terms loaded; required on pushes and same-repo pull requests', file=sys.stderr)
        return 1
    return 1 if hits else 0


if __name__ == '__main__':
    sys.exit(main())
