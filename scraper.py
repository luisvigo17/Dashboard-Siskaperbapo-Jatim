import argparse
import re
import time
from datetime import date, datetime, timedelta

import requests
from bs4 import BeautifulSoup

from db import init_db, is_done, log_scrape, upsert_prices

BASE_URL = "https://siskaperbapo.jatimprov.go.id/"
API_URL = "https://siskaperbapo.jatimprov.go.id/home2/getDataMap"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Referer": BASE_URL,
    "Accept": "application/json, text/javascript, */*; q=0.01",
    "X-Requested-With": "XMLHttpRequest",
}


def make_session():
    s = requests.Session()
    s.headers.update(HEADERS)
    return s


def get_commodities(session):
    """Mengambil daftar (id_komoditas, nama_komoditas) dari dropdown halaman utama."""
    resp = session.get(BASE_URL, timeout=30)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    best_opts = []
    best_score = -1

    for sel in soup.find_all("select"):
        opts = []
        score = 0
        for opt in sel.find_all("option"):
            val = (opt.get("value") or "").strip()
            txt = opt.get_text(strip=True)
            if txt and val not in ("", "0"):
                opts.append((val, txt))
                tl = txt.lower()
                if ("/ kg" in tl) or ("beras" in tl) or ("bawang" in tl):
                    score += 1
        if len(opts) > 10:
            score += 5
        if score > best_score:
            best_score = score
            best_opts = opts

    if not best_opts:
        raise RuntimeError("Daftar komoditas tidak ditemukan di halaman utama SISKAPERBAPO.")
    return best_opts


def scrape_one(session, commodity_value, commodity_text, target_date, retries=3):
    """Mengambil harga seluruh kabupaten/kota dari endpoint JSON getDataMap."""
    params = {
        "tanggal": target_date.isoformat(),
        "komoditas": str(commodity_value),
    }

    for attempt in range(1, retries + 1):
        try:
            resp = session.get(API_URL, params=params, timeout=30)
            resp.raise_for_status()
            payload = resp.json()

            data_map = payload.get("data") or {}
            rows = []
            for item in data_map.values():
                if not isinstance(item, dict):
                    continue
                region = (item.get("nama") or "").strip()
                price_raw = item.get("hrg")
                if not region or price_raw is None:
                    continue
                try:
                    price = int(round(float(price_raw)))
                except (ValueError, TypeError):
                    continue
                if price > 0:
                    rows.append((region, price))

            if not rows:
                raise RuntimeError("Data JSON kosong untuk tanggal/komoditas ini.")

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
            time.sleep(1.0 * attempt)

    return 0


def date_range(start, end):
    d = start
    while d <= end:
        yield d
        d += timedelta(days=1)


def run(start_date, end_date, headless=True, commodity_filter=None, resume=True, delay=0.15):
    init_db()
    session = make_session()
    total_downloaded = 0

    commodities = get_commodities(session)
    if commodity_filter:
        needle = commodity_filter.lower()
        commodities = [x for x in commodities if needle in x[1].lower()]
        if not commodities:
            raise ValueError(f"Komoditas mengandung '{commodity_filter}' tidak ditemukan")

    print(f"Mengambil data (API): {len(commodities)} Komoditas | Periode: {start_date} s.d. {end_date}")
    for d in date_range(start_date, end_date):
        for value, text in commodities:
            if resume and is_done(d.isoformat(), text):
                continue
            try:
                n = scrape_one(session, value, text, d)
                total_downloaded += n
                if n > 0:
                    print(f"OK {d} | {text} | {n} wilayah")
            except Exception as e:
                print(f"ERROR {d} | {text} | {e}")
            time.sleep(delay)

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
    p.add_argument("--headed", action="store_true", help="(Tidak dipakai pada mode API)")
    p.add_argument("--no-resume", action="store_true")
    p.add_argument("--delay", type=float, default=0.15)
    args = p.parse_args()
    run(
        parse_date(args.start),
        parse_date(args.end),
        headless=not args.headed,
        commodity_filter=args.commodity,
        resume=not args.no_resume,
        delay=args.delay,
    )
