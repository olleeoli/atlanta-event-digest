"""
Atlanta Weekly Event Digest
Searches Eventbrite for tech networking + woodworking/DIY events
and sends a formatted weekly email summary.
"""

import os
import smtplib
import requests
from datetime import datetime, timedelta, timezone
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

# ── Config (set as environment variables or GitHub Secrets) ──────────────────
EVENTBRITE_TOKEN = os.environ["EVENTBRITE_TOKEN"]
GMAIL_USER       = os.environ["GMAIL_USER"]        # your.email@gmail.com
GMAIL_APP_PASS   = os.environ["GMAIL_APP_PASS"]    # Gmail App Password
TO_EMAIL         = os.environ.get("TO_EMAIL", GMAIL_USER)

LOCATION         = "Atlanta, GA"
LOCATION_WITHIN  = "25mi"   # search radius

# Search keyword groups
CATEGORIES = {
    "🖥️ Tech & Networking": [
        "tech networking", "startup networking", "developer meetup",
        "entrepreneur networking", "IT professionals", "tech careers"
    ],
    "🪵 Woodworking & Makers": [
        "woodworking", "DIY seminar", "maker workshop",
        "CNC woodworking", "carpentry", "maker faire", "craft workshop"
    ],
}

# ── Eventbrite API ───────────────────────────────────────────────────────────
BASE_URL = "https://www.eventbriteapi.com/v3"

def get_date_range():
    now   = datetime.now(timezone.utc)
    start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    end   = start + timedelta(days=14)   # 2-week lookahead
    return start.isoformat(), end.isoformat()

def search_events(query: str) -> list[dict]:
    start_date, end_date = get_date_range()
    params = {
        "q":                      query,
        "location.address":       LOCATION,
        "location.within":        LOCATION_WITHIN,
        "start_date.range_start": start_date,
        "start_date.range_end":   end_date,
        "expand":                 "venue",
        "sort_by":                "date",
        "page_size":              10,
    }
    headers = {"Authorization": f"Bearer {EVENTBRITE_TOKEN}"}
    try:
        r = requests.get(f"{BASE_URL}/events/search/", params=params,
                         headers=headers, timeout=10)
        r.raise_for_status()
        return r.json().get("events", [])
    except Exception as e:
        print(f"  ⚠ Eventbrite error for '{query}': {e}")
        return []

def format_event(ev: dict) -> dict:
    venue = ev.get("venue") or {}
    addr  = venue.get("address", {})
    city  = addr.get("city", "")
    state = addr.get("region", "")
    loc   = f"{city}, {state}".strip(", ") or "Online / TBD"

    start_raw = ev.get("start", {}).get("local", "")
    try:
        dt   = datetime.fromisoformat(start_raw)
        date = dt.strftime("%A, %b %-d · %-I:%M %p")
    except Exception:
        date = start_raw

    return {
        "name":  ev.get("name", {}).get("text", "Untitled Event"),
        "date":  date,
        "url":   ev.get("url", "#"),
        "loc":   loc,
        "free":  ev.get("is_free", False),
    }

def collect_events() -> dict[str, list[dict]]:
    results: dict[str, list[dict]] = {}
    seen_ids: set[str] = set()

    for category, queries in CATEGORIES.items():
        bucket: list[dict] = []
        for q in queries:
            print(f"  Searching: {q}")
            for ev in search_events(q):
                eid = ev.get("id")
                if eid and eid not in seen_ids:
                    seen_ids.add(eid)
                    bucket.append(format_event(ev))

        # Sort by date string (works because format is consistent)
        bucket.sort(key=lambda e: e["date"])
        results[category] = bucket[:12]  # cap per category

    return results

# ── Email Builder ────────────────────────────────────────────────────────────
def build_html(events_by_cat: dict[str, list[dict]]) -> str:
    now        = datetime.now()
    week_label = now.strftime("Week of %B %-d, %Y")
    total      = sum(len(v) for v in events_by_cat.values())

    cat_blocks = ""
    for cat, events in events_by_cat.items():
        if not events:
            cat_blocks += f"""
            <div class="category">
              <h2>{cat}</h2>
              <p class="empty">No events found this week. Check back next Sunday.</p>
            </div>"""
            continue

        cards = ""
        for e in events:
            badge = '<span class="badge free">FREE</span>' if e["free"] else ""
            cards += f"""
            <div class="card">
              <div class="card-top">
                <a href="{e['url']}" class="event-name">{e['name']}</a>
                {badge}
              </div>
              <div class="meta">📅 {e['date']}</div>
              <div class="meta">📍 {e['loc']}</div>
              <a href="{e['url']}" class="cta">View Event →</a>
            </div>"""

        cat_blocks += f"""
        <div class="category">
          <h2>{cat}</h2>
          {cards}
        </div>"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
  body        {{ font-family: 'Segoe UI', sans-serif; background:#0f0f0f; color:#e8e8e8; margin:0; padding:0; }}
  .wrapper    {{ max-width:620px; margin:0 auto; padding:28px 16px; }}
  .header     {{ background: linear-gradient(135deg,#1a1a2e,#16213e); border-radius:12px;
                 padding:28px 32px; margin-bottom:28px; border:1px solid #2a2a4a; }}
  .header h1  {{ margin:0 0 6px; font-size:22px; color:#fff; letter-spacing:.5px; }}
  .header p   {{ margin:0; font-size:13px; color:#888; }}
  .count      {{ display:inline-block; background:#3b82f6; color:#fff; border-radius:20px;
                 padding:3px 10px; font-size:12px; font-weight:600; margin-top:10px; }}
  .category   {{ margin-bottom:32px; }}
  .category h2 {{ font-size:15px; font-weight:700; text-transform:uppercase;
                  letter-spacing:1.2px; color:#60a5fa; border-bottom:1px solid #222;
                  padding-bottom:8px; margin-bottom:14px; }}
  .card       {{ background:#181818; border:1px solid #262626; border-radius:10px;
                 padding:16px 18px; margin-bottom:12px; }}
  .card-top   {{ display:flex; justify-content:space-between; align-items:flex-start;
                 gap:8px; margin-bottom:8px; }}
  .event-name {{ font-size:15px; font-weight:600; color:#f0f0f0; text-decoration:none;
                 line-height:1.35; flex:1; }}
  .event-name:hover {{ color:#60a5fa; }}
  .badge.free {{ background:#14532d; color:#4ade80; font-size:11px; font-weight:700;
                 padding:2px 8px; border-radius:12px; white-space:nowrap; }}
  .meta       {{ font-size:12px; color:#666; margin-bottom:4px; }}
  .cta        {{ display:inline-block; margin-top:10px; font-size:12px; color:#3b82f6;
                 text-decoration:none; font-weight:600; }}
  .cta:hover  {{ text-decoration:underline; }}
  .empty      {{ font-size:13px; color:#555; font-style:italic; }}
  .footer     {{ text-align:center; font-size:11px; color:#444; margin-top:32px; }}
</style>
</head>
<body>
<div class="wrapper">
  <div class="header">
    <h1>🗓 Atlanta Weekly Event Digest</h1>
    <p>{week_label}</p>
    <span class="count">{total} events found</span>
  </div>
  {cat_blocks}
  <div class="footer">
    Auto-generated · Events sourced from Eventbrite · Atlanta, GA ±25mi
  </div>
</div>
</body>
</html>"""

def build_plain(events_by_cat: dict[str, list[dict]]) -> str:
    now   = datetime.now()
    lines = [f"Atlanta Weekly Event Digest — {now.strftime('%B %-d, %Y')}", "=" * 50, ""]
    for cat, events in events_by_cat.items():
        lines.append(cat)
        lines.append("-" * 40)
        if not events:
            lines.append("No events found this week.\n")
            continue
        for e in events:
            free = " [FREE]" if e["free"] else ""
            lines += [f"• {e['name']}{free}", f"  {e['date']}", f"  {e['loc']}",
                      f"  {e['url']}", ""]
    return "\n".join(lines)

# ── Send Email ───────────────────────────────────────────────────────────────
def send_email(events_by_cat: dict[str, list[dict]]):
    now     = datetime.now()
    subject = f"🗓 Atlanta Events Digest — {now.strftime('%b %-d, %Y')}"

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"]    = GMAIL_USER
    msg["To"]      = TO_EMAIL
    msg.attach(MIMEText(build_plain(events_by_cat), "plain"))
    msg.attach(MIMEText(build_html(events_by_cat),  "html"))

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(GMAIL_USER, GMAIL_APP_PASS)
        server.sendmail(GMAIL_USER, TO_EMAIL, msg.as_string())
    print(f"✅ Email sent to {TO_EMAIL}")

# ── Main ─────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("🔍 Fetching Atlanta events...")
    events = collect_events()
    total  = sum(len(v) for v in events.values())
    print(f"📦 Found {total} unique events across all categories")
    send_email(events)
