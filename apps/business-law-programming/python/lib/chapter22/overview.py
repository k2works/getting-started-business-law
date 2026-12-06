import sqlite3
from dataclasses import dataclass
from enum import Enum

from lib.chapter08.shareholders import DATA_DIR, SCHEMA, load_csv
from lib.chapter10.organ_design import ORGAN_SCHEMA
from lib.chapter11.officers import OFFICER_SCHEMA
from lib.chapter13.share_classes import SHARE_CLASS_SCHEMA
from lib.chapter14.dividends import BALANCE_SHEET_SCHEMA
from lib.chapter16.company_group import GROUP_SCHEMA
from lib.chapter18.contract_types import CONTRACT_SCHEMA
from lib.chapter20.consumer import CONSUMER_SCHEMA
from lib.chapter21.inheritance import FAMILY_SCHEMA


class Point(Enum):
    """物品の引渡しの地点（運ばれる順）"""

    SELLER_PREMISES = "売主の施設で、引き取れる状態にした"
    ON_BOARD = "積地の港で、本船の船上に置いた"
    DESTINATION = "仕向地で、荷卸しの準備ができた"


class Party(Enum):
    """売買の当事者"""

    SELLER = "売主"
    BUYER = "買主"


class Incoterm(Enum):
    """インコタームズ 2020 の取引条件"""

    EXW = ("EXW（工場渡し）", Point.SELLER_PREMISES, False, False)
    FOB = ("FOB（本船渡し）", Point.ON_BOARD, False, False)
    CIF = ("CIF（運賃保険料込み）", Point.ON_BOARD, True, True)
    DAP = ("DAP（仕向地持込渡し）", Point.DESTINATION, True, False)

    def __init__(
        self,
        label: str,
        transfer: Point,
        seller_pays_freight: bool,
        seller_insures: bool,
    ) -> None:
        self.label = label
        self.transfer = transfer  # 危険が売主から買主に移る地点
        self.seller_pays_freight = seller_pays_freight  # 主な運送の費用
        self.seller_insures = seller_insures  # 運送中の保険


def risk_transfer_point(term: Incoterm) -> Point:
    """危険（物品の滅失・損傷の負担）が買主に移る地点。"""
    return term.transfer


def risk_bearer(term: Incoterm, passed: Point | None) -> Party:
    """物品が passed の地点を過ぎた後に滅失したとき、危険を負う当事者。
    passed が None なら、最初の地点の前（売主の手元）。"""
    order = list(Point)
    if passed is not None and order.index(passed) >= order.index(term.transfer):
        return Party.BUYER
    return Party.SELLER


@dataclass(frozen=True)
class Domain:
    """連載のドメイン"""

    label: str
    chapters: range
    tables: tuple[str, ...]


SERIES_DOMAINS = (
    Domain("知的財産権", range(1, 8), ()),
    Domain(
        "株式会社の機関",
        range(8, 12),
        (
            "company",
            "shareholder",
            "shareholding",
            "company_profile",
            "organ",
            "officer",
            "appointment",
        ),
    ),
    Domain(
        "設立・資金調達・事業再編",
        range(12, 17),
        ("share_class", "share_class_feature", "balance_sheet", "group_company"),
    ),
    Domain("契約", range(17, 20), ("counterparty", "contract", "claim", "guarantee")),
    Domain(
        "消費者保護・倒産・相続",
        range(20, 23),
        ("consumer_transaction", "person", "parentage", "marriage"),
    ),
)
ALL_SCHEMAS = (
    SCHEMA,
    ORGAN_SCHEMA,
    OFFICER_SCHEMA,
    SHARE_CLASS_SCHEMA,
    BALANCE_SHEET_SCHEMA,
    GROUP_SCHEMA,
    CONTRACT_SCHEMA,
    CONSUMER_SCHEMA,
    FAMILY_SCHEMA,
)
ALL_TABLES = tuple(table for domain in SERIES_DOMAINS for table in domain.tables)


def connect_all() -> sqlite3.Connection:
    """連載のすべての表を、1 つのデータベースに作る。"""
    connection = sqlite3.connect(":memory:")
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript("".join(ALL_SCHEMAS))
    return connection


def load_all_samples(connection: sqlite3.Connection) -> None:
    """共通データを、参照される表から順に（ドメインの順に）入れる。"""
    for table in ALL_TABLES:
        load_csv(connection, table, DATA_DIR / f"{table}.csv")


def row_counts(connection: sqlite3.Connection) -> list[tuple[str, int]]:
    """表ごとの行の数。"""
    return [
        (table, connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])
        for table in ALL_TABLES
    ]


def cross_domain_references(connection: sqlite3.Connection) -> list[tuple[str, str]]:
    """ドメインの境界をまたぐ外部キー（参照する表, 参照される表）。"""
    domain_of = {table: d.label for d in SERIES_DOMAINS for table in d.tables}
    found = []
    for table in ALL_TABLES:
        for row in connection.execute(f"PRAGMA foreign_key_list({table})"):
            if domain_of[row[2]] != domain_of[table]:
                found.append((table, row[2]))
    return found
