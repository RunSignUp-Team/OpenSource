#Requires -Version 5.1
# Usage: ./to-csv.ps1
# Converts participants.json to participants.csv
$ErrorActionPreference = 'Stop'

function Get-Text($Value) {
	if ($Value -is [bool]) { return "$Value".ToLower() }
	if ($Value -is [datetime]) { return $Value.ToString('yyyy-MM-ddTHH:mm:ssK') } # PowerShell 7 turns this format into a date
	"$Value"
}

# The order and number of questions differ per person, so name them by ID, not position.
# Several answers come as a list called "responses", and one answer as "response".
function Add-Questions($List, $Row) {
	foreach ($question in $List) {
		$answers = if ($question.responses -is [array]) { $question.responses } else { $question.response }
		$texts = foreach ($answer in $answers) { if ($null -ne $answer) { Get-Text $answer } }
		$Row["question_responses.Q$($question.question_id) $($question.question_text)"] = $texts -join '; '
	}
}

# Nested values get a column each, such as user.address.city
function Add-Values($Value, [string]$Path, $Row) {
	if ($Value -is [System.Management.Automation.PSCustomObject]) {
		foreach ($item in $Value.PSObject.Properties) {
			if (-not $Path -and $item.Name -eq 'question_responses' -and $item.Value -is [array]) { Add-Questions $item.Value $Row }
			elseif ($Path) { Add-Values $item.Value "$Path.$($item.Name)" $Row }
			else { Add-Values $item.Value $item.Name $Row }
		}
	} elseif ($Value -is [array]) {
		for ($i = 0; $i -lt $Value.Count; $i++) { Add-Values $Value[$i] "$Path.$i" $Row }
	} else {
		$Row[$Path] = Get-Text $Value
	}
}

function Join-Line($Values) { @(foreach ($value in $Values) { '"' + "$value".Replace('"', '""') + '"' }) -join ',' }

$participants = ConvertFrom-Json ([IO.File]::ReadAllText("$PWD/participants.json"))
$columns = New-Object System.Collections.Specialized.OrderedDictionary
$rows = New-Object System.Collections.Generic.List[object]
foreach ($participant in $participants) {
	$row = New-Object System.Collections.Specialized.OrderedDictionary
	Add-Values $participant '' $row
	foreach ($name in $row.Keys) { $columns[$name] = $true }
	$rows.Add($row)
}
$lines = New-Object System.Collections.Generic.List[string]
$lines.Add((Join-Line $columns.Keys))
foreach ($row in $rows) { $lines.Add((Join-Line @(foreach ($name in $columns.Keys) { "$($row[$name])" }))) }

# The byte order mark ($true) tells Excel that the file is UTF-8
[IO.File]::WriteAllLines("$PWD/participants.csv", $lines, (New-Object System.Text.UTF8Encoding $true))
"Saved $($rows.Count) rows to participants.csv"
