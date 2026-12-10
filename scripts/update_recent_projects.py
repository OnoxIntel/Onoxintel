#!/usr/bin/env python3
"""
Update the "Recent projects" section in README.md from the user's latest
public GitHub repositories.

Replaces content between <!-- RECENT_PROJECTS:START --> and
<!-- RECENT_PROJECTS:END --> markers. Designed to run daily in GitHub Actions.
"""
import json
import os
import re
import sys

import requests

USERNAME = os.environ.get("GH_PROFILE_USER", "OnoxIntel")
README_PATH = os.path.join(os.path.dirname(__file__), "..", "README.md")
MAX_PROJECTS = int(os.environ.get("MAX_RECENT_PROJECTS", "6"))
# Orden curado: "a,b,c". Los primeros de esta lista se muestran primero
# (en ese orden) y el resto se rellena con los repos mas recientes.
FEATURED = [r.strip() for r in os.environ.get("FEATURED_REPOS", "").split(",") if r.strip()]
START = "<!-- RECENT_PROJECTS:START -->"
END = "<!-- RECENT_PROJECTS:END -->"


def fetch_repos():
    headers = {
        "User-Agent": "profile-readme-bot/1.0",
        "Accept": "application/vnd.github+json",
    }
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    url = f"https://api.github.com/users/{USERNAME}/repos"
    params = {"sort": "pushed", "per_page": 30, "type": "owner"}
    resp = requests.get(url, headers=headers, params=params, timeout=30)
    resp.raise_for_status()
    return resp.json()


def pick_repos(repos):
    by_name = {}
    for repo in repos:
        if repo.get("private") or repo.get("fork") or repo.get("archived"):
            continue
        name = (repo.get("name") or "").strip()
        if not name:
            continue
        # Skip the profile README repo itself
        if name.lower() == USERNAME.lower():
            continue
        by_name[name] = repo

    selected = []
    for name in FEATURED:
        repo = by_name.pop(name, None)
        if repo is not None:
            selected.append(repo)
        if len(selected) >= MAX_PROJECTS:
            return selected

    for repo in repos:  # relleno: mas recientemente empujados
        name = (repo.get("name") or "").strip()
        if name not in by_name:
            continue
        if not (repo.get("description") or "").strip():
            continue  # sin descripcion no aporta nada a la tabla
        selected.append(repo)
        if len(selected) >= MAX_PROJECTS:
            break
    return selected


def clean(text, limit=140):
    text = " ".join((text or "").replace("\n", " ").split())
    if len(text) > limit:
        text = text[: limit - 1].rstrip() + "…"
    return text or "—"


def build_table(repos):
    lines = [
        "| Project | Description | Stack |",
        "|---|---|---|",
    ]
    for repo in repos:
        name = repo["name"]
        url = repo["html_url"]
        desc = clean(repo.get("description"))
        # Escape pipes to keep the markdown table intact
        desc = desc.replace("|", "\\|")
        lang = (repo.get("language") or "—").replace("|", "\\|")
        lines.append(f"| [{name}]({url}) | {desc} | {lang} |")
    return "\n".join(lines)


def update_readme(table):
    readme = open(README_PATH, encoding="utf-8").read()
    pattern = re.compile(
        re.escape(START) + r".*?" + re.escape(END),
        re.DOTALL,
    )
    replacement = f"{START}\n{table}\n{END}"
    if not pattern.search(readme):
        print("ERROR: RECENT_PROJECTS markers not found in README.md", file=sys.stderr)
        sys.exit(1)
    updated = pattern.sub(replacement, readme)
    if updated != readme:
        open(README_PATH, "w", encoding="utf-8", newline="\n").write(updated)
        return True
    return False


if __name__ == "__main__":
    repos = fetch_repos()
    selected = pick_repos(repos)
    if not selected:
        print("No repositories found; README not updated.", file=sys.stderr)
        sys.exit(1)
    table = build_table(selected)
    changed = update_readme(table)
    names = ", ".join(r["name"] for r in selected)
    print(f"{'Updated' if changed else 'No changes to'} README recent projects: {names}")
