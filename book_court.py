"""
Avalon Access - Sport Court Auto-Booking Script

Usage:
    python3 book_court.py --email EMAIL --password PASSWORD --date YYYY-MM-DD --start "H:MM AM/PM" --end "H:MM AM/PM"

Example:
    python3 book_court.py --email thakurshivam100@gmail.com --password yourpassword --date 2026-05-17 --start "12:00 PM" --end "1:00 PM"

Notes:
  - Times must be 1 hour apart (reservation duration is exactly 1 hour)
  - Valid times: 6:00 AM, 6:30 AM, 7:00 AM ... 9:30 PM, 10:00 PM (30-min increments)
  - Court is closed 6pm Mon and 6:30pm Thu (fitness class)
"""

import argparse
import time
import sys
from datetime import datetime

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup


LOGIN_URL = "https://avalonaccess.com/UserProfile/LogOn"
SPORT_COURT_URL = "https://avalonaccess.com/Information/Information/AmenityReservation?amenityKey=dd5c4252-e044-4012-a1e3-ec2e1a8cdddf"


def build_driver(headless: bool = False) -> webdriver.Chrome:
    options = Options()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1400,900")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    driver.execute_script(
        "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
    )
    return driver


def find_field(driver, wait, *selectors):
    """Try multiple selectors in order, return the first match."""
    for by, value in selectors:
        try:
            el = wait.until(EC.presence_of_element_located((by, value)))
            return el
        except Exception:
            pass
    # Dump all inputs to help debug
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(driver.page_source, "html.parser")
    inputs = [(i.get("id"), i.get("name"), i.get("type")) for i in soup.find_all("input")]
    raise RuntimeError(f"Could not find field with selectors {selectors}. Inputs on page: {inputs}")


def login(driver: webdriver.Chrome, email: str, password: str) -> None:
    print("[1/5] Logging in...")
    driver.get(LOGIN_URL)
    wait = WebDriverWait(driver, 20)
    time.sleep(1)  # let page fully render

    # Email/username field
    email_field = find_field(driver, wait,
        (By.ID, "UserName"),
        (By.NAME, "UserName"),
        (By.CSS_SELECTOR, "input[type='email']"),
        (By.CSS_SELECTOR, "input[type='text']"),
        (By.XPATH, "//input[@placeholder and contains(translate(@placeholder,'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'email')]"),
        (By.XPATH, "//input[@placeholder and contains(translate(@placeholder,'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'user')]"),
    )
    email_field.clear()
    email_field.send_keys(email)
    print(f"    Email field found: id='{email_field.get_attribute('id')}' name='{email_field.get_attribute('name')}'")

    # Password field
    password_field = find_field(driver, wait,
        (By.CSS_SELECTOR, "input[type='password']"),
        (By.ID, "Password"),
        (By.NAME, "Password"),
        (By.NAME, "password"),
        (By.XPATH, "//input[@type='password']"),
    )
    password_field.clear()
    password_field.send_keys(password)
    print(f"    Password field found: id='{password_field.get_attribute('id')}' name='{password_field.get_attribute('name')}'")

    # Submit — use element_to_be_clickable and try JS click as fallback
    submit = None
    for by, value in [
        (By.CSS_SELECTOR, "input[type='submit']"),
        (By.CSS_SELECTOR, "button[type='submit']"),
        (By.XPATH, "//button[contains(translate(text(),'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'sign in')]"),
        (By.XPATH, "//button[contains(translate(text(),'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'log in')]"),
        (By.XPATH, "//input[@type='submit']"),
        (By.XPATH, "//button[@type='submit']"),
    ]:
        try:
            submit = WebDriverWait(driver, 5).until(EC.element_to_be_clickable((by, value)))
            print(f"    Submit button found: tag='{submit.tag_name}' value='{submit.get_attribute('value')}' text='{submit.text}'")
            break
        except Exception:
            continue

    if submit is None:
        soup = BeautifulSoup(driver.page_source, "html.parser")
        btns = [(b.get("type"), b.get("value"), b.text) for b in soup.find_all(["input", "button"])]
        raise RuntimeError(f"Could not find submit button. Buttons on page: {btns}")

    try:
        submit.click()
    except Exception:
        driver.execute_script("arguments[0].click();", submit)

    wait.until(EC.url_changes(LOGIN_URL))
    print(f"    Logged in. URL: {driver.current_url}")


def go_to_sport_court_booking(driver: webdriver.Chrome) -> None:
    print("[2/3] Navigating directly to Sport Court booking page...")
    driver.get(SPORT_COURT_URL)
    wait = WebDriverWait(driver, 20)
    wait.until(EC.presence_of_element_located(
        (By.XPATH, "//*[contains(text(),'Sport Court') or contains(text(),'RESERVE AN AMENITY')]")
    ))
    print(f"    Sport Court booking page loaded. URL: {driver.current_url}")


def normalize_time(t: str) -> str:
    """Normalize user-supplied time to match dropdown format, e.g. '12:00 PM' or '6:00 AM'."""
    t = t.strip()
    try:
        # Parse flexible input and reformat without leading zero on hour
        parsed = datetime.strptime(t, "%I:%M %p")
        return parsed.strftime("%-I:%M %p")   # e.g. "6:00 AM", "12:00 PM"
    except ValueError:
        pass
    try:
        parsed = datetime.strptime(t, "%H:%M")
        return parsed.strftime("%-I:%M %p")
    except ValueError:
        pass
    return t


def select_time_dropdown(driver, label_hint: str, target: str) -> None:
    """Find a time <select> near a label containing label_hint and select target value."""
    wait = WebDriverWait(driver, 10)

    # Try by label association first
    for xpath in [
        f"//label[contains(translate(text(),'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'{label_hint}')]"
        f"/following::select[1]",
        f"//select[contains(@name,'{label_hint}') or contains(@id,'{label_hint}')]",
    ]:
        try:
            el = driver.find_element(By.XPATH, xpath)
            sel = Select(el)
            options = [o.text.strip() for o in sel.options]
            print(f"    {label_hint} dropdown options: {options}")
            # Match target against options (case-insensitive, flexible spacing)
            matched = next(
                (o for o in options if o.lower().replace(" ", "") == target.lower().replace(" ", "")),
                None
            )
            if matched is None:
                # Broader partial match
                matched = next((o for o in options if target.lower() in o.lower()), None)
            if matched:
                sel.select_by_visible_text(matched)
                print(f"    Set {label_hint} time → '{matched}'")
                return
            else:
                print(f"    Warning: '{target}' not found in {label_hint} options: {options}")
                return
        except Exception:
            continue

    print(f"    Warning: Could not find {label_hint} time dropdown.")


def fill_booking_form(
    driver: webdriver.Chrome,
    date_str: str,
    start_time: str,
    end_time: str,
    num_people: int = 4,
    event_title: str = "",
) -> None:
    print(f"[4/5] Filling booking form — date: {date_str}, {start_time} → {end_time}, people: {num_people}")
    wait = WebDriverWait(driver, 20)
    time.sleep(2)

    print(f"    Form URL: {driver.current_url}")

    # --- Reservation Date ---
    # Format: M/D/YYYY  e.g. 5/17/2026
    dt = datetime.strptime(date_str, "%Y-%m-%d")
    date_display = f"{dt.month}/{dt.day}/{dt.year}"

    date_field = None
    for selector in [
        (By.XPATH, "//label[contains(text(),'date') or contains(text(),'Date')]/following::input[1]"),
        (By.CSS_SELECTOR, "input[id*='Date'], input[name*='Date']"),
        (By.CSS_SELECTOR, "input[id*='date'], input[name*='date']"),
        (By.CSS_SELECTOR, "input[type='date']"),
        (By.CSS_SELECTOR, "input[type='text']"),
    ]:
        try:
            date_field = driver.find_element(*selector)
            print(f"    Date field: id='{date_field.get_attribute('id')}' readonly='{date_field.get_attribute('readonly')}'")
            break
        except Exception:
            continue

    if date_field:
        # Field may be readonly (datepicker widget) — set via JS and fire change + input events
        driver.execute_script("""
            var el = arguments[0];
            var val = arguments[1];
            el.removeAttribute('readonly');
            el.removeAttribute('disabled');
            el.value = val;
            el.dispatchEvent(new Event('input', {bubbles: true}));
            el.dispatchEvent(new Event('change', {bubbles: true}));
        """, date_field, date_display)
        time.sleep(0.5)
        actual = date_field.get_attribute("value")
        print(f"    Date set to: '{actual}' (target: '{date_display}')")
    else:
        print("    Warning: Could not find date field.")

    time.sleep(0.5)

    # --- Reservation Time dropdowns ---
    start_norm = normalize_time(start_time)
    end_norm = normalize_time(end_time)
    print(f"    Normalized times — start: '{start_norm}', end: '{end_norm}'")

    # Find all <select> elements on the page and identify start/end by position or name
    all_selects = driver.find_elements(By.TAG_NAME, "select")
    time_selects = []
    for sel_el in all_selects:
        opts = [o.text.strip() for o in Select(sel_el).options if o.text.strip()]
        if opts and any("AM" in o or "PM" in o for o in opts):
            time_selects.append(sel_el)

    print(f"    Found {len(time_selects)} time dropdown(s).")

    if len(time_selects) >= 2:
        for idx, (sel_el, target) in enumerate(zip(time_selects[:2], [start_norm, end_norm])):
            sel = Select(sel_el)
            options = [o.text.strip() for o in sel.options]
            label = "start" if idx == 0 else "end"
            matched = next(
                (o for o in options if o.lower().replace(" ", "") == target.lower().replace(" ", "")),
                None
            )
            if matched is None:
                matched = next((o for o in options if target.lower() in o.lower()), None)
            if matched:
                sel.select_by_visible_text(matched)
                print(f"    {label} time set → '{matched}'")
            else:
                print(f"    Warning: '{target}' not in {label} options: {options}")
    elif len(time_selects) == 1:
        # Single combined dropdown (unlikely but handle it)
        select_time_dropdown(driver, "start", start_norm)
    else:
        # Fallback: try by name/id hints
        select_time_dropdown(driver, "start", start_norm)
        select_time_dropdown(driver, "end", end_norm)

    time.sleep(0.3)

    # --- Number of People ---
    people_field = None
    for selector in [
        (By.XPATH, "//label[contains(text(),'People') or contains(text(),'people')]/following::input[1]"),
        (By.CSS_SELECTOR, "input[id*='eople'], input[name*='eople']"),
        (By.CSS_SELECTOR, "input[id*='people'], input[name*='people'], input[id*='People'], input[name*='People']"),
    ]:
        try:
            people_field = driver.find_element(*selector)
            break
        except Exception:
            continue

    if people_field:
        driver.execute_script("arguments[0].value = '';", people_field)
        people_field.clear()
        people_field.send_keys(str(num_people))
        print(f"    Number of people set to: {num_people}")
    else:
        print("    Warning: Could not find 'Number of People' field.")

    # --- Event title (optional) ---
    if event_title:
        try:
            event_field = driver.find_element(
                By.XPATH,
                "//label[contains(text(),'Event')]/following::input[1]"
            )
            event_field.clear()
            event_field.send_keys(event_title[:100])
            print(f"    Event title set: '{event_title[:100]}'")
        except Exception:
            pass


def submit_booking(driver: webdriver.Chrome, dry_run: bool = False) -> None:
    if dry_run:
        print("\n[DRY RUN] Skipping submit. Inspect the browser window.")
        input("Press Enter to close...")
        return

    print("[5/5] Clicking 'Reserve' button...")

    reserve_btn = None
    for selector in [
        (By.XPATH, "//input[@value='Reserve']"),
        (By.XPATH, "//button[normalize-space()='Reserve']"),
        (By.XPATH, "//input[@type='submit'][not(@value='Cancel')]"),
        (By.XPATH, "//button[@type='submit'][not(contains(text(),'Cancel'))]"),
    ]:
        try:
            reserve_btn = driver.find_element(*selector)
            break
        except Exception:
            continue

    if reserve_btn is None:
        raise RuntimeError("Could not find the 'Reserve' submit button.")

    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", reserve_btn)
    time.sleep(0.5)
    print(f"    Clicking: '{reserve_btn.get_attribute('value') or reserve_btn.text}'")
    reserve_btn.click()

    time.sleep(3)
    print(f"    Final URL: {driver.current_url}")

    # Report any success/error messages
    soup = BeautifulSoup(driver.page_source, "html.parser")
    for keyword in ["success", "error", "alert", "confirm", "reservation"]:
        for el in soup.find_all(class_=lambda c: c and keyword in c.lower()):
            msg = el.get_text(strip=True)
            if msg:
                print(f"    [{keyword.upper()}] {msg[:300]}")
                break

    # Also check for page title change indicating success
    if "confirmation" in driver.title.lower() or "success" in driver.title.lower():
        print("\n    Booking confirmed!")
    elif "amenity" in driver.current_url.lower() or driver.current_url != LOGIN_URL:
        print("\n    Booking submitted. Check the Amenities page for confirmation.")


def main():
    parser = argparse.ArgumentParser(description="Auto-book the Sport Court on Avalon Access")
    parser.add_argument("--email", required=True)
    parser.add_argument("--password", required=True)
    parser.add_argument("--date", required=True, help="YYYY-MM-DD, e.g. 2026-05-17")
    parser.add_argument("--start", required=True, help="Start time e.g. '12:00 PM'")
    parser.add_argument("--end", required=True, help="End time e.g. '1:00 PM'")
    parser.add_argument("--people", type=int, default=4, help="Number of people (default: 4)")
    parser.add_argument("--event", default="", help="Optional event title (max 100 chars)")
    parser.add_argument("--headless", action="store_true", help="Run without browser UI")
    parser.add_argument("--dry-run", action="store_true", help="Fill form but don't submit")
    args = parser.parse_args()

    try:
        datetime.strptime(args.date, "%Y-%m-%d")
    except ValueError:
        print("Error: --date must be YYYY-MM-DD format")
        sys.exit(1)

    driver = build_driver(headless=args.headless)
    try:
        login(driver, args.email, args.password)
        go_to_sport_court_booking(driver)
        fill_booking_form(driver, args.date, args.start, args.end, args.people, args.event)
        submit_booking(driver, dry_run=args.dry_run)
        if not args.dry_run:
            print("\nDone!")
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
        if not args.headless:
            input("Press Enter to close browser...")
        sys.exit(1)
    finally:
        if args.dry_run:
            pass  # already closed in submit_booking
        else:
            driver.quit()


if __name__ == "__main__":
    main()
