import sqlite3
from dataclasses import dataclass
from enum import Enum

from lib.chapter08.shareholders import DATA_DIR, SCHEMA, load_csv, load_sample
from lib.chapter10.organ_design import Organ, Violation

# 公開会社の発行可能株式総数の上限は発行済株式の総数の 4 倍（第 113 条 第 3 項）
AUTHORIZED_MULTIPLE = 4


class ShareFeature(Enum):
    """種類株式の内容"""

    DIVIDEND = "剰余金の配当"
    RESIDUAL = "残余財産の分配"
    VOTING = "議決権の制限"
    TRANSFER = "譲渡制限"
    PUT = "取得請求権"
    CALL = "取得条項"
    WHOLESALE_CALL = "全部取得条項"
    VETO = "拒否権"
    ELECTION = "役員の選任権"


@dataclass(frozen=True)
class ShareClassTerm:
    """種類株式の内容の定め"""

    feature: ShareFeature
    detail: str


@dataclass(frozen=True)
class ShareClass:
    """株式の種類"""

    name: str
    terms: tuple[ShareClassTerm, ...] = ()

    def __post_init__(self) -> None:
        features = [term.feature for term in self.terms]
        if len(features) != len(set(features)):
            raise ValueError(f"{self.name}に同じ内容の定めが 2 つある")

    @property
    def features(self) -> frozenset[ShareFeature]:
        return frozenset(term.feature for term in self.terms)


def class_violations(
    share_class: ShareClass, public: bool, nominating_committees: bool = False
) -> list[Violation]:
    """種類株式を発行できない定めの違反。"""
    if ShareFeature.ELECTION in share_class.features and (
        public or nominating_committees
    ):
        message = "公開会社と指名委員会等設置会社は役員の選任権の株式を発行できない"
        return [Violation("第 108 条 第 1 項", message)]
    return []


def issuing_body(public: bool, favorable: bool) -> Organ:
    """募集株式・募集新株予約権の募集事項を決める機関。"""
    if public and not favorable:
        return Organ.BOARD
    return Organ.SHAREHOLDERS_MEETING


def authorized_shares_violations(
    authorized: int, issued: int, public: bool
) -> list[Violation]:
    """定款を変えた後の発行可能株式総数の違反。"""
    if authorized < issued:
        return [Violation("第 113 条 第 2 項", "発行済株式の総数を下回る")]
    if public and authorized > issued * AUTHORIZED_MULTIPLE:
        return [Violation("第 113 条 第 3 項", "発行済株式の総数の 4 倍を超える")]
    return []


SHARE_CLASS_SCHEMA = """
CREATE TABLE share_class (  -- 株式の種類
    id INTEGER PRIMARY KEY,
    company_id INTEGER NOT NULL REFERENCES company (id),
    name TEXT NOT NULL,
    UNIQUE (company_id, name)
);
CREATE TABLE share_class_feature (  -- 種類株式の内容の定め
    share_class_id INTEGER NOT NULL REFERENCES share_class (id),
    feature TEXT NOT NULL CHECK (feature IN (
        '剰余金の配当', '残余財産の分配', '議決権の制限', '譲渡制限', '取得請求権',
        '取得条項', '全部取得条項', '拒否権', '役員の選任権'
    )),
    detail TEXT NOT NULL,
    PRIMARY KEY (share_class_id, feature)
);
"""


def connect_share_classes() -> sqlite3.Connection:
    """第 8 章の表に、株式の種類と内容の定めの表を足したデータベースを作る。"""
    connection = sqlite3.connect(":memory:")
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript(SCHEMA + SHARE_CLASS_SCHEMA)
    return connection


def load_share_class_sample(connection: sqlite3.Connection) -> None:
    """共通データ（第 8 章の表と、株式の種類・内容の定め）を入れる。"""
    load_sample(connection)
    for table in ["share_class", "share_class_feature"]:
        load_csv(connection, table, DATA_DIR / f"{table}.csv")


FIND_SHARE_CLASSES = """
SELECT share_class.name, share_class_feature.feature, share_class_feature.detail
FROM company
JOIN share_class ON share_class.company_id = company.id
LEFT JOIN share_class_feature
    ON share_class_feature.share_class_id = share_class.id
WHERE company.name = :company
ORDER BY share_class.id, share_class_feature.rowid
"""


def share_classes_of(connection: sqlite3.Connection, company: str) -> list[ShareClass]:
    """会社の株式の種類を、内容の定めとともに読み込む。"""
    terms: dict[str, list[ShareClassTerm]] = {}
    for name, feature, detail in connection.execute(
        FIND_SHARE_CLASSES, {"company": company}
    ):
        terms.setdefault(name, [])
        if feature is not None:
            terms[name].append(ShareClassTerm(ShareFeature(feature), detail))
    return [ShareClass(name, tuple(found)) for name, found in terms.items()]
