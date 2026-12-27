"""Made-up participants, in the format that the API sends.

Each person differs in ways that a script could get wrong: other alphabets, quotes, values that look like dates or numbers,
and fields that are empty or missing.
"""
EVENTS = {"456": 6000, "789": 10, "2500": 2500, "0": 0}  # Event ID: number of participants

NAMES = [("Zoë", 'O\'Test, "Jr."'), ("José", "Núñez-Sample"), ("美咲", "見本"), ("Олена", "Зразок"), ("ليلى", "مثال"),
         ("Anh", "Nguyễn"), ("Sam", "<b>Test</b> & Co"), ("Back\\slash", "Tab\tNew\nline"), ("🏃 Kai", "Example"), ("Null", "None")]
QUESTIONS = [
    [],
    [{"question_id": 1, "question_text": "School", "response": "High"}],
    [{"question_id": 2, "question_text": "Shirts", "responses": ["S", "M, tall"], "response_ids": [7, 8]},
     {"question_id": 1, "question_text": "School", "response": "2027-01-01T08:00:00"}],
    [{"question_id": 2, "question_text": "Shirts", "responses": ["S"], "response_ids": [7]}],
]


def person(event_id, n):
    first_name, last_name = NAMES[n % len(NAMES)]
    participant = {
        "registration_id": event_id * 10000 + n,
        "event_id": event_id,
        "bib_num": None if n % 5 == 0 else n,
        "amount_paid": "$25.50",
        "user": {
            "first_name": first_name,
            "last_name": last_name,
            "gender": "MFX"[n % 3],
            "dob": f"{1950 + n % 60}-02-03",
            "phone": "" if n % 4 == 0 else "555-0100",
            "address": {"street": "1 Example St", "city": "Sampletown", "zipcode": "07704", "country_code": "US"},
        },
    }
    if n % 7:  # The API leaves out some fields when they have no value
        participant["question_responses"] = QUESTIONS[n % len(QUESTIONS)]
    if n % 6 == 0:
        participant["team_name"] = "Team 007"
    return participant


PARTICIPANTS = {str(event_id): [person(event_id, n) for n in range(count)]
                for event_id, count in ((int(name), count) for name, count in EVENTS.items())}
