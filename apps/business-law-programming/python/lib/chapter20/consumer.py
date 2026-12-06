import sqlite3
from dataclasses import dataclass
from datetime import date, timedelta
from enum import Enum

from lib.chapter08.shareholders import DATA_DIR, load_csv
from lib.chapter19.limitation import LimitationRule, limitation_deadline


class TransactionType(Enum):
    """特定商取引の類型"""

    DOOR_TO_DOOR = ("訪問販売", 8, "第 9 条")
    TELEMARKETING = ("電話勧誘販売", 8, "第 24 条")
    MULTILEVEL = ("連鎖販売取引", 20, "第 40 条")
    CONTINUOUS_SERVICE = ("特定継続的役務提供", 8, "第 48 条")
    BUSINESS_OPPORTUNITY = ("業務提供誘引販売取引", 20, "第 58 条")
    DOOR_TO_DOOR_PURCHASE = ("訪問購入", 8, "第 58 条の 14")
    MAIL_ORDER = ("通信販売", None, "第 15 条の 3")

    def __init__(self, label: str, cooling_off_days: int | None, article: str) -> None:
        self.label = label
        self.cooling_off_days = cooling_off_days  # None はクーリング・オフがない
        self.article = article


def cooling_off_deadline(kind: TransactionType, received_on: date) -> date:
    """クーリング・オフの通知を発することができる最後の日。
    法定の書面を受け取った日を 1 日目と数える。"""
    if kind.cooling_off_days is None:
        raise ValueError(f"{kind.label}にはクーリング・オフがない")
    return received_on + timedelta(days=kind.cooling_off_days - 1)


def can_cool_off(
    kind: TransactionType, received_on: date | None, sent_on: date
) -> bool:
    """sent_on に通知を発して、クーリング・オフできるか（届いた日は問わない）。
    法定の書面を受け取っていなければ、期間は始まっていない。"""
    if kind.cooling_off_days is None:
        return False
    if received_on is None:
        return True
    return sent_on <= cooling_off_deadline(kind, received_on)


MAIL_ORDER_RETURN_DAYS = 8  # 通信販売の返品（特約がないとき）


def can_return_goods(
    received_goods_on: date, notified_on: date, return_terms: bool = False
) -> bool:
    """通信販売の商品を、notified_on に届いた通知で返品できるか。
    広告に返品の特約があれば、特約に従う（ここではできないとする）。"""
    if return_terms:
        return False
    last = received_goods_on + timedelta(days=MAIL_ORDER_RETURN_DAYS - 1)
    return notified_on <= last


class ConsumerRemedy(Enum):
    """消費者の救済の期間"""

    RESCISSION = "消費者契約の取消し"
    PRODUCT_LIABILITY = "製造物責任の損害賠償"
    PRODUCT_LIABILITY_BODILY = "製造物責任の損害賠償（生命・身体の侵害）"


CONSUMER_RULES: dict[ConsumerRemedy, LimitationRule] = {
    ConsumerRemedy.RESCISSION: LimitationRule(
        "消費者契約の取消し", 1, 5, "消費者契約法 第 7 条"
    ),
    ConsumerRemedy.PRODUCT_LIABILITY: LimitationRule(
        "製造物責任", 3, 10, "製造物責任法 第 5 条"
    ),
    ConsumerRemedy.PRODUCT_LIABILITY_BODILY: LimitationRule(
        "製造物責任・生命", 5, 10, "製造物責任法 第 5 条 第 2 項"
    ),
}


@dataclass(frozen=True)
class ConsumerTransaction:
    """消費者との取引"""

    kind: TransactionType
    concluded_on: date
    document_received_on: date | None = None  # 法定の書面を受け取った日
    misrepresented: bool = False  # 重要事項について事実と違うことを告げられた
    known_on: date | None = None  # 誤認に気付いた日（追認できる時）


@dataclass(frozen=True)
class Remedy:
    """消費者が使える手段"""

    label: str
    article: str
    last_day: date | None  # None は期限がない


def remedies(transaction: ConsumerTransaction, today: date) -> list[Remedy]:
    """today の時点で、消費者が使える手段（規則ごとに判定して並べる）。"""
    found = []
    kind = transaction.kind
    received = transaction.document_received_on
    if can_cool_off(kind, received, today):
        last = None if received is None else cooling_off_deadline(kind, received)
        found.append(Remedy("クーリング・オフ", f"特定商取引法 {kind.article}", last))
    if transaction.misrepresented:
        rule = CONSUMER_RULES[ConsumerRemedy.RESCISSION]
        last = limitation_deadline(rule, transaction.concluded_on, transaction.known_on)
        if today <= last:
            found.append(Remedy(rule.label, rule.article, last))
    return found


class AntimonopolyConduct(Enum):
    """独占禁止法が禁じる行為の類型"""

    PRIVATE_MONOPOLIZATION = ("私的独占", "第 3 条")
    UNREASONABLE_RESTRAINT = ("不当な取引制限", "第 3 条")
    UNFAIR_TRADE_PRACTICES = ("不公正な取引方法", "第 19 条")

    def __init__(self, label: str, article: str) -> None:
        self.label = label
        self.article = article


CONSUMER_SCHEMA = f"""
CREATE TABLE consumer_transaction (  -- 消費者との取引
    id INTEGER PRIMARY KEY,
    kind TEXT NOT NULL
        CHECK (kind IN ({", ".join(f"'{t.label}'" for t in TransactionType)})),
    concluded_on TEXT NOT NULL,
    document_received_on TEXT,
    misrepresented INTEGER NOT NULL CHECK (misrepresented IN (0, 1)),
    known_on TEXT
);
"""


def connect_consumer() -> sqlite3.Connection:
    """消費者との取引の表を持つデータベースを作る。"""
    connection = sqlite3.connect(":memory:")
    connection.executescript(CONSUMER_SCHEMA)
    return connection


def load_consumer_sample(connection: sqlite3.Connection) -> None:
    """共通データ（消費者との取引）を入れる。"""
    path = DATA_DIR / "consumer_transaction.csv"
    load_csv(connection, "consumer_transaction", path)


def _day(text: str | None) -> date | None:
    return None if text is None else date.fromisoformat(text)


def consumer_remedies(
    connection: sqlite3.Connection, today: date
) -> list[tuple[int, str]]:
    """表の取引ごとに、today の時点で使える手段の名前を並べる。"""
    by_label = {kind.label: kind for kind in TransactionType}
    found: list[tuple[int, str]] = []
    for row in connection.execute("SELECT * FROM consumer_transaction ORDER BY id"):
        tx_id, kind, concluded, received, misrepresented, known = row
        transaction = ConsumerTransaction(
            by_label[kind],
            date.fromisoformat(concluded),
            _day(received),
            bool(misrepresented),
            _day(known),
        )
        found.extend((tx_id, r.label) for r in remedies(transaction, today))
    return found
