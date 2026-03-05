#!/usr/bin/env python3
"""
Bump version in src/version.py and pyproject.toml, then commit + tag.

Usage:
    python bump_version.py          # bump patch (1.0.0 -> 1.0.1)
    python bump_version.py minor    # bump minor (1.0.0 -> 1.1.0)
    python bump_version.py major    # bump major (1.0.0 -> 2.0.0)
"""
import re
import sys
import subprocess

VERSION_FILE = "src/version.py"
PYPROJECT_FILE = "pyproject.toml"


def read_version():
    with open(VERSION_FILE) as f:
        match = re.search(r'__version__\s*=\s*"(.+?)"', f.read())
        if not match:
            raise ValueError(f"Cannot find __version__ in {VERSION_FILE}")
        return match.group(1)


def bump(version, part="patch"):
    major, minor, patch = [int(x) for x in version.split(".")]
    if part == "major":
        major += 1
        minor = 0
        patch = 0
    elif part == "minor":
        minor += 1
        patch = 0
    else:
        patch += 1
    return f"{major}.{minor}.{patch}"


def write_version(new_version):
    # Update src/version.py
    with open(VERSION_FILE) as f:
        content = f.read()
    content = re.sub(
        r'__version__\s*=\s*".*?"',
        f'__version__ = "{new_version}"',
        content,
    )
    with open(VERSION_FILE, "w") as f:
        f.write(content)

    # Update pyproject.toml
    with open(PYPROJECT_FILE) as f:
        content = f.read()
    content = re.sub(
        r'^version\s*=\s*".*?"',
        f'version = "{new_version}"',
        content,
        flags=re.MULTILINE,
    )
    with open(PYPROJECT_FILE, "w") as f:
        f.write(content)


def git_commit_and_tag(version):
    tag = f"v{version}"
    subprocess.run(["git", "add", VERSION_FILE, PYPROJECT_FILE], check=True)
    subprocess.run(["git", "commit", "-m", f"release: {tag}"], check=True)
    subprocess.run(["git", "tag", tag], check=True)
    print(f"✅ Created commit and tag: {tag}")


def main():
    part = sys.argv[1] if len(sys.argv) > 1 else "patch"
    if part not in ("major", "minor", "patch"):
        print(f"❌ Invalid argument: {part}. Use: major | minor | patch")
        sys.exit(1)

    old = read_version()
    new = bump(old, part)
    print(f"🔄 Bumping version: {old} → {new} ({part})")

    write_version(new)
    git_commit_and_tag(new)


if __name__ == "__main__":
    main()
