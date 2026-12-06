#!/usr/bin/env bash
# Wait, in one blocking command, for an automated reviewer's review of one pull request head on GitHub.
#
#   review-bot-wait.sh <owner/repo> <pull request number> <head sha> [reviewer login regex] [minutes]
#
#   reviewer login regex   matched against the review author's login, case ignored; default "copilot"
#   minutes                how long to wait; default 10
#
# Needs the gh command-line tool, signed in with access to the repository.
# Exit codes: 0 a review on that head arrived, 1 none in time, 2 wrong use.
set -u

if [ $# -lt 3 ]; then
  sed -n '2,10p' "$0" | sed 's/^# \{0,1\}//'
  exit 2
fi
repo=$1 pr=$2 sha=$3 who=${4:-copilot} minutes=${5:-10}
case $minutes in ''|*[!0-9]*) echo "minutes must be a whole number" >&2; exit 2 ;; esac
command -v gh >/dev/null || { echo "gh is not installed" >&2; exit 2; }

rounds=$((minutes * 6))
i=1
while [ "$i" -le "$rounds" ]; do
  n=$(gh api "repos/$repo/pulls/$pr/reviews" --paginate \
        --jq "[.[] | select(.user.login | test(\"$who\"; \"i\")) | select(.commit_id == \"$sha\")] | length" 2>/dev/null \
      | awk '{ s += $1 } END { print s + 0 }')
  if [ "$n" -ge 1 ]; then
    echo "$repo#$pr: review on ${sha:0:9} after $((i * 10)) s"
    exit 0
  fi
  sleep 10
  i=$((i + 1))
done
echo "$repo#$pr: no review on ${sha:0:9} after $minutes min"
exit 1
