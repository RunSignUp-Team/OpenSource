# Usage: jq -r -f to-csv.jq participants.json > participants.csv
# Nested values get a column each, such as user.address.city

# The order and number of questions differ per person, so name them by ID, not position.
# Several answers come as a list called "responses", and one answer as "response".
def name_questions:
	if (.question_responses | type) == "array" then
		.question_responses |= (map({
			key: "Q\(.question_id) \(.question_text)",
			value: (if .responses then .responses | join("; ") else .response end)
		}) | from_entries)
	else . end;

[.[] | name_questions | [paths(type != "object" and type != "array") as $path
	| {key: ($path | map(tostring) | join(".")), value: getpath($path)}] | from_entries] as $rows
| (reduce ($rows[] | keys_unsorted[]) as $key ({}; .[$key] = true) | keys_unsorted) as $columns
| "\uFEFF" + ($columns | @csv), # The byte order mark tells Excel that this is UTF-8
	($rows[] | [.[$columns[]]] | @csv)
