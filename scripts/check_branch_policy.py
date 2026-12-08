#!/usr/bin/env python3
"""Check linear develop history and release-only master merges."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def is_ancestor(before, after):
    return subprocess.run(
        ["git", "merge-base", "--is-ancestor", before, after],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    ).returncode == 0


def check_history(branch, before, after, develop_ref="origin/develop"):
    errors = []
    initial_push = bool(before) and set(before) == {"0"}
    if not initial_push and not is_ancestor(before, after):
        return [f"{branch}: shared history must not be rewritten"]
    revision = after if initial_push else f"{before}..{after}"
    args = ["rev-list"]
    if branch == "master":
        args.append("--first-parent")
    commits = git(*args, revision).splitlines()
    for commit in commits:
        parents = git("show", "-s", "--format=%P", commit).split()
        if branch == "develop" and len(parents) > 1:
            errors.append(f"develop: merge commit {commit}; use Rebase and merge")
        elif branch == "master":
            if initial_push and not parents:
                continue  # The root commit needed to initialize an empty repository.
            if len(parents) != 2:
                errors.append(f"master: {commit} must be a two-parent release merge")
            elif not is_ancestor(parents[1], develop_ref):
                errors.append(f"master: {commit} must merge a revision from {develop_ref}")
    return errors


def check_event(event, event_name, repository, branch):
    if event_name == "pull_request":
        pr = event["pull_request"]
        base, head = pr["base"], pr["head"]
        if base["ref"] == "master":
            if head["ref"] != "develop" or head["repo"]["full_name"] != repository:
                return ["master accepts release PRs only from this repository's develop branch"]
        # A previous release merge exists only on master; feature PRs may also
        # branch before the latest develop tip. Inspect their incoming history.
        common = git("merge-base", base["sha"], head["sha"])
        return check_history("develop", common, head["sha"])
    if event_name == "push":
        if event.get("forced") or event.get("deleted"):
            return [f"{branch}: force pushes and deletion are forbidden"]
        return check_history(branch, event["before"], event["after"])
    return [f"Unsupported policy event: {event_name}"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--branch", choices=("master", "develop"))
    parser.add_argument("--before")
    parser.add_argument("--after")
    parser.add_argument("--develop-ref", default="origin/develop")
    args = parser.parse_args()
    if any((args.branch, args.before, args.after)):
        if not all((args.branch, args.before, args.after)):
            parser.error("--branch, --before, and --after must be supplied together")
        errors = check_history(args.branch, args.before, args.after, args.develop_ref)
    else:
        event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
        errors = check_event(event, os.environ["GITHUB_EVENT_NAME"], os.environ["GITHUB_REPOSITORY"], os.environ.get("GITHUB_REF_NAME", ""))
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print("Branch policy passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
