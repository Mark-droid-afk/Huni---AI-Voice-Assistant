import re

RULES = {
    "name": (r"[^\W\d_](?:[^\W\d_]|[ .'-]){0,49}", "Name: letters only, up to 50."),
    "GROQ_API_KEY": (r"(gsk_[A-Za-z0-9]{20,200})?", "A Groq key starts with gsk_."),
    "VOICE": (r"([a-z]{2,3}-[A-Z]{2}-[A-Za-z]+Neural)?", "Voice looks like fil-PH-AngeloNeural."),
    "CITY_LAT": (r"(-?([0-8]?\d(\.\d+)?|90(\.0+)?))?", "Latitude is -90 to 90."),
    "CITY_LON": (r"(-?((1[0-7]\d|\d?\d)(\.\d+)?|180(\.0+)?))?", "Longitude is -180 to 180."),
    "WEEKLY_BUDGET": (r"(\d{1,8}(\.\d{1,2})?)?", "Budget: numbers only."),
    "amount": (r"\d{1,8}(\.\d+)?", "Amount: positive numbers only."),
    "due": (r"(\d{4}-\d\d-\d\d(T\d\d:\d\d)?(\|(daily|weekly|monthly))?|(Mon|Tue|Wed|Thu|Fri|Sat|Sun) \d\d:\d\d)?",
            "Date looks like 2027-01-05T09:00."),
}

def check(field: str, value) -> str:
    value = str(value).strip()
    pattern, message = RULES[field]
    if not re.fullmatch(pattern, value):
        raise ValueError(message)
    return value

def clean(text, limit=500) -> str:
    """Strip control characters; SQL safety comes from parameterized queries."""
    text = "".join(c for c in str(text) if c.isprintable() or c == "\n").strip()
    if not text or len(text) > limit:
        raise ValueError(f"Enter 1 to {limit} characters.")
    if re.search(r"<\s*[/!]?[a-zA-Z]", text):
        raise ValueError("HTML tags are not allowed.")
    return text
