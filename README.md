# Atlanta Weekly Event Digest 🗓

Automatically searches Eventbrite for **tech networking** and **woodworking/DIY** events 
in the Atlanta area and emails you a formatted digest every Sunday morning.

**Cost: $0**

---

## Setup (15 minutes)

### 1. Get a free Eventbrite API token
1. Go to https://www.eventbrite.com/platform/api
2. Sign in and create a new app
3. Copy your **Private Token**

### 2. Enable Gmail App Password
1. Go to your Google Account → Security → 2-Step Verification (must be on)
2. At the bottom: **App passwords**
3. Create one named "Event Digest" → copy the 16-character password

### 3. Create the GitHub repo
```bash
git init atlanta-event-digest
cd atlanta-event-digest
# Copy fetch_events.py and .github/ folder into this directory
git add .
git commit -m "Initial setup"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/atlanta-event-digest.git
git push -u origin main
```

### 4. Add GitHub Secrets
In your repo → **Settings → Secrets and variables → Actions → New repository secret**

| Secret name        | Value                          |
|--------------------|-------------------------------|
| `EVENTBRITE_TOKEN` | Your Eventbrite private token  |
| `GMAIL_USER`       | your.email@gmail.com           |
| `GMAIL_APP_PASS`   | 16-char Gmail app password     |
| `TO_EMAIL`         | Email to receive the digest    |

### 5. Test it manually
Go to **Actions tab** → "Weekly Atlanta Event Digest" → **Run workflow**

You should receive an email within ~30 seconds.

---

## Schedule
Runs automatically every **Sunday at 8:00 AM Eastern**.  
Events shown cover the next **14 days**.

## Customizing
- **Location radius**: Change `LOCATION_WITHIN = "25mi"` in `fetch_events.py`
- **Search terms**: Edit the `CATEGORIES` dict to add/remove keywords
- **Lookahead window**: Change `timedelta(days=14)` for more/fewer days ahead
- **Schedule**: Edit the cron expression in `.github/workflows/weekly_digest.yml`
  - Tool: https://crontab.guru

---

## Limitations
- Eventbrite only — Meetup.com's API is paywalled
- Events must be listed on Eventbrite to appear
- Facebook/community events won't be captured
