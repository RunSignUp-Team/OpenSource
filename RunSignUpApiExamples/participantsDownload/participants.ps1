#Requires -Version 7
# Get every page with curl, and combine them into participants.json
# Usage: ./participants.ps1 RACE_ID "EVENT_ID,EVENT_ID"
param(
	[Parameter(Mandatory)][string]$RaceId,
	[Parameter(Mandatory)][string]$EventIds
)
$ErrorActionPreference = 'Stop'
$pageSize = 2500 # The most that the API allows now. A lower limit works too.
$rows = [System.Collections.Generic.List[string]]::new()
$file = New-TemporaryFile

try {
	$page = 1
	do {
		curl -K curl.cfg -o $file "https://api.runsignup.com/rest/race/$RaceId/participants?event_id=$EventIds&page=$page&results_per_page=$pageSize&format=json&supports_nb=T&include_questions=T"
		if ($LASTEXITCODE -ne 0) { throw "curl failed with exit code $LASTEXITCODE" }
		$text = [IO.File]::ReadAllText($file)

		# Errors can arrive with HTTP status 200, so check the body
		if (-not $text.TrimStart().StartsWith('[')) { throw "Request failed: $text" }

		# The response is a list with one entry per event
		$count = 0
		foreach ($entry in [System.Text.Json.JsonDocument]::Parse($text).RootElement.EnumerateArray()) {
			$list = $entry.EnumerateObject() | Where-Object Name -EQ 'participants'
			if ($list.Value.ValueKind -eq 'Array') {
				foreach ($row in $list.Value.EnumerateArray()) { $rows.Add($row.GetRawText()); $count++ }
			}
		}
		$page++
	} while ($count -gt 0) # Get pages until one is empty
} finally {
	Remove-Item $file
}

[IO.File]::WriteAllText("$PWD/participants.json", "[`n" + ($rows -join ",`n") + "`n]`n")
"Saved $($rows.Count) participants to participants.json"
