#!/usr/bin/env python3
"""Share Codex instructions, skills, and command permissions with Claude Code"""

import argparse
import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

# The corresponding permission lists in Claude's settings
CODEX_TO_CLAUDE_DECISIONS = {"allow": "allow", "prompt": "ask", "forbidden": "deny"}
# Copy only tokens that won't introduce shell quoting or Claude wildcards
SIMPLE_TOKEN = re.compile(r"[A-Za-z0-9_./@=:+,-]+")


# Read literal prefix_rule calls without executing the Starlark source
def convert_rules(paths):
    permissions = {bucket: [] for bucket in CODEX_TO_CLAUDE_DECISIONS.values()}

    for path in paths:
        # Our literal Starlark calls also parse as Python; this doesn't execute
        # them or attempt to support arbitrary Starlark programs
        tree = ast.parse(path.read_text(), filename=str(path))
        for statement in tree.body:
            location = f"{path}:{statement.lineno}"
            call = statement.value if isinstance(statement, ast.Expr) else None
            if not (
                isinstance(call, ast.Call)
                and isinstance(call.func, ast.Name)
                and call.func.id == "prefix_rule"
                and not call.args
            ):
                raise ValueError(f"{location}: expected a literal prefix_rule call")

            # Reject expanded or duplicate keywords instead of guessing which
            # value Codex would use; literal_eval also rejects computed values
            values = {}
            for keyword in call.keywords:
                if keyword.arg is None or keyword.arg in values:
                    raise ValueError(f"{location}: unsupported rule arguments")
                try:
                    values[keyword.arg] = ast.literal_eval(keyword.value)
                except (ValueError, TypeError) as error:
                    raise ValueError(f"{location}: expected literal values") from error

            # Stop on unfamiliar fields so new Codex syntax can't silently lose
            # meaning during conversion
            if set(values) != {"pattern", "decision"}:
                raise ValueError(f"{location}: expected pattern and decision only")

            # Claude matches command text rather than argument arrays; spaces,
            # quoting, and glob characters need a deliberate translation before
            # we can support them without broadening an approval
            pattern = values["pattern"]
            if (
                not isinstance(pattern, list)
                or not pattern
                or any(
                    not isinstance(token, str) or not SIMPLE_TOKEN.fullmatch(token)
                    for token in pattern
                )
            ):
                raise ValueError(f"{location}: unsupported command prefix")

            decision = values["decision"]
            if not isinstance(decision, str) or decision not in CODEX_TO_CLAUDE_DECISIONS:
                raise ValueError(f"{location}: unsupported decision {decision!r}")

            # Claude's trailing space and wildcard also match the bare command,
            # while keeping the last prefix token separate from later arguments
            permission = f"Bash({' '.join(pattern)} *)"
            entries = permissions[CODEX_TO_CLAUDE_DECISIONS[decision]]
            # Keep source order and collapse duplicate rules across source files
            if permission not in entries:
                entries.append(permission)

    return permissions


# Read an existing JSON object; don't replace malformed settings with defaults
def read_json(path):
    if not path.exists():
        return {}
    value = json.loads(path.read_text())
    if not isinstance(value, dict):
        raise TypeError(f"{path}: expected a JSON object")
    return value


# Check the lists we modify so unrelated settings survive the merge
def check_permissions(permissions, path):
    if not isinstance(permissions, dict):
        raise TypeError(f"{path}: expected a permissions object")
    for bucket in CODEX_TO_CLAUDE_DECISIONS.values():
        entries = permissions.get(bucket, [])
        if not isinstance(entries, list) or any(
            not isinstance(entry, str) for entry in entries
        ):
            raise TypeError(f"{path}: expected a list of strings for {bucket}")


# Replace our previous entries while preserving independently added permissions
def merge_permissions(settings, previous_owned, generated):
    permissions = settings.setdefault("permissions", {})
    next_owned = {}
    for bucket, entries in generated.items():
        previous = set(previous_owned.get(bucket, []))
        # Remove only entries introduced by an earlier setup run; this lets
        # deleted Codex rules disappear without dropping independent approvals
        independent = [
            entry for entry in permissions.get(bucket, []) if entry not in previous
        ]
        permissions[bucket] = list(dict.fromkeys(independent + entries))
        # Don't claim an identical entry that already existed independently.
        # Once we own an entry, a later identical manual addition is
        # indistinguishable from ours; edit its Codex source to change it
        next_owned[bucket] = [entry for entry in entries if entry not in independent]
    return next_owned


# Back up changed files and replace them atomically using a sibling temp file
def write_json(path, value):
    content = json.dumps(value, indent=2) + "\n"
    # Leave unchanged files and their previous backups alone on repeated runs
    if path.exists() and path.read_text() == content:
        return
    if path.exists():
        shutil.copy2(path, path.with_name(path.name + ".bak"))

    temporary = None
    try:
        # A sibling file keeps the rename on the same filesystem; readers see
        # either the complete old JSON or the complete new JSON
        with tempfile.NamedTemporaryFile(
            mode="w", dir=path.parent, prefix=f".{path.name}.", delete=False
        ) as output:
            temporary = Path(output.name)
            output.write(content)
        os.replace(temporary, path)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()


# Link repository skills alongside independently installed Claude skills
def link_skills(source, destination, dry_run):
    if not dry_run:
        destination.mkdir(parents=True, exist_ok=True)
    for skill in sorted(source.iterdir()):
        if not skill.is_dir():
            continue
        # The destination for this skill; preserve anything already using it
        link = destination / skill.name
        if link.resolve() == skill.resolve():
            continue
        if link.exists() or link.is_symlink():
            print(f"Skip skill {skill.name}: {link} already exists")
            continue
        print(f"Link {link} -> {skill}")
        if not dry_run:
            link.symlink_to(skill, target_is_directory=True)


# Keep generated settings and ownership records outside the dotfiles repository
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="Show changes only")
    arguments = parser.parse_args()

    # Locate sources relative to the script so setup works from any directory.
    # Codex already links its live rules directory to these repository files
    repo_dir = Path(__file__).resolve().parent.parent
    claude_dir = Path.home() / ".claude"
    instructions = repo_dir / "codex" / "AGENTS.md"
    # Share the same skill sources that the Codex setup script uses
    skills_dir = repo_dir / "codex" / "skills"
    paths = sorted((repo_dir / "codex" / "rules").glob("*.rules"))
    if not instructions.is_file() or not paths:
        raise ValueError("Codex instructions and rule files must exist")
    if not skills_dir.is_dir():
        raise ValueError("The Codex skills directory must exist")

    # Parse and validate everything before creating links or writing settings
    generated = convert_rules(paths)
    settings_path = claude_dir / "settings.json"
    ownership_path = claude_dir / "codex-permissions.json"
    settings = read_json(settings_path)
    previous_owned = read_json(ownership_path)
    check_permissions(settings.get("permissions", {}), settings_path)
    check_permissions(previous_owned, ownership_path)
    before = json.loads(json.dumps(settings.get("permissions", {})))
    # Sync the three permission lists without changing unrelated settings or
    # opening project-local settings
    next_owned = merge_permissions(settings, previous_owned, generated)
    # Start in Manual mode unless the user has already chosen a starting mode
    settings["permissions"].setdefault("defaultMode", "manual")

    print("Configuring Claude Code...")
    print(f"Link {claude_dir / 'CLAUDE.md'} -> {instructions}")
    print(f"Starting mode: {settings['permissions']['defaultMode']}")
    for bucket, entries in settings["permissions"].items():
        if bucket not in generated:
            continue
        for entry in before.get(bucket, []):
            if entry not in entries:
                print(f"  Remove {bucket}: {entry}")
        for entry in entries:
            if entry not in before.get(bucket, []):
                print(f"  Add {bucket}: {entry}")

    link_skills(skills_dir, claude_dir / "skills", arguments.dry_run)

    if arguments.dry_run:
        return

    claude_dir.mkdir(parents=True, exist_ok=True)
    # Match the existing setup scripts: replace stale links on repeated runs.
    # The -n flag avoids following a destination symlink to a directory
    subprocess.run(
        ["ln", "-sfn", str(instructions), str(claude_dir / "CLAUDE.md")],
        check=True,
    )
    # Run setup while Claude is idle; these two files aren't one transaction
    write_json(settings_path, settings)
    write_json(ownership_path, next_owned)
    print(f"Synced {sum(map(len, generated.values()))} Codex permissions")


if __name__ == "__main__":
    try:
        main()
    except (
        OSError,
        TypeError,
        ValueError,
        SyntaxError,
        subprocess.CalledProcessError,
    ) as error:
        print(f"Claude setup failed: {error}", file=sys.stderr)
        sys.exit(1)
