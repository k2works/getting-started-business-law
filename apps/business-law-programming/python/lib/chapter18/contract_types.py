import sqlite3
from calendar import monthrange
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from enum import Enum

from lib.chapter08.shareholders import DATA_DIR, load_csv
from lib.chapter10.organ_design import Violation


class Onerosity(Enum):
    """対価の有無"""

    ONEROUS = "有償"
    GRATUITOUS = "無償"


class ContractType(Enum):
    """典型契約（特約のない形で分類する）"""

    GIFT = ("贈与", Onerosity.GRATUITOUS, False, True)
    SALE = ("売買", Onerosity.ONEROUS, True, True)
    EXCHANGE = ("交換", Onerosity.ONEROUS, True, True)
    LOAN_FOR_CONSUMPTION = ("消費貸借", Onerosity.GRATUITOUS, False, False)
    LOAN_FOR_USE = ("使用貸借", Onerosity.GRATUITOUS, False, True)
    LEASE = ("賃貸借", Onerosity.ONEROUS, True, True)
    EMPLOYMENT = ("雇用", Onerosity.ONEROUS, True, True)
    WORK = ("請負", Onerosity.ONEROUS, True, True)
    MANDATE = ("委任", Onerosity.GRATUITOUS, False, True)
    DEPOSIT = ("寄託", Onerosity.GRATUITOUS, False, True)
    PARTNERSHIP = ("組合", Onerosity.ONEROUS, True, True)
    LIFE_ANNUITY = ("終身定期金", Onerosity.GRATUITOUS, False, True)
    SETTLEMENT = ("和解", Onerosity.ONEROUS, True, True)

    def __init__(
        self, label: str, onerosity: Onerosity, bilateral: bool, consensual: bool
    ) -> None:
        self.label = label
        self.onerosity = onerosity
        self.bilateral = bilateral  # 双務（両方が債務を負う）か片務か
        self.consensual = consensual  # 諾成（合意だけで成立する）か要物か


def by_axis[V](axis: Callable[[ContractType], V]) -> dict[V, list[ContractType]]:
    """分類の軸の値ごとに、典型契約を定義の順に分ける。"""
    groups: dict[V, list[ContractType]] = {}
    for contract_type in ContractType:
        groups.setdefault(axis(contract_type), []).append(contract_type)
    return groups


class ServiceDuty(Enum):
    """役務の契約で負う責任の対象"""

    COMPLETION = "仕事の完成（結果）"
    CARE = "善良な管理者の注意（過程）"


SERVICE_DUTIES = {
    ContractType.WORK: ServiceDuty.COMPLETION,
    ContractType.MANDATE: ServiceDuty.CARE,
}


class ClaimOrigin(Enum):
    """債権が生じた原因"""

    CONTRACT = "契約"
    MALICIOUS_TORT = "悪意による不法行為"
    BODILY_INJURY = "人の生命又は身体の侵害"


@dataclass(frozen=True)
class Claim:
    """金銭の債権"""

    creditor: str
    debtor: str
    amount: int
    due_on: date
    origin: ClaimOrigin = ClaimOrigin.CONTRACT


def can_set_off(active: Claim, passive: Claim, on: date) -> bool:
    """自働債権 active で、受働債権 passive と相殺できるか。"""
    mutual = active.creditor == passive.debtor and active.debtor == passive.creditor
    if not mutual or active.due_on > on:
        return False
    return passive.origin is ClaimOrigin.CONTRACT


class GuaranteeKind(Enum):
    """保証の種類"""

    ORDINARY = ("保証", True)
    JOINT = ("連帯保証", False)

    def __init__(self, label: str, has_defenses: bool) -> None:
        self.label = label
        self.has_defenses = has_defenses  # 催告の抗弁・検索の抗弁があるか


@dataclass(frozen=True)
class Guarantee:
    """保証"""

    kind: GuaranteeKind
    principal: Claim  # 主たる債務（債権者から見た債権）
    concluded_on: date
    in_writing: bool = True
    individual: bool = False  # 保証人が個人か
    revolving: bool = False  # 根保証（一定の範囲の不特定の債務の保証）か
    max_amount: int | None = None  # 極度額
    business_loan: bool = False  # 事業のための貸金等の債務を含むか
    notarized_on: date | None = None  # 保証意思を表示した公正証書の作成日


def _month_before(day: date) -> date:
    """前の月の同じ日（その日がなければ月末）。"""
    year, month = (day.year, day.month - 1) if day.month > 1 else (day.year - 1, 12)
    return date(year, month, min(day.day, monthrange(year, month)[1]))


def guarantee_violations(guarantee: Guarantee) -> list[Violation]:
    """保証が効力を生じない理由の一覧。"""
    found = []
    if not guarantee.in_writing:
        found.append(Violation("第 446 条 第 2 項", "書面でしていない"))
    if not guarantee.individual:
        return found
    if guarantee.revolving and guarantee.max_amount is None:
        found.append(Violation("第 465 条の 2 第 2 項", "極度額を定めていない"))
    if guarantee.business_loan:
        made = guarantee.notarized_on
        earliest = _month_before(guarantee.concluded_on)
        if made is None or not earliest <= made <= guarantee.concluded_on:
            found.append(Violation("第 465 条の 6", "1 か月以内の公正証書がない"))
    return found


def guarantor_liability(guarantee: Guarantee) -> int:
    """保証人が負う額。主たる債務の残高を超えず、極度額も超えない。"""
    balance = guarantee.principal.amount
    if guarantee.max_amount is None:
        return balance
    return min(balance, guarantee.max_amount)


CONTRACT_SCHEMA = f"""
CREATE TABLE counterparty (  -- 取引先
    id INTEGER PRIMARY KEY,
    code TEXT NOT NULL UNIQUE
);
CREATE TABLE contract (  -- 契約
    id INTEGER PRIMARY KEY,
    counterparty_id INTEGER NOT NULL REFERENCES counterparty (id),
    contract_type TEXT NOT NULL
        CHECK (contract_type IN ({", ".join(f"'{t.label}'" for t in ContractType)})),
    concluded_on TEXT NOT NULL
);
CREATE TABLE claim (  -- 債権と債務
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contract (id),
    direction TEXT NOT NULL CHECK (direction IN ('債権', '債務')),
    amount INTEGER NOT NULL CHECK (amount > 0),
    due_on TEXT NOT NULL
);
CREATE TABLE guarantee (  -- 保証
    id INTEGER PRIMARY KEY,
    claim_id INTEGER NOT NULL REFERENCES claim (id),
    guarantor TEXT NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ('保証', '連帯保証')),
    individual INTEGER NOT NULL CHECK (individual IN (0, 1)),
    revolving INTEGER NOT NULL CHECK (revolving IN (0, 1)),
    max_amount INTEGER,
    CHECK (NOT (individual = 1 AND revolving = 1 AND max_amount IS NULL))
);
"""
CONTRACT_TABLES = ("counterparty", "contract", "claim", "guarantee")


def connect_contracts() -> sqlite3.Connection:
    """取引先・契約・債権・保証の表を持つデータベースを作る。"""
    connection = sqlite3.connect(":memory:")
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript(CONTRACT_SCHEMA)
    return connection


def load_contract_sample(connection: sqlite3.Connection) -> None:
    """共通データ（契約と債権）を入れる。"""
    for table in CONTRACT_TABLES:
        load_csv(connection, table, DATA_DIR / f"{table}.csv")


GUARANTEES_PER_CLAIM = """
SELECT claim.id, claim.direction, COUNT(guarantee.id)
FROM claim LEFT JOIN guarantee ON guarantee.claim_id = claim.id
GROUP BY claim.id
ORDER BY claim.id
"""


def guarantees_per_claim(
    connection: sqlite3.Connection,
) -> list[tuple[int, str, int]]:
    """債権・債務ごとの保証の数（保証のない債権も 0 件として並べる）。"""
    return connection.execute(GUARANTEES_PER_CLAIM).fetchall()
