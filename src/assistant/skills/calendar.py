from datetime import datetime, timedelta, timezone
from pathlib import Path
from ..domain.models import Skill

SCOPES = ["https://www.googleapis.com/auth/calendar.events"]

def service():
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build as api
    token = Path("token.json")
    creds = Credentials.from_authorized_user_file(token, SCOPES) if token.exists() else None
    if creds and creds.expired and creds.refresh_token:
        from google.auth.transport.requests import Request
        try:
            creds.refresh(Request())
            token.write_text(creds.to_json())
        except Exception:
            creds = None
    if not creds or not creds.valid:
        creds = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES).run_local_server(port=0)
        token.write_text(creds.to_json())
    return api("calendar", "v3", credentials=creds)

def upcoming():
    now = datetime.now(timezone.utc).isoformat()
    events = service().events().list(calendarId="primary", timeMin=now, maxResults=10,
                                     singleEvents=True, orderBy="startTime").execute()
    return str([(e.get("summary"), e["start"]) for e in events["items"]])

def add_event(title, start):
    begin = datetime.fromisoformat(start).astimezone()
    body = {"summary": title, "start": {"dateTime": begin.isoformat()},
            "end": {"dateTime": (begin + timedelta(hours=1)).isoformat()}}
    service().events().insert(calendarId="primary", body=body).execute()
    return "Event added."

def build():
    return [Skill("calendar_list", "Upcoming Google Calendar events", upcoming),
            Skill("calendar_add", "Add a 1-hour calendar event", add_event,
                  {"title": "title", "start": "YYYY-MM-DDTHH:MM"})]
