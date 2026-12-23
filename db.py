import sqlite3
from pathlib import Path
import pandas as pd

DB_PATH = Path(__file__).resolve().parent / "data" / "siskaperbapo.db"
DB_PATH.parent.mkdir(parents=True, exist_ok=True)


def connect():
    con = sqlite3.connect(DB_PATH, check_same_thread=False, timeout=30)
    con.execute("PRAGMA journal_mode=WAL;")
    con.execute("PRAGMA synchronous=NORMAL;")
    return con


def init_db():
    with connect() as con:
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS prices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tanggal TEXT NOT NULL,
                commodity TEXT NOT NULL,
                region TEXT NOT NULL,
                price INTEGER,
                scraped_at TEXT NOT NULL,
                UNIQUE(tanggal, commodity, region)
            )
            """
        )
        con.execute("CREATE INDEX IF NOT EXISTS idx_prices_date ON prices(tanggal)")
        con.execute("CREATE INDEX IF NOT EXISTS idx_prices_commodity ON prices(commodity)")
        con.execute("CREATE INDEX IF NOT EXISTS idx_prices_region ON prices(region)")
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS scrape_log (
                tanggal TEXT NOT NULL,
                commodity TEXT NOT NULL,
                status TEXT NOT NULL,
                message TEXT,
                scraped_at TEXT NOT NULL,
                UNIQUE(tanggal, commodity)
            )
            """
        )


def upsert_prices(rows):
    if not rows:
        return 0
    sql = """
    INSERT INTO prices(tanggal, commodity, region, price, scraped_at)
    VALUES (?, ?, ?, ?, ?)
    ON CONFLICT(tanggal, commodity, region)
    DO UPDATE SET price=excluded.price, scraped_at=excluded.scraped_at
    """
    with connect() as con:
        con.executemany(sql, rows)
    return len(rows)


def log_scrape(tanggal, commodity, status, message, scraped_at):
    with connect() as con:
        con.execute(
            """
            INSERT INTO scrape_log(tanggal, commodity, status, message, scraped_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(tanggal, commodity)
            DO UPDATE SET status=excluded.status, message=excluded.message,
                          scraped_at=excluded.scraped_at
            """,
            (tanggal, commodity, status, message, scraped_at),
        )


def is_done(tanggal, commodity):
    with connect() as con:
        row = con.execute(
            "SELECT status FROM scrape_log WHERE tanggal=? AND commodity=?",
            (tanggal, commodity),
        ).fetchone()
    return bool(row and row[0] == "ok")


def load_prices(start_date=None, end_date=None, commodity=None, region=None):
    where, params = [], []
    if start_date:
        where.append("tanggal >= ?")
        params.append(str(start_date))
    if end_date:
        where.append("tanggal <= ?")
        params.append(str(end_date))
    if commodity and commodity != "Semua":
        where.append("commodity = ?")
        params.append(commodity)
    if region and region != "Semua":
        where.append("region = ?")
        params.append(region)

    sql = "SELECT tanggal, commodity, region, price, scraped_at FROM prices"
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY tanggal, commodity, region"
    with connect() as con:
        df = pd.read_sql_query(sql, con, params=params)
    if not df.empty:
        df["tanggal"] = pd.to_datetime(df["tanggal"])
    return df


def dimensions():
    with connect() as con:
        commodities = [r[0] for r in con.execute("SELECT DISTINCT commodity FROM prices ORDER BY commodity")]
        regions = [r[0] for r in con.execute("SELECT DISTINCT region FROM prices ORDER BY region")]
        minmax = con.execute("SELECT MIN(tanggal), MAX(tanggal), COUNT(*) FROM prices").fetchone()
    return commodities, regions, minmax


init_db()