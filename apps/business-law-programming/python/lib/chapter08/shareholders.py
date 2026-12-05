import csv
import sqlite3
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

SCHEMA = """
CREATE TABLE company (  -- 株式会社
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    issued_shares INTEGER NOT NULL,
    share_unit INTEGER NOT NULL
);
CREATE TABLE shareholder (  -- 株主
    id INTEGER PRIMARY KEY,
    code TEXT NOT NULL UNIQUE,
    kind TEXT NOT NULL
);
CREATE TABLE shareholding (  -- 株式の保有
    company_id INTEGER NOT NULL REFERENCES company (id),
    shareholder_id INTEGER NOT NULL REFERENCES shareholder (id),
    shares INTEGER NOT NULL,
    PRIMARY KEY (company_id, shareholder_id)
);
"""


def voting_rights(shares: int, unit: int = 1) -> int:
    """議決権の数。1 単元に 1 個で、1 単元に満たない株式には議決権がない。"""
    if shares < 0:
        raise ValueError("株式の数は 0 以上でなければならない")
    if unit < 1:
        raise ValueError("単元株式数は 1 以上でなければならない")
    return shares // unit


def connect() -> sqlite3.Connection:
    """メモリ上のデータベースを作り、外部キーの検査を有効にして、表を作る。"""
    connection = sqlite3.connect(":memory:")
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript(SCHEMA)
    return connection


def load_csv(connection: sqlite3.Connection, table: str, path: Path) -> None:
    """CSV の 1 行目を列の名前とし、2 行目からを表に入れる。空の値は NULL にする。"""
    with path.open(encoding="utf-8", newline="") as file:
        header, *records = csv.reader(file)
    columns = ", ".join(header)
    marks = ", ".join("?" for _ in header)
    sql = f"INSERT INTO {table} ({columns}) VALUES ({marks})"
    connection.executemany(sql, [[value or None for value in r] for r in records])


def load_sample(connection: sqlite3.Connection) -> None:
    """共通データ（会社・株主・株式の保有）を、参照される表から順に入れる。"""
    for table in ["company", "shareholder", "shareholding"]:
        load_csv(connection, table, DATA_DIR / f"{table}.csv")


def votes_by_shareholder(
    connection: sqlite3.Connection, company_id: int
) -> dict[int, int]:
    """会社の株主ごとの議決権の数（株主の番号 -> 議決権の数）。"""
    row = connection.execute(
        "SELECT share_unit FROM company WHERE id = ?", (company_id,)
    ).fetchone()
    if row is None:
        raise LookupError(f"会社 {company_id} はない")
    rows = connection.execute(
        "SELECT shareholder_id, shares FROM shareholding"
        " WHERE company_id = ? ORDER BY shareholder_id",
        (company_id,),
    ).fetchall()
    return {holder: voting_rights(shares, row[0]) for holder, shares in rows}
