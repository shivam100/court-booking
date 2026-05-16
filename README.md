# Avalon Access — Sport Court Auto-Booking

Automates booking the Sport Court on [avalonaccess.com](https://avalonaccess.com) using Selenium and BeautifulSoup.

---

## Prerequisites

- Python 3.8+
- Google Chrome browser installed
- Internet connection

---

## Installation

### 1. Install pip (if not already available)

```bash
curl -sS https://bootstrap.pypa.io/get-pip.py | python3 - --break-system-packages
```

### 2. Install required Python packages

```bash
python3 -m pip install selenium webdriver-manager beautifulsoup4 --break-system-packages
```

> `webdriver-manager` automatically downloads the correct ChromeDriver version — no manual setup needed.

---

## Usage

### Basic command

```bash
python3 book_court.py \
  --email YOUR_EMAIL \
  --password YOUR_PASSWORD \
  --date YYYY-MM-DD \
  --start "H:MM AM/PM" \
  --end "H:MM AM/PM"
```

### Example — book 12:00 PM to 1:00 PM on May 17, 2026

```bash
python3 book_court.py \
  --email potato@gmail.com \
  --password "YourPassword" \
  --date 2026-05-17 \
  --start "12:00 PM" \
  --end "1:00 PM"
```

---

## All options

| Argument | Required | Default | Description |
|---|---|---|---|
| `--email` | Yes | — | Your Avalon Access login email |
| `--password` | Yes | — | Your Avalon Access password |
| `--date` | Yes | — | Booking date in `YYYY-MM-DD` format |
| `--start` | Yes | — | Start time, e.g. `"12:00 PM"` |
| `--end` | Yes | — | End time, e.g. `"1:00 PM"` |
| `--people` | No | `4` | Number of people in your party |
| `--event` | No | _(empty)_ | Optional short event title (max 100 chars) |
| `--headless` | No | off | Run Chrome without opening a visible window |
| `--dry-run` | No | off | Fill the form but do not click Reserve |

---

## Dry run (recommended before first use)

Use `--dry-run` to open the browser, fill in all fields, and pause before submitting so you can verify everything looks correct:

```bash
python3 book_court.py \
  --email potato@gmail.com \
  --password "YourPassword" \
  --date 2026-05-17 \
  --start "12:00 PM" \
  --end "1:00 PM" \
  --dry-run
```

Press **Enter** in the terminal to close the browser once you have reviewed the form.

---

## Scheduling with Cron (auto-book every day)

You can schedule the script to run automatically at 12:01 AM every night using a cron job. It books the court **7 days in advance** — the maximum Avalon allows.

### Step 1 — Edit `run_booking.sh`

Open `run_booking.sh` and set your preferred time slot:

```bash
START="12:00 PM"
END="1:00 PM"
```

### Step 2 — Add the cron job

```bash
crontab -e
```

Add this line at the bottom:

```
1 0 * * * /home/shivam-thakur/court_booking/run_booking.sh
```

Save and verify:

```bash
crontab -l
```

### Step 3 — Check the logs

```bash
cat /home/shivam-thakur/court_booking/booking.log
```

### How it works

Every night at 12:01 AM the script books the court 7 days from today:

| Cron runs on | Books slot for |
|---|---|
| May 15 at 12:01 AM | May 22 |
| May 16 at 12:01 AM | May 23 |
| May 17 at 12:01 AM | May 24 |

To change the lookahead, edit `+7 days` in `run_booking.sh`.

> **Note:** Your laptop must be **on and not suspended** at 12:01 AM for cron to fire. If your machine is usually asleep at midnight, change the cron time to when it's reliably awake, e.g. `0 8 * * *` for 8:00 AM.

---

## Court rules (Avalon at Mission Bay)

- Open **8:00 AM – 10:00 PM** daily
- Closed at **6:00 PM on Mondays** and **6:30 PM on Thursdays** (fitness class)
- Reservations must be made **1 day to 7 days in advance**
- Reservation duration is exactly **1 hour**
- Valid time slots are in **30-minute increments**: `6:00 AM`, `6:30 AM`, `7:00 AM` ... `9:00 PM`, `9:30 PM`

---

## Project structure

```
court_booking/
├── book_court.py      # Main booking script
├── run_booking.sh     # Wrapper script for cron (edit time slot here)
├── booking.log        # Auto-created log of all cron runs
├── requirements.txt   # Python dependencies
└── README.md
```

---

## Troubleshooting

**Chrome version mismatch** — `webdriver-manager` handles this automatically. If you see a driver error, run:
```bash
python3 -m pip install --upgrade webdriver-manager --break-system-packages
```

**Slot already taken** — The right panel on the booking form shows available time slots for the selected date. Pick a time from that list.

**Login fails** — Double-check your email and password. The script prints which fields it found, which helps diagnose issues.

**Cron job not running** — Make sure the script is executable (`chmod +x run_booking.sh`) and your machine is not asleep at the scheduled time.
