// Usage: node participants.mjs RACE_ID EVENT_ID[,EVENT_ID...]
import { readFile, writeFile } from 'node:fs/promises';

const [raceId, eventIds] = process.argv.slice(2);
if (!raceId || !eventIds) {
	console.error('Usage: node participants.mjs RACE_ID EVENT_ID[,EVENT_ID...]');
	process.exit(2);
}
const { params, headers } = JSON.parse(await readFile(new URL('credentials.json', import.meta.url), 'utf8'));
const pageSize = 2500; // The most that the API allows now. A lower limit works too.
const participants = [];

// Get pages until one is empty
for (let page = 1; ; page++) {
	const query = new URLSearchParams({
		...params,
		format: 'json',
		event_id: eventIds,
		page,
		results_per_page: pageSize,
		supports_nb: 'T',
		include_questions: 'T',
	});
	const response = await fetch(`https://api.runsignup.com/rest/race/${raceId}/participants?${query}`, { headers });
	const data = await response.json();

	// Errors can arrive with HTTP status 200, so check the body as well
	if (!response.ok || data.error) {
		console.error(`Request failed (HTTP ${response.status}):`, JSON.stringify(data));
		process.exit(1);
	}
	// The response is a list with one entry per event
	const rows = data.flatMap((event) => event.participants ?? []);
	if (rows.length === 0) break;
	participants.push(...rows);
}

await writeFile('participants.json', JSON.stringify(participants, null, 2));
console.log(`Saved ${participants.length} participants to participants.json`);
