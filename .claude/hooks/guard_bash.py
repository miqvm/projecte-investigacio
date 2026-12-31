"""Block shell commands that could reach real data or bypass the user's review.

This catches mistakes; it is not a sandbox. The stronger barrier is that agents
use a MySQL user that can only reach the agent database.
"""

import json
import re
import sys

RULES = [
    (
        r"app\.ini(?!\.template)",
        "app.ini holds the credentials of the real database. Agents don't need it.",
    ),
    (
        r"\bENVIRON?MENT=(?!['\"]?AGENT\b)|\bunset\b|\benv\s+(-i|-u|--unset)|CLAUDECODE",
        "Agents always run with ENVIRONMENT=AGENT.",
    ),
    (
        r"setup_agent_db|backup_db|\bmysql(dump|admin|import)\b|\bmysql\s+-"
        r"|(^|[;&|(\n])\s*mysql\s",
        "Only the user runs database administration. Ask them to do it.",
    ),
    (
        r"pythonanywhere",
        "Agents never connect to the live site. Give the user the steps instead.",
    ),
    (
        r"\bgrep\s+(\S+\s+)*?(-[a-zA-Z]*[rR]|--recursive)|\brg\s.*(--no-ignore|-[a-zA-Z]*u)",
        "This would also search ignored files with credentials. Use 'git grep'.",
    ),
    (
        r"\bgit\s+push\b[^&|;\n]*(\s-[a-zA-Z]*[fd]\b|\s--(force|delete|mirror|all)"
        r"|\s\+|[\s:]main(?![\w/-]))",
        "Never push to main, force-push or delete remote branches.",
    ),
    (
        r"\bgh\s+pr\s+merge\b",
        "Only the user merges pull requests.",
    ),
]


def main():
    command = json.load(sys.stdin).get("tool_input", {}).get("command", "")
    for pattern, reason in RULES:
        if re.search(pattern, command):
            print(
                f"Blocked: {reason} (If the command only mentions this in a text, "
                "such as a commit message, write the text to a file and pass the file.)",
                file=sys.stderr,
            )
            sys.exit(2)


main()
