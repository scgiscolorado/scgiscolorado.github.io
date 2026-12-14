"""Refresh assets/data/events.json from the chapter's public Google Calendar.

Run daily by .github/workflows/sync-events.yml. Keeps events that haven't
ended yet (up to a year out). If the calendar can't be read, the existing
file is left alone, and the page still moves past events on its own.
"""
import json
import re
import sys
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

CAL_ID = "scgis_colorado_chapter@scgis.org"
ICS_URL = (
    "https://calendar.google.com/calendar/ical/"
    + urllib.parse.quote(CAL_ID)
    + "/public/basic.ics"
)
OUT = Path(__file__).resolve().parents[2] / "assets" / "data" / "events.json"
DENVER = ZoneInfo("America/Denver")


def unfold(text):
    return re.sub(r"\r?\n[ \t]", "", text).splitlines()


def unescape(v):
    return (
        v.replace("\\n", " ").replace("\\N", " ").replace("\\,", ",")
        .replace("\\;", ";").replace("\\\\", "\\").strip()
    )


def parse_dt(params, value):
    if "VALUE=DATE" in params or len(value) == 8:
        d = date(int(value[:4]), int(value[4:6]), int(value[6:8]))
        return datetime(d.year, d.month, d.day, tzinfo=DENVER), True
    dt = datetime.strptime(value.rstrip("Z"), "%Y%m%dT%H%M%S")
    if value.endswith("Z"):
        return dt.replace(tzinfo=timezone.utc).astimezone(DENVER), False
    m = re.search(r"TZID=([^;:]+)", params)
    return dt.replace(tzinfo=ZoneInfo(m.group(1)) if m else DENVER).astimezone(DENVER), False


def event_url(uid):
    # Same link Google uses for "htmlLink": base64("<event id> <calendar id>")
    import base64
    eid = uid.split("@")[0]
    token = base64.urlsafe_b64encode(f"{eid} {CAL_ID}".encode()).decode().rstrip("=")
    return f"https://www.google.com/calendar/event?eid={token}&ctz=America/Denver"


def main():
    with urllib.request.urlopen(ICS_URL, timeout=30) as r:
        lines = unfold(r.read().decode("utf-8"))

    now = datetime.now(DENVER)
    horizon = now + timedelta(days=366)
    events, cur = [], None
    for line in lines:
        if line == "BEGIN:VEVENT":
            cur = {}
        elif line == "END:VEVENT" and cur is not None:
            if cur.get("status") != "CANCELLED" and "start" in cur:
                start, all_day = cur["start"]
                end = cur.get("end", (start + timedelta(days=1 if all_day else 0, hours=0 if all_day else 2), all_day))[0]
                if end > now and start < horizon:
                    events.append({
                        "title": cur.get("title", "SCGIS Colorado event"),
                        "start": start.isoformat(),
                        "end": end.isoformat(),
                        "location": cur.get("location", ""),
                        "url": event_url(cur.get("uid", "")) if cur.get("uid") else "",
                    })
            cur = None
        elif cur is not None and ":" in line:
            key, value = line.split(":", 1)
            name, _, params = key.partition(";")
            if name == "SUMMARY":
                cur["title"] = unescape(value)
            elif name == "LOCATION":
                cur["location"] = unescape(value)
            elif name == "UID":
                cur["uid"] = value
            elif name == "STATUS":
                cur["status"] = value
            elif name == "DTSTART":
                cur["start"] = parse_dt(params, value)
            elif name == "DTEND":
                cur["end"] = parse_dt(params, value)

    events.sort(key=lambda e: e["start"])
    new = json.dumps(events, indent=2, ensure_ascii=False) + "\n"
    if OUT.exists() and OUT.read_text() == new:
        print("events.json already up to date")
        return
    OUT.write_text(new)
    print(f"wrote {len(events)} events")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # leave the existing file in place
        print(f"Could not refresh events: {exc}", file=sys.stderr)
        sys.exit(1)
