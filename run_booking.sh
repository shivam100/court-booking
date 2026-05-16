#!/bin/bash

# Edit these values before scheduling
EMAIL="thakurshivam100@gmail.com"
PASSWORD="Pec@160012"
PEOPLE=4

# Book 7 days from today at 12:00 PM - 1:00 PM
# (Avalon allows booking 1-7 days in advance)
DATE=$(date -d "+7 days" +%Y-%m-%d)
START="12:00 PM"
END="1:00 PM"

LOG_FILE="/home/shivam-thakur/court_booking/booking.log"

echo "----------------------------------------" >> "$LOG_FILE"
echo "Run at: $(date)" >> "$LOG_FILE"
echo "Booking date: $DATE  $START → $END" >> "$LOG_FILE"

python3 /home/shivam-thakur/court_booking/book_court.py \
  --email "$EMAIL" \
  --password "$PASSWORD" \
  --date "$DATE" \
  --start "$START" \
  --end "$END" \
  --people "$PEOPLE" \
  --headless >> "$LOG_FILE" 2>&1

echo "Exit code: $?" >> "$LOG_FILE"
