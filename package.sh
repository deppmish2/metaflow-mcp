#!/bin/bash

# This script creates a compressed tarball of the project,
# including the .git history, while excluding temporary files,
# build artifacts, and the virtual environment.

set -e

ARCHIVE_NAME="outerbounds-mcp.tar.gz"

# List of patterns to exclude from the archive.
# We include items from .gitignore and other transient files.
EXCLUDE_PATTERNS=(
  "--exclude=./.venv"
  "--exclude=./__pycache__"
  "--exclude=./*.pyc"
  "--exclude=./build"
  "--exclude=./dist"
  "--exclude=./*.egg-info"
  "--exclude=./.DS_Store"
  "--exclude=./.gemini"
  "--exclude=./.ruff_cache"
  "--exclude=./$ARCHIVE_NAME"
  "--exclude=./package.sh"
)

echo "Creating project archive: $ARCHIVE_NAME"

# Create the tarball, excluding specified patterns.
tar -czf "$ARCHIVE_NAME" "${EXCLUDE_PATTERNS[@]}" .

echo "Archive created successfully at $(pwd)/$ARCHIVE_NAME"
