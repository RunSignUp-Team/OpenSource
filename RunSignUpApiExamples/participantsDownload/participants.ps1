#Requires -Version 5.1
# Get every page with curl, and combine them into participants.json
# Usage: ./participants.ps1 RACE_ID "EVENT_ID,EVENT_ID"
param(
	[Parameter(Mandatory)][string]$RaceId,
	[Parameter(Mandatory)][string]$EventIds
)
$ErrorActionPreference = 'Stop'
function Exit-WithError($Message) { [Console]::Error.WriteLine($Message); exit 1 }

$pageSize = 2500 # The most that the API allows now. A lower limit works too.
$curl = if ($env:OS -eq 'Windows_NT') { 'curl.exe' } else { 'curl' } # In Windows PowerShell, plain curl is something else
$rows = New-Object System.Collections.Generic.List[string]
$file = New-TemporaryFile

try {
	$page = 1
	do {
		& $curl -K curl.cfg -o $file "https://api.runsignup.com/rest/race/$RaceId/participants?event_id=$EventIds&page=$page&results_per_page=$pageSize&format=json&supports_nb=T&include_questions=T"
		if ($LASTEXITCODE -ne 0) { Exit-WithError "curl failed with exit code $LASTEXITCODE" }
		$text = [IO.File]::ReadAllText($file)

		# Errors can arrive with HTTP status 200, so check the body
		if (-not $text.TrimStart().StartsWith('[')) { Exit-WithError "Request failed: $text" }

		# The response is a list with one entry per event
		$count = 0
		$entries = ConvertFrom-Json $text
		foreach ($entry in $entries) {
			foreach ($row in $entry.participants) { $rows.Add((ConvertTo-Json $row -Depth 100 -Compress)); $count++ }
		}
		$page++
	} while ($count -gt 0) # Get pages until one is empty
} finally {
	Remove-Item $file
}

[IO.File]::WriteAllText("$PWD/participants.json", "[`n" + ($rows -join ",`n") + "`n]`n")
"Saved $($rows.Count) participants to participants.json"
