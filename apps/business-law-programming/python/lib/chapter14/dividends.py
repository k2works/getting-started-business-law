import sqlite3
from dataclasses import dataclass, replace
from decimal import ROUND_UP, Decimal

from lib.chapter08.shareholders import DATA_DIR, SCHEMA, load_csv, load_sample
from lib.chapter10.organ_design import Violation

YEN = Decimal("1")
# 純資産額がこれを下回ると剰余金の配当ができない（第 458 条）
MIN_NET_ASSETS = Decimal("3000000")
# 配当で減る剰余金の 10 分の 1 を、準備金が資本金の 4 分の 1 になるまで積み立てる
RESERVE_RATE = Decimal("0.1")
RESERVE_CAP_DIVISOR = 4


@dataclass(frozen=True)
class BalanceSheet:
    """純資産の部"""

    capital: Decimal  # 資本金
    capital_reserve: Decimal  # 資本準備金
    other_capital_surplus: Decimal  # その他資本剰余金
    retained_reserve: Decimal  # 利益準備金
    other_retained_earnings: Decimal  # その他利益剰余金
    treasury_stock: Decimal = Decimal(0)  # 自己株式（帳簿価額）

    @property
    def reserves(self) -> Decimal:
        """準備金"""
        return self.capital_reserve + self.retained_reserve

    @property
    def surplus(self) -> Decimal:
        """剰余金"""
        return self.other_capital_surplus + self.other_retained_earnings

    @property
    def net_assets(self) -> Decimal:
        """純資産額"""
        return self.capital + self.reserves + self.surplus - self.treasury_stock


def distributable_amount(sheet: BalanceSheet) -> Decimal:
    """分配可能額（臨時計算書類・のれんなどの調整は扱わない）。"""
    return sheet.surplus - sheet.treasury_stock


def reserve_to_set_aside(sheet: BalanceSheet, dividend: Decimal) -> Decimal:
    """配当のときに積み立てる準備金の額（円未満は切り上げる）。"""
    tenth = (dividend * RESERVE_RATE).quantize(YEN, rounding=ROUND_UP)
    cap = (sheet.capital / RESERVE_CAP_DIVISOR).quantize(YEN, rounding=ROUND_UP)
    room = cap - sheet.reserves
    return max(Decimal(0), min(tenth, room))


def dividend_violations(sheet: BalanceSheet, dividend: Decimal) -> list[Violation]:
    """剰余金の配当の違反。"""
    if dividend <= 0:
        raise ValueError("配当の額は 0 より大きくなければならない")
    violations = []
    if sheet.net_assets < MIN_NET_ASSETS:
        violations.append(Violation("第 458 条", "純資産額が 300 万円を下回る"))
    if dividend > distributable_amount(sheet):
        violations.append(Violation("第 461 条 第 1 項", "分配可能額を超える"))
    return violations


def pay_dividend(sheet: BalanceSheet, dividend: Decimal) -> BalanceSheet:
    """その他利益剰余金から配当し、準備金を積み立てた後の純資産の部。"""
    violations = dividend_violations(sheet, dividend)
    if violations:
        raise ValueError(violations[0].message)
    reserve = reserve_to_set_aside(sheet, dividend)
    return replace(
        sheet,
        retained_reserve=sheet.retained_reserve + reserve,
        other_retained_earnings=sheet.other_retained_earnings - dividend - reserve,
    )


def capital_reduction_violations(
    sheet: BalanceSheet, amount: Decimal, objection_months: int
) -> list[Violation]:
    """資本金の額の減少の違反（債権者が異議を述べる期間を含む）。"""
    violations = []
    if amount > sheet.capital:
        violations.append(Violation("第 447 条 第 2 項", "資本金の額を超えて減らす"))
    if objection_months < 1:
        violations.append(Violation("第 449 条 第 2 項", "異議の期間が 1 か月より短い"))
    return violations


BALANCE_SHEET_SCHEMA = """
CREATE TABLE balance_sheet (  -- 純資産の部
    company_id INTEGER NOT NULL REFERENCES company (id),
    closing_date TEXT NOT NULL,
    capital INTEGER NOT NULL CHECK (capital >= 0),
    capital_reserve INTEGER NOT NULL CHECK (capital_reserve >= 0),
    other_capital_surplus INTEGER NOT NULL,
    retained_reserve INTEGER NOT NULL CHECK (retained_reserve >= 0),
    other_retained_earnings INTEGER NOT NULL,
    treasury_stock INTEGER NOT NULL CHECK (treasury_stock >= 0),
    PRIMARY KEY (company_id, closing_date)
);
"""


def connect_balance_sheets() -> sqlite3.Connection:
    """第 8 章の表に、純資産の部の表を足したデータベースを作る。"""
    connection = sqlite3.connect(":memory:")
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript(SCHEMA + BALANCE_SHEET_SCHEMA)
    return connection


def load_balance_sheet_sample(connection: sqlite3.Connection) -> None:
    """共通データ（第 8 章の表と、純資産の部）を入れる。"""
    load_sample(connection)
    load_csv(connection, "balance_sheet", DATA_DIR / "balance_sheet.csv")


def balance_sheet_on(
    connection: sqlite3.Connection, company_id: int, closing_date: str
) -> BalanceSheet:
    """表から、ある決算日の純資産の部を読み込む。"""
    row = connection.execute(
        "SELECT capital, capital_reserve, other_capital_surplus, retained_reserve,"
        " other_retained_earnings, treasury_stock FROM balance_sheet"
        " WHERE company_id = ? AND closing_date = ?",
        (company_id, closing_date),
    ).fetchone()
    if row is None:
        raise LookupError(f"会社 {company_id} の {closing_date} の決算はない")
    return BalanceSheet(*(Decimal(value) for value in row))
