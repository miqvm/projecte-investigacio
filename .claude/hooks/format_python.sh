#!/bin/bash
# Format a Python file after an agent edits it.
file=$(jq -r '.tool_input.file_path // empty')
if [[ $file == "$CLAUDE_PROJECT_DIR"/*.py && -f $file ]]; then
    cd "$CLAUDE_PROJECT_DIR" && uv run --quiet ruff format --quiet --force-exclude "$file"
fi
