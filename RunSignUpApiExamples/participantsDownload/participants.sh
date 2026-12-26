#!/bin/sh
# Get every page with curl and jq, and combine them into participants.json
# Usage: sh participants.sh RACE_ID EVENT_ID[,EVENT_ID...]
set -eu
if [ $# -ne 2 ]; then
	echo "Usage: sh participants.sh RACE_ID EVENT_ID[,EVENT_ID...]" >&2
	exit 2
fi
page_size=2500 # The most that the API allows now. A lower limit works too.
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT

page=1
count=1
# Get pages until one is empty
while [ "$count" -gt 0 ]; do
	file=$(printf '%s/page-%05d.json' "$dir" "$page")
	curl -K curl.cfg -o "$file" "https://api.runsignup.com/rest/race/$1/participants?event_id=$2&page=$page&results_per_page=$page_size&format=json&supports_nb=T&include_questions=T"

	# Errors can arrive with HTTP status 200, so check the body
	if ! jq -e 'type == "array"' "$file" >/dev/null; then
		echo "Request failed: $(cat "$file")" >&2
		exit 1
	fi
	count=$(jq '[.[].participants // [] | length] | add // 0' "$file")
	page=$((page + 1))
done

# Each page is a list with one entry per event. Join the participants of all pages.
jq -s '[.[][].participants // [] | .[]]' "$dir"/page-*.json > participants.json
echo "Saved $(jq length participants.json) participants to participants.json"
