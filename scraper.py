import argparse
import re
import shutil
import time
from datetime import date, datetime, timedelta

from selenium import webdriver
from selenium.common.exceptions import StaleElementReferenceException, TimeoutException
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait

from db import init_db, is_done, log_scrape, upsert_prices

URL = "https://siskaperbapo.jatimprov.go.id/"


def rupiah_to_int(text):
    if text is None:
        return None
    digits = re.sub(r"[^0-9]", "", text)
    return int(digits) if digits else None


def make_driver(headless=True):
    options = webdriver.ChromeOptions()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--window-size=1600,1200")
    options.add_argument("--disable-gpu")
    options.add_argument("--disable-software-rasterizer")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--blink-settings=imagesEnabled=false")
    options.add_argument("--lang=id-ID")
    options.add_argument(
        "--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/152.0 Safari/537.36"
    )

    # Deteksi otomatis Chromium & ChromeDriver di Linux (Streamlit Cloud)
    chrome_bin = shutil.which("chromium") or shutil.which("chromium-browser")
    driver_bin = shutil.which("chromedriver")

    if chrome_bin:
        options.binary_location = chrome_bin

    if driver_bin:
        service = Service(executable_path=driver_bin)
        driver = webdriver.Chrome(service=service, options=options)
    else:
        driver = webdriver.Chrome(options=options)

    driver.set_page_load_timeout(60)
    return driver


def wait_page(driver):
    WebDriverWait(driver, 60).until(EC.presence_of_element_located((By.TAG_NAME, "body")))
    WebDriverWait(driver, 60).until(lambda d: len(d.find_elements(By.TAG_NAME, "select")) > 0)


def find_commodity_select(driver):
    selects = driver.find_elements(By.TAG_NAME, "select")
    best = None
    best_score = -1
    for el in selects:
        try:
            s = Select(el)
            texts = [o.text.strip() for o in s.options if o.text.strip()]
            score = sum(("/ kg" in t.lower()) or ("beras" in t.lower()) or ("bawang" in t.lower()) for t in texts)
            if len(texts) > 10:
                score += 5
            if score > best_score:
                best, best_score = el, score
        except Exception:
            pass
    if best is None:
        raise RuntimeError("Dropdown komoditas tidak ditemukan.")
    return best


def find_date_input(driver):
    candidates = driver.find_elements(By.CSS_SELECTOR, "input")
    for el in candidates:
        try:
            typ = (el.get_attribute("type") or "").lower()
            val = (el.get_attribute("value") or "").strip()
            if typ == "date" or re.fullmatch(r"\d{4}-\d{2}-\d{2}", val):
                return el
        except StaleElementReferenceException:
            continue
    raise RuntimeError("Input tanggal tidak ditemukan.")


def set_date(driver, target_date):
    el = find_date_input(driver)
    value = target_date.strftime("%Y-%m-%d")
    driver.execute_script(
        "arguments[0].removeAttribute('readonly'); arguments[0].value=arguments[1];"
        "arguments[0].dispatchEvent(new Event('input',{bubbles:true}));"
        "arguments[0].dispatchEvent(new Event('change',{bubbles:true}));",
        el,
        value,
    )


def click_refresh(driver):
    xpath = "//*[self::button or self::a or self::input][contains(translate(normalize-space(.),'REFSH','refsh'),'refresh') or contains(translate(@value,'REFSH','refsh'),'refresh')]"
    els = driver.find_elements(By.XPATH, xpath)
    if els:
        driver.execute_script("arguments[0].click();", els[0])
        return
    buttons = driver.find_elements(By.CSS_SELECTOR, "button, input[type='submit'], input[type='button']")
    if buttons:
        driver.execute_script("arguments[0].click();", buttons[0])
        return
    raise RuntimeError("Tombol Refresh tidak ditemukan.")


def get_commodities(driver):
    sel = Select(find_commodity_select(driver))
    result = []
    for opt in sel.options:
        text = opt.text.strip()
        value = opt.get_attribute("value")
        if text and value not in (None, "", "0"):
            result.append((value, text))
    if not result:
        for i, opt in enumerate(sel.options):
            text = opt.text.strip()
            if text and i > 0:
                result.append((str(i), text))
    return result


def select_commodity(driver, value, text):
    el = find_commodity_select(driver)
    sel = Select(el)
    try:
        sel.select_by_value(value)
    except Exception:
        try:
            sel.select_by_visible_text(text)
        except Exception:
            sel.select_by_index(int(value))
    driver.execute_script("arguments[0].dispatchEvent(new Event('change',{bubbles:true}));", el)


def extract_region_table(driver):
    tables = driver.find_elements(By.TAG_NAME, "table")
    best_rows = []
    best_score = -1
    for table in tables:
        try:
            rows = table.find_elements(By.CSS_SELECTOR, "tr")
            parsed = []
            score = 0
            for row in rows:
                cells = [c.text.strip() for c in row.find_elements(By.CSS_SELECTOR, "th,td")]
                if len(cells) < 2:
                    continue
                joined = " ".join(cells).lower()
                if "kabupaten" in joined or "kota " in joined or "harga" in joined:
                    score += 1
                region = cells[0].strip()
                price_text = cells[-1].strip()
                price = rupiah_to_int(price_text)
                if price is not None and (region.lower().startswith("kabupaten") or region.lower().startswith("kota")):
                    parsed.append((region, price))
            score += len(parsed) * 10
            if score > best_score:
                best_score, best_rows = score, parsed
        except StaleElementReferenceException:
            continue
    return best_rows


def scrape_one(driver, commodity_value, commodity_text, target_date, retries=3):
    for attempt in range(1, retries + 1):
        try:
            select_commodity(driver, commodity_value, commodity_text)
            set_date(driver, target_date)
            click_refresh(driver)

            # Memperpanjang durasi tunggu hingga 30 detik
            WebDriverWait(driver, 30).until(lambda d: len(extract_region_table(d)) >= 1)
            time.sleep(0.5)
            rows = extract_region_table(driver)
            if not rows:
                raise RuntimeError("Tabel kabupaten/kota kosong.")

            now = datetime.now().isoformat(timespec="seconds")
            dbrows = [
                (target_date.isoformat(), commodity_text, region, price, now)
                for region, price in rows
            ]
            upsert_prices(dbrows)

            log_scrape(target_date.isoformat(), commodity_text, "ok", f"{len(rows)} baris", now)
            return len(rows)
        except Exception as e:
            if attempt == retries:
                now = datetime.now().isoformat(timespec="seconds")
                log_scrape(target_date.isoformat(), commodity_text, "error", str(e)[:500], now)
                print(f"ERROR {target_date} | {commodity_text} | {e}")
                return 0
            time.sleep(1.5 * attempt)
            driver.refresh()
            wait_page(driver)
    return 0


def date_range(start, end):
    d = start
    while d <= end:
        yield d
        d += timedelta(days=1)


def run(start_date, end_date, headless=True, commodity_filter=None, resume=True, delay=0.2):
    init_db()
    driver = make_driver(headless=headless)
    total_downloaded = 0
    try:
        driver.get(URL)
        wait_page(driver)
        commodities = get_commodities(driver)
        if commodity_filter:
            needle = commodity_filter.lower()
            commodities = [x for x in commodities if needle in x[1].lower()]
            if not commodities:
                raise ValueError(f"Komoditas mengandung '{commodity_filter}' tidak ditemukan")

        print(f"Mengambil data: {len(commodities)} Komoditas | Periode: {start_date} s.d. {end_date}")
        for d in date_range(start_date, end_date):
            for value, text in commodities:
                if resume and is_done(d.isoformat(), text):
                    continue
                try:
                    n = scrape_one(driver, value, text, d)
                    total_downloaded += n
                    if n > 0:
                        print(f"OK {d} | {text} | {n} wilayah")
                except Exception as e:
                    print(f"ERROR {d} | {text} | {e}")
                time.sleep(delay)
    finally:
        driver.quit()
    return total_downloaded


def parse_date(s):
    if isinstance(s, date):
        return s
    return datetime.strptime(str(s), "%Y-%m-%d").date()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--start", default=date.today().isoformat())
    p.add_argument("--end", default=date.today().isoformat())
    p.add_argument("--commodity", default=None, help="Filter nama, contoh: Bawang Merah")
    p.add_argument("--headed", action="store_true", help="Tampilkan Chrome")
    p.add_argument("--no-resume", action="store_true")
    p.add_argument("--delay", type=float, default=0.2)
    args = p.parse_args()
    run(parse_date(args.start), parse_date(args.end), headless=not args.headed,
        commodity_filter=args.commodity, resume=not args.no_resume, delay=args.delay)
