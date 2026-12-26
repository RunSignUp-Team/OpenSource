#Requires -Version 7
# Usage: ./to-csv.ps1
# Converts participants.json to participants.csv
$ErrorActionPreference = 'Stop'

function Get-Text($Element) { $Element.ValueKind -eq 'String' ? $Element.GetString() : ($Element.ValueKind -in 'Null', 'Undefined' ? '' : $Element.GetRawText()) }

# The order and number of questions differ per person, so name them by ID, not position.
# Several answers come as a list called "responses", and one answer as "response".
function Add-Questions($List, $Row) {
	foreach ($question in $List.EnumerateArray()) {
		$field = @{}
		foreach ($item in $question.EnumerateObject()) { $field[$item.Name] = $item.Value }
		$answers = $field['responses']?.ValueKind -eq 'Array' ? $field['responses'].EnumerateArray() : @($field['response'])
		$Row["question_responses.Q$(Get-Text $field['question_id']) $(Get-Text $field['question_text'])"] = ($answers | Where-Object { $_ } | ForEach-Object { Get-Text $_ }) -join '; '
	}
}

# Nested values get a column each, such as user.address.city
function Add-Values($Element, [string]$Path, $Row) {
	switch ($Element.ValueKind) {
		'Object' {
			foreach ($item in $Element.EnumerateObject()) {
				if (-not $Path -and $item.Name -eq 'question_responses' -and $item.Value.ValueKind -eq 'Array') { Add-Questions $item.Value $Row }
				else { Add-Values $item.Value ($Path ? "$Path.$($item.Name)" : $item.Name) $Row }
			}
		}
		'Array' { $i = 0; foreach ($item in $Element.EnumerateArray()) { Add-Values $item "$Path.$i" $Row; $i++ } }
		default { $Row[$Path] = Get-Text $Element }
	}
}
function Join-Line($Values) { ($Values | ForEach-Object { '"' + "$_".Replace('"', '""') + '"' }) -join ',' }

$json = [System.Text.Json.JsonDocument]::Parse([IO.File]::ReadAllText("$PWD/participants.json"))
$columns = [System.Collections.Specialized.OrderedDictionary]::new()
$rows = foreach ($participant in $json.RootElement.EnumerateArray()) {
	$row = [System.Collections.Generic.Dictionary[string, string]]::new()
	Add-Values $participant '' $row
	foreach ($key in $row.Keys) { $columns[$key] = $true }
	$row
}
$lines = @(Join-Line $columns.Keys) + @(foreach ($row in $rows) { Join-Line ($columns.Keys | ForEach-Object { $row.ContainsKey($_) ? $row[$_] : '' }) })

# The byte order mark ($true) tells Excel that the file is UTF-8
[IO.File]::WriteAllLines("$PWD/participants.csv", [string[]]$lines, [Text.UTF8Encoding]::new($true))
"Saved $(@($rows).Count) rows to participants.csv"
