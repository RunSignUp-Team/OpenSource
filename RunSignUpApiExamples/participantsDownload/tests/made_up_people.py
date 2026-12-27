"""Made-up participants, in the format that the API sends."""

EVENTS = {"456": 6000, "789": 10, "2500": 2500, "0": 0}  # Event ID: number of participants
PARTICIPANTS = {event_id: [{
    "registration_id": int(event_id) * 10000 + n,
    "event_id": int(event_id),
    "bib_num": None if n % 5 == 0 else n,
    "user": {"first_name": "Zoë", "last_name": 'O\'Test, "Jr."', "address": {"city": "Sampletown"}},
    "question_responses": [{"question_id": 1, "response": "Yes"}] if n % 3 == 0 else [],
} for n in range(count)] for event_id, count in EVENTS.items()}
