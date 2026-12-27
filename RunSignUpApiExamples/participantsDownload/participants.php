<?php

// Usage: php participants.php RACE_ID EVENT_ID[,EVENT_ID...]

if (PHP_SAPI !== 'cli')
	exit('Run this from the command line');
if ($argc !== 3)
{
	fwrite(STDERR, "Usage: php participants.php RACE_ID EVENT_ID[,EVENT_ID...]\n");
	exit(2);
}
list(, $raceId, $eventIds) = $argv;
$credentials = json_decode(file_get_contents(__DIR__ . '/credentials.json'), true);
if (!$credentials)
{
	fwrite(STDERR, "Could not read credentials.json\n");
	exit(1);
}

// Secrets that the API takes as HTTP headers, such as X-RSU-API-REG-SECRET
$headers = array();
foreach ($credentials['headers'] as $name => $value)
	$headers[] = $name . ': ' . $value;

$curl = curl_init();
curl_setopt($curl, CURLOPT_RETURNTRANSFER, true);
curl_setopt($curl, CURLOPT_HTTPHEADER, $headers);

$pageSize = 2500; // The most that the API allows now. A lower limit works too.
$participants = array();
$page = 1;

do
{
	$query = http_build_query($credentials['params'] + array(
		'format' => 'json',
		'event_id' => $eventIds,
		'page' => $page++,
		'results_per_page' => $pageSize,
		'supports_nb' => 'T',
		'include_questions' => 'T'
	));
	curl_setopt($curl, CURLOPT_URL, "https://api.runsignup.com/rest/race/{$raceId}/participants?{$query}");
	$response = curl_exec($curl);
	if ($response === false)
	{
		fwrite(STDERR, 'Could not connect: ' . curl_error($curl) . "\n");
		exit(1);
	}

	// Errors can arrive with HTTP status 200, so check the body as well
	$status = curl_getinfo($curl, CURLINFO_HTTP_CODE);
	$data = json_decode($response);
	if ($status !== 200 || !is_array($data))
	{
		fwrite(STDERR, "Request failed (HTTP {$status}): {$response}\n");
		exit(1);
	}

	// The response is a list with one entry per event
	$count = 0;
	foreach ($data as $event)
	{
		if (empty($event->participants))
			continue;
		foreach ($event->participants as $participant)
			$participants[] = $participant;
		$count += count($event->participants);
	}
} while ($count > 0); // Get pages until one is empty

file_put_contents('participants.json', json_encode($participants, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE));
echo 'Saved ' . count($participants) . " participants to participants.json\n";
