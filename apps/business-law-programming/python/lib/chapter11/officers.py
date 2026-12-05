import calendar
import sqlite3
from dataclasses import dataclass
from datetime import date
from enum import Enum
from itertools import combinations

from lib.chapter08.shareholders import DATA_DIR, SCHEMA, load_csv, load_sample
from lib.chapter10.organ_design import Violation

MAX_EXTENDED_YEARS = 10  # 公開会社でない会社が定款で伸ばせる任期の上限


class OfficerRole(Enum):
    """役員等の役割"""

    DIRECTOR = ("取締役", 2, True, True)
    AUDITOR = ("監査役", 4, False, True)
    ACCOUNTING_ADVISOR = ("会計参与", 2, True, True)
    ACCOUNTING_AUDITOR = ("会計監査人", 1, False, False)

    def __init__(
        self, label: str, years: int, can_shorten: bool, can_extend: bool
    ) -> None:
        self.label = label
        self.years = years  # 任期の年数
        self.can_shorten = can_shorten  # 定款や決議で短くできるか
        self.can_extend = can_extend  # 公開会社でなければ定款で伸ばせるか


def term_years(
    role: OfficerRole, public: bool = True, articles_years: int | None = None
) -> int:
    """任期の年数。定款で定めた年数（articles_years）が規則に合うかも確かめる。"""
    if articles_years is None or articles_years == role.years:
        return role.years
    if articles_years < 1:
        raise ValueError("任期は 1 年以上でなければならない")
    if articles_years < role.years:
        if not role.can_shorten:
            raise ValueError(f"{role.label}の任期は短くできない")
        return articles_years
    if public or not role.can_extend:
        raise ValueError(f"{role.label}の任期は伸ばせない")
    if articles_years > MAX_EXTENDED_YEARS:
        raise ValueError(f"任期は {MAX_EXTENDED_YEARS} 年までしか伸ばせない")
    return articles_years


def _month_end(year: int, month: int) -> date:
    return date(year, month, calendar.monthrange(year, month)[1])


def term_end(elected_on: date, years: int, fiscal_year_end_month: int = 3) -> date:
    """任期が終わる定時株主総会の、事業年度の末日。

    選任の日から years 年後の応当日（なければその月の末日）までに終わる事業年度の
    うち、最後のもの。任期は、この事業年度の定時株主総会が終わる時に終わる。
    """
    year = elected_on.year + years
    last_day = _month_end(year, elected_on.month).day
    limit = date(year, elected_on.month, min(elected_on.day, last_day))
    end = _month_end(limit.year, fiscal_year_end_month)
    if end > limit:
        end = _month_end(limit.year - 1, fiscal_year_end_month)
    return end


@dataclass(frozen=True)
class Appointment:
    """就任"""

    officer: str
    role: OfficerRole
    valid_from: date
    valid_to: date | None = None  # None は在任中

    def __post_init__(self) -> None:
        if self.valid_to is not None and self.valid_to <= self.valid_from:
            raise ValueError("終わりは始まりより後でなければならない")

    def is_active(self, day: date) -> bool:
        """始まりを含み、終わりを含まない。"""
        return self.valid_from <= day and (self.valid_to is None or day < self.valid_to)

    def overlaps(self, other: "Appointment") -> bool:
        ends_after = self.valid_to is None or other.valid_from < self.valid_to
        other_ends_after = other.valid_to is None or self.valid_from < other.valid_to
        return ends_after and other_ends_after


def active_on(appointments: list[Appointment], day: date) -> list[Appointment]:
    """ある日に在任している就任。"""
    return [a for a in appointments if a.is_active(day)]


INCOMPATIBLE = frozenset({OfficerRole.AUDITOR, OfficerRole.DIRECTOR})


def concurrent_violations(appointments: list[Appointment]) -> list[Violation]:
    """同じ人が、監査役と取締役の期間を重ねて持っていれば違反。"""
    return [
        Violation("第 335 条 第 2 項", f"{a.officer} は監査役と取締役を兼ねている")
        for a, b in combinations(appointments, 2)
        if a.officer == b.officer and {a.role, b.role} == INCOMPATIBLE and a.overlaps(b)
    ]


OFFICER_SCHEMA = """
CREATE TABLE officer (  -- 役員等
    id INTEGER PRIMARY KEY,
    code TEXT NOT NULL UNIQUE
);
CREATE TABLE appointment (  -- 就任
    id INTEGER PRIMARY KEY,
    company_id INTEGER NOT NULL REFERENCES company (id),
    officer_id INTEGER NOT NULL REFERENCES officer (id),
    role TEXT NOT NULL
        CHECK (role IN ('取締役', '監査役', '会計参与', '会計監査人')),
    valid_from TEXT NOT NULL,
    valid_to TEXT CHECK (valid_to IS NULL OR valid_from < valid_to)
);
"""


def connect_officers() -> sqlite3.Connection:
    """第 8 章の表に、役員等と就任の表を足したデータベースを作る。"""
    connection = sqlite3.connect(":memory:")
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript(SCHEMA + OFFICER_SCHEMA)
    return connection


def load_officer_sample(connection: sqlite3.Connection) -> None:
    """共通データ（第 8 章の表と、役員等・就任）を入れる。"""
    load_sample(connection)
    for table in ["officer", "appointment"]:
        load_csv(connection, table, DATA_DIR / f"{table}.csv")


OFFICERS_AS_OF = """
SELECT officer.code, appointment.role
FROM appointment
JOIN officer ON officer.id = appointment.officer_id
WHERE appointment.company_id = :company
  AND appointment.valid_from <= :day
  AND (appointment.valid_to IS NULL OR :day < appointment.valid_to)
ORDER BY officer.code
"""


def officers_as_of(
    connection: sqlite3.Connection, company_id: int, day: date
) -> list[tuple[str, str]]:
    """ある日の役員等（記号, 役割）を、有効期間の条件で問い合わせる。"""
    params = {"company": company_id, "day": day.isoformat()}
    return connection.execute(OFFICERS_AS_OF, params).fetchall()


CONFLICTS = """
SELECT officer.code, a.valid_from, b.valid_from
FROM appointment AS a
JOIN appointment AS b
  ON b.officer_id = a.officer_id AND b.company_id = a.company_id
JOIN officer ON officer.id = a.officer_id
WHERE a.role = '監査役' AND b.role = '取締役'
  AND a.valid_from < COALESCE(b.valid_to, '9999-12-31')
  AND b.valid_from < COALESCE(a.valid_to, '9999-12-31')
ORDER BY officer.code, a.valid_from
"""


def conflicting_appointments(
    connection: sqlite3.Connection,
) -> list[tuple[str, str, str]]:
    """監査役と取締役の期間が重なる組（記号, 監査役の始まり, 取締役の始まり）。"""
    return connection.execute(CONFLICTS).fetchall()
