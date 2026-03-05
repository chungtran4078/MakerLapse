#!/bin/bash
set -e

# Release script: bump version → push → push tags
# Usage:
#   ./release.sh          # bump patch
#   ./release.sh minor    # bump minor
#   ./release.sh major    # bump major

python3 bump_version.py "$@"
git push
git push --tags

echo "🚀 Release pushed! GitHub Actions will build and create the release."
