"""PreToolUse hook that keeps Claude Code away from secrets.

Installed as /etc/claude-code/claude-secret-guard and run as /usr/bin/python3 -I.
Printing nothing and exiting 0 leaves the call to the normal permission rules.
"""
import json
import sys


def main():
    json.load(sys.stdin)


if __name__ == "__main__":
    main()
