import sqlite3
from dataclasses import dataclass
from enum import Enum

from lib.chapter08.shareholders import DATA_DIR, SCHEMA, load_csv, load_sample

LARGE_CAPITAL = 500_000_000  # 資本金 5 億円以上
LARGE_LIABILITIES = 20_000_000_000  # 負債の合計 200 億円以上
BOARD_MIN = 3  # 取締役会を置く会社の取締役の数
AUDIT_BOARD_MIN = 3  # 監査役会を置く会社の監査役の数


class Organ(Enum):
    """機関"""

    SHAREHOLDERS_MEETING = "株主総会"
    DIRECTOR = "取締役"
    BOARD = "取締役会"
    AUDITOR = "監査役"
    AUDIT_BOARD = "監査役会"
    ACCOUNTING_AUDITOR = "会計監査人"
    ACCOUNTING_ADVISOR = "会計参与"
    AUDIT_COMMITTEE = "監査等委員会"
    NOMINATING_COMMITTEES = "指名委員会等"


COMMITTEES = frozenset({Organ.AUDIT_COMMITTEE, Organ.NOMINATING_COMMITTEES})


def is_large_company(
    capital: int,
    liabilities: int,
    large_capital: int = LARGE_CAPITAL,
    large_liabilities: int = LARGE_LIABILITIES,
) -> bool:
    """大会社か。最終事業年度の貸借対照表の資本金と負債の合計で決まる。"""
    return capital >= large_capital or liabilities >= large_liabilities


def required_organs(public: bool, large: bool) -> frozenset[Organ]:
    """監査役を置く会社（委員会型でない会社）が、少なくとも置く機関。"""
    organs = {Organ.SHAREHOLDERS_MEETING, Organ.DIRECTOR}
    if public:
        organs |= {Organ.BOARD, Organ.AUDITOR}
    if large:
        organs |= {Organ.AUDITOR, Organ.ACCOUNTING_AUDITOR}
    if public and large:
        organs |= {Organ.AUDIT_BOARD}
    return frozenset(organs)


@dataclass(frozen=True)
class Violation:
    """違反"""

    article: str
    message: str


@dataclass(frozen=True)
class CompanyProfile:
    """機関設計"""

    public: bool
    capital: int
    liabilities: int
    organs: frozenset[Organ]  # 株主総会と取締役のほかに置く機関
    directors: int = 1
    auditors: int = 0
    outside_auditors: int = 0

    def __post_init__(self) -> None:
        if min(self.directors, self.auditors, self.outside_auditors) < 0:
            raise ValueError("人数は 0 以上でなければならない")
        if self.outside_auditors > self.auditors:
            raise ValueError("社外監査役の数は監査役の数を超えられない")

    def is_large(self) -> bool:
        return is_large_company(self.capital, self.liabilities)

    def has(self, organ: Organ) -> bool:
        return organ in self.organs

    def has_committee(self) -> bool:
        return bool(self.organs & COMMITTEES)


def board_rules(p: CompanyProfile) -> list[Violation]:
    """取締役と取締役会の規則。"""
    if p.directors < 1:
        return [Violation("第 326 条 第 1 項", "取締役は 1 人以上置く")]
    if p.has(Organ.BOARD):
        if p.directors < BOARD_MIN:
            return [Violation("第 331 条 第 5 項", "取締役会の取締役は 3 人以上")]
        return []
    if p.public:
        return [Violation("第 327 条 第 1 項", "公開会社は取締役会を置く")]
    if p.has(Organ.AUDIT_BOARD) or p.has_committee():
        return [Violation("第 327 条 第 1 項", "監査役会や委員会には取締役会が要る")]
    return []


def auditor_rules(p: CompanyProfile) -> list[Violation]:
    """監査役と監査役会の規則。"""
    if p.has_committee():
        if p.has(Organ.AUDITOR) or p.has(Organ.AUDIT_BOARD):
            return [Violation("第 327 条 第 4 項", "委員会型の会社は監査役を置けない")]
        return []
    violations = []
    advisor_instead = not p.public and p.has(Organ.ACCOUNTING_ADVISOR)
    board_needs = p.has(Organ.BOARD) and not advisor_instead
    if (board_needs or p.has(Organ.ACCOUNTING_AUDITOR)) and not p.has(Organ.AUDITOR):
        violations.append(
            Violation(
                "第 327 条 第 2 項・第 3 項", "取締役会や会計監査人には監査役が要る"
            )
        )
    too_few = p.auditors < AUDIT_BOARD_MIN or p.outside_auditors * 2 < p.auditors
    if p.has(Organ.AUDIT_BOARD) and too_few:
        violations.append(
            Violation("第 335 条 第 3 項", "監査役会は 3 人以上で半数以上が社外")
        )
    return violations


def large_company_rules(p: CompanyProfile) -> list[Violation]:
    """大会社の規則。"""
    if not p.is_large():
        return []
    violations = []
    if not p.has(Organ.ACCOUNTING_AUDITOR):
        violations.append(Violation("第 328 条", "大会社は会計監査人を置く"))
    if p.public and not p.has_committee() and not p.has(Organ.AUDIT_BOARD):
        violations.append(
            Violation("第 328 条 第 1 項", "公開会社である大会社は監査役会を置く")
        )
    return violations


def committee_rules(p: CompanyProfile) -> list[Violation]:
    """委員会型の会社の規則。"""
    if p.organs >= COMMITTEES:
        return [Violation("第 327 条 第 6 項", "2 つの委員会型は両方を置けない")]
    if p.has_committee() and not p.has(Organ.ACCOUNTING_AUDITOR):
        return [Violation("第 327 条 第 5 項", "委員会型の会社は会計監査人を置く")]
    return []


RULES = (board_rules, auditor_rules, large_company_rules, committee_rules)


def validate_organ_design(profile: CompanyProfile) -> list[Violation]:
    """機関設計の違反を、規則の順にすべて返す。違反がなければ空。"""
    return [violation for rule in RULES for violation in rule(profile)]


ORGAN_SCHEMA = """
CREATE TABLE company_profile (  -- 会社の分類
    company_id INTEGER PRIMARY KEY REFERENCES company (id),
    public INTEGER NOT NULL CHECK (public IN (0, 1)),
    capital INTEGER NOT NULL CHECK (capital >= 0),
    liabilities INTEGER NOT NULL CHECK (liabilities >= 0),
    directors INTEGER NOT NULL CHECK (directors >= 1),
    auditors INTEGER NOT NULL CHECK (auditors >= 0),
    outside_auditors INTEGER NOT NULL
        CHECK (outside_auditors BETWEEN 0 AND auditors)
);
CREATE TABLE organ (  -- 機関の設置
    company_id INTEGER NOT NULL REFERENCES company (id),
    name TEXT NOT NULL CHECK (name IN ('取締役会', '監査役', '監査役会',
        '会計監査人', '会計参与', '監査等委員会', '指名委員会等')),
    PRIMARY KEY (company_id, name)
);
"""


def connect_organs() -> sqlite3.Connection:
    """第 8 章の表に、会社の分類と機関の設置の表を足したデータベースを作る。"""
    connection = sqlite3.connect(":memory:")
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript(SCHEMA + ORGAN_SCHEMA)
    return connection


def load_organ_sample(connection: sqlite3.Connection) -> None:
    """共通データ（第 8 章の表と、会社の分類・機関の設置）を入れる。"""
    load_sample(connection)
    for table in ["company_profile", "organ"]:
        load_csv(connection, table, DATA_DIR / f"{table}.csv")


def profile_of(connection: sqlite3.Connection, company_id: int) -> CompanyProfile:
    """表から、会社の機関設計を読み込む。"""
    row = connection.execute(
        "SELECT public, capital, liabilities, directors, auditors, outside_auditors"
        " FROM company_profile WHERE company_id = ?",
        (company_id,),
    ).fetchone()
    if row is None:
        raise LookupError(f"会社 {company_id} はない")
    public, capital, liabilities, directors, auditors, outside = row
    names = connection.execute(
        "SELECT name FROM organ WHERE company_id = ?", (company_id,)
    ).fetchall()
    organs = frozenset(Organ(name) for (name,) in names)
    return CompanyProfile(
        bool(public), capital, liabilities, organs, directors, auditors, outside
    )
