import calendar
from datetime import datetime, timedelta

def next_due(due, repeat):
    start = when = datetime.fromisoformat(due)
    months = 0
    while when <= datetime.now():
        if repeat == "monthly":
            months += 1
            year, month = divmod(start.month - 1 + months, 12)
            year, month = start.year + year, month + 1
            when = start.replace(year=year, month=month, day=min(start.day, calendar.monthrange(year, month)[1]))
        else:
            when += timedelta(days=1 if repeat == "daily" else 7)
    return when.strftime("%Y-%m-%dT%H:%M")
