#!/bin/bash
# Daily commit reminder for AutoML Ops (macOS).
#
# Reads today's entry from docs/DAILY_PLAN.md, checks whether a commit was made
# today, and shows a notification. Run it by hand to see today's task:
#
#   scripts/commit-reminder.sh
#
# Before 18:00 it always notifies with today's task. From 18:00 it only
# notifies if there is still no commit today, or one that is not pushed.

set -u

REPO="$(cd "$(dirname "$0")/.." && pwd)"
PLAN="$REPO/docs/DAILY_PLAN.md"
TODAY="$(date +%F)"
HOUR="$(date +%H)"

line="$(grep -F "**$TODAY**" "$PLAN" 2>/dev/null | head -1)"
if [ -z "$line" ]; then
  task="Nothing planned for $TODAY. See docs/DAILY_PLAN.md."
else
  task="$(printf '%s' "$line" | sed -E 's/^[^`]*`([^`]*)`.*$/\1/')"
fi

commits_today="$(git -C "$REPO" log --since="$TODAY 00:00" --oneline 2>/dev/null | wc -l | tr -d ' ')"

unpushed=0
if git -C "$REPO" rev-parse --abbrev-ref '@{u}' >/dev/null 2>&1; then
  unpushed="$(git -C "$REPO" log '@{u}..HEAD' --oneline 2>/dev/null | wc -l | tr -d ' ')"
fi

if [ "$commits_today" -gt 0 ] && [ "$unpushed" -eq 0 ]; then
  status="done"
  title="AutoML Ops: today's commit is done ✓"
elif [ "$commits_today" -gt 0 ]; then
  status="unpushed"
  title="AutoML Ops: committed, not pushed yet"
else
  status="todo"
  title="AutoML Ops: today's commit"
fi

echo "$title"
echo "$TODAY  $task"

# Evening run: stay quiet when the day is already done.
if [ "$HOUR" -ge 18 ] && [ "$status" = "done" ]; then
  exit 0
fi

osascript \
  -e 'on run argv' \
  -e 'display notification (item 1 of argv) with title (item 2 of argv) sound name "Glass"' \
  -e 'end run' \
  "$task" "$title" >/dev/null 2>&1 || true
