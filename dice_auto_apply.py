import json
import os
import time
import random
from datetime import datetime

import schedule

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException, NoSuchElementException, ElementClickInterceptedException,
    StaleElementReferenceException, WebDriverException
)

CONFIG_PATH = "config.json"

# -----------------------------
# Helpers
# -----------------------------
def human_sleep(a=1.5, b=3.5):
    time.sleep(random.uniform(a, b))

def safe_sleep(min_s, max_s):
    time.sleep(random.uniform(min_s, max_s))

def wait_for_any(wait, *locators):
    """Return the first element that appears among the given locators."""
    last_err = None
    for by, value in locators:
        try:
            return wait.until(EC.presence_of_element_located((by, value)))
        except Exception as e:
            last_err = e
    if last_err:
        raise last_err

def click_when_clickable(wait, by, value):
    el = wait.until(EC.element_to_be_clickable((by, value)))
    el.click()
    return el

def text_contains_any(text, options):
    t = (text or "").strip().lower()
    return any(opt.lower() in t for opt in options)

def open_filter_group(driver, label_text):
    """Open a filter accordion/group by its label text."""
    try:
        btn = driver.find_element(By.XPATH, f"//button[contains(.,'{label_text}')]")
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", btn)
        human_sleep(0.6, 1.1)
        btn.click()
        human_sleep(0.5, 1.0)
        return True
    except Exception:
        try:
            alt = driver.find_element(By.XPATH, f"//span[contains(.,'{label_text}')]/ancestor::button")
            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", alt)
            human_sleep(0.6, 1.1)
            alt.click()
            human_sleep(0.5, 1.0)
            return True
        except Exception:
            return False

def select_filter_option(driver, option_texts):
    """Click a checkbox/option whose label matches one of option_texts."""
    for opt in option_texts:
        try:
            lbl = driver.find_element(By.XPATH, f"//label[contains(.,'{opt}')]")
            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", lbl)
            human_sleep(0.4, 0.9)
            lbl.click()
            human_sleep(0.5, 1.0)
            return True
        except Exception:
            continue
    return False

def click_apply_if_present(driver):
    """Apply/Done button if UI requires it."""
    try:
        apply_btn = driver.find_element(By.XPATH, "//button[contains(.,'Apply') or contains(.,'Done')]")
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", apply_btn)
        human_sleep(0.4, 0.9)
        apply_btn.click()
        print("✅ Filters applied")
        human_sleep(1.0, 1.6)
    except Exception:
        pass  # auto-applied

def load_config():
    if not os.path.exists(CONFIG_PATH):
        raise SystemExit(
            "❌ config.json not found. Create it next to this script.\n"
            "Example:\n"
            "{\n"
            '  "email": "your_email@example.com",\n'
            '  "password": "your_password_here",\n'
            '  "keyword": "React Developer",\n'
            '  "location": "Remote",\n'
            '  "job_type": "Contract",\n'
            '  "date_posted": "Today",\n'
            '  "max_applications": 30,\n'
            '  "min_delay_sec": 2.0,\n'
            '  "max_delay_sec": 5.0\n'
            "}\n"
        )
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    # Defaults
    cfg.setdefault("keyword", "React Developer")
    cfg.setdefault("location", "Remote")
    cfg.setdefault("job_type", "Contract")
    cfg.setdefault("date_posted", "Today")
    cfg.setdefault("max_applications", 30)
    cfg.setdefault("min_delay_sec", 2.0)
    cfg.setdefault("max_delay_sec", 5.0)
    return cfg

# -----------------------------
# Main bot logic (one run)
# -----------------------------
def run_bot():
    cfg = load_config()
    EMAIL            = cfg["email"]
    PASSWORD         = cfg["password"]
    SEARCH_KEYWORD   = cfg["keyword"]
    SEARCH_LOCATION  = cfg["location"]
    JOB_TYPE         = cfg["job_type"]          # "Contract"
    DATE_POSTED      = cfg["date_posted"]       # "Today"
    MAX_APPLICATIONS = int(cfg["max_applications"])
    MIN_DELAY        = float(cfg["min_delay_sec"])
    MAX_DELAY        = float(cfg["max_delay_sec"])

    if not EMAIL or not PASSWORD:
        print("❌ Please fill email/password in config.json")
        return

    random.seed()
    print(f"\n⏰ Run started at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | "
          f"Keyword: {SEARCH_KEYWORD} | Location: {SEARCH_LOCATION} | Max: {MAX_APPLICATIONS}")

    # Selenium Manager will fetch the right ChromeDriver
    options = webdriver.ChromeOptions()
    options.add_argument("--start-maximized")
    driver = webdriver.Chrome(options=options)
    wait = WebDriverWait(driver, 20)

    try:
        # -------------------------
        # Login
        # -------------------------
        driver.get("https://www.dice.com/dashboard/login")
        safe_sleep(MIN_DELAY, MAX_DELAY)

        email_input = wait_for_any(
            wait,
            (By.ID, "email"),
            (By.NAME, "email"),
            (By.CSS_SELECTOR, "input[type='email']"),
            (By.XPATH, "//input[@type='email']")
        )
        email_input.clear(); email_input.send_keys(EMAIL); safe_sleep(MIN_DELAY, MAX_DELAY)

        pwd_input = wait_for_any(
            wait,
            (By.ID, "password"),
            (By.NAME, "password"),
            (By.CSS_SELECTOR, "input[type='password']"),
            (By.XPATH, "//input[@type='password']")
        )
        pwd_input.clear(); pwd_input.send_keys(PASSWORD); safe_sleep(MIN_DELAY, MAX_DELAY)

        try:
            click_when_clickable(wait, By.XPATH, "//button[@type='submit']")
        except TimeoutException:
            click_when_clickable(wait, By.XPATH, "//button[contains(.,'Log In') or contains(.,'Sign in')]")
        print("✅ Login submitted...")
        safe_sleep(3.0, 5.0)

        # -------------------------
        # Go to search
        # -------------------------
        if "jobs" not in driver.current_url:
            driver.get("https://www.dice.com/jobs")
            safe_sleep(MIN_DELAY, MAX_DELAY)

        # Keyword
        try:
            keyword_input = wait_for_any(
                wait,
                (By.ID, "typeaheadInput"),
                (By.NAME, "q"),
                (By.CSS_SELECTOR, "input[aria-label='Search jobs']")
            )
            keyword_input.clear(); keyword_input.send_keys(SEARCH_KEYWORD)
            safe_sleep(MIN_DELAY, MAX_DELAY)
            keyword_input.send_keys(Keys.ENTER)
        except Exception:
            pass

        # Location
        try:
            location_input = wait_for_any(
                wait,
                (By.ID, "google-location-search"),
                (By.NAME, "location"),
                (By.CSS_SELECTOR, "input[aria-label='Location']")
            )
            location_input.clear(); location_input.send_keys(SEARCH_LOCATION)
            safe_sleep(MIN_DELAY, MAX_DELAY)
            location_input.send_keys(Keys.ENTER)
        except Exception:
            pass

        print(f"🔎 Searching: {SEARCH_KEYWORD} @ {SEARCH_LOCATION}")
        safe_sleep(3.0, 5.0)

        # -------------------------
        # Filters: Date Posted = Today, Employment Type = Contract
        # -------------------------
        if open_filter_group(driver, "Date Posted"):
            if select_filter_option(driver, [DATE_POSTED, "Past 24 hours", "Last 1 day", "Today Only"]):
                print(f"✅ Date Posted filter: {DATE_POSTED}")
                click_apply_if_present(driver)
            else:
                print("⚠️ Could not select Date Posted = Today")
        else:
            print("ℹ️ Could not open 'Date Posted' filter group")

        if open_filter_group(driver, "Employment Type"):
            if select_filter_option(driver, [JOB_TYPE, "Contract"]):
                print(f"✅ Employment Type filter: {JOB_TYPE}")
                click_apply_if_present(driver)
            else:
                print("⚠️ Could not select Employment Type = Contract")
        else:
            print("ℹ️ Could not open 'Employment Type' filter group")

        safe_sleep(2.0, 3.0)

        # -------------------------
        # Collect job links
        # -------------------------
        def collect_job_links():
            links = []
            try:
                candidates = driver.find_elements(By.CSS_SELECTOR, "a.card-title-link, a[data-cy='card-title-link']")
                for a in candidates:
                    href = a.get_attribute("href")
                    if href and "dice.com/job-detail" in href:
                        links.append(href)
            except Exception:
                pass
            if not links:
                all_as = driver.find_elements(By.CSS_SELECTOR, "a")
                for a in all_as:
                    href = a.get_attribute("href") or ""
                    if "dice.com/job-detail" in href:
                        links.append(href)
            return list(dict.fromkeys(links))  # dedupe

        job_links = collect_job_links()
        print(f"📄 Found {len(job_links)} job links")

        # -------------------------
        # Apply loop
        # -------------------------
        applied = 0
        visited = 0

        for link in job_links:
            if applied >= MAX_APPLICATIONS:
                print(f"🛑 Reached MAX_APPLICATIONS = {MAX_APPLICATIONS}")
                break

            visited += 1
            print(f"\n➡️  Opening job {visited}: {link}")
            try:
                driver.get(link)
                safe_sleep(2.5, 4.0)

                apply_button = None
                candidates = driver.find_elements(By.CSS_SELECTOR, "button[data-cy='applyButton']")
                if not candidates:
                    candidates = driver.find_elements(By.XPATH, "//button[contains(.,'Easy Apply') or contains(.,'Apply Now') or contains(.,'Apply')]")

                for btn in candidates:
                    try:
                        txt = (btn.text or "").strip()
                        if text_contains_any(txt, ["easy apply", "apply now", "apply"]):
                            apply_button = btn
                            break
                    except StaleElementReferenceException:
                        continue

                # external/company-site -> skip
                external_btns = driver.find_elements(By.XPATH, "//a[contains(.,'company site') or contains(.,'external') or contains(.,'Apply on')]")
                if external_btns and not apply_button:
                    print("↪️  External/company-site application — skipping.")
                    continue

                if not apply_button:
                    a_btns = driver.find_elements(By.XPATH, "//a[contains(.,'Easy Apply') or contains(.,'Apply Now') or contains(.,'Apply')]")
                    if a_btns:
                        apply_button = a_btns[0]

                if apply_button:
                    try:
                        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", apply_button)
                        human_sleep(0.6, 1.2)
                        apply_button.click()
                        safe_sleep(2.0, 3.0)

                        # Modal final submit (if appears)
                        try:
                            final_submit = WebDriverWait(driver, 8).until(EC.element_to_be_clickable((
                                By.XPATH, "//button[contains(.,'Submit') or contains(.,'Confirm') or contains(.,'Apply')]"
                            )))
                            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", final_submit)
                            human_sleep(0.6, 1.2)
                            final_submit.click()
                            safe_sleep(1.3, 2.2)
                        except TimeoutException:
                            pass

                        applied += 1
                        print(f"✅ Applied ({applied}/{MAX_APPLICATIONS})")
                        safe_sleep(4.0, 7.0)
                    except (ElementClickInterceptedException, TimeoutException, WebDriverException) as e:
                        print(f"⚠️ Could not click apply here: {e}. Skipping.")
                else:
                    print("⚠️ No suitable Apply button found — skipping.")

            except WebDriverException as e:
                print(f"❌ Error opening job: {e}. Skipping.")

        print(f"\n🎉 Done. Visited {visited} jobs, applied to {applied}.")
        safe_sleep(1.0, 1.5)

    except Exception as e:
        print(f"💥 Fatal error: {e}")

    finally:
        try:
            driver.quit()
        except Exception:
            pass

# -----------------------------
# Scheduler (IST)
# -----------------------------
# NOTE: schedule uses your computer's local time.
# If your Windows clock is set to IST (Asia/Kolkata), this runs at 22:30 IST.
def main():
    # Run immediately once (optional). Comment out if you only want scheduled run.
    # run_bot()

    schedule.every().day.at("22:30").do(run_bot)  # 10:30 PM
    print("✅ Scheduler started. Will run every day at 10:30 PM (local system time).")
    while True:
        schedule.run_pending()
        time.sleep(30)

if __name__ == "__main__":
    main()
