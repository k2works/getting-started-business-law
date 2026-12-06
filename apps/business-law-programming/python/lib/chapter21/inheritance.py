import sqlite3
from dataclasses import dataclass
from datetime import date
from enum import Enum
from fractions import Fraction

from lib.chapter08.shareholders import DATA_DIR, load_csv
from lib.chapter10.organ_design import Violation
from lib.chapter19.limitation import expiry_after_months


@dataclass(frozen=True)
class Person:
    """人"""

    code: str
    parents: tuple["Person", ...] = ()
    alive: bool = True
    renounced: bool = False  # 相続を放棄した


@dataclass(frozen=True)
class Marriage:
    """婚姻"""

    partner: Person
    other: Person


@dataclass(frozen=True)
class Family:
    """家族"""

    members: tuple[Person, ...]
    marriages: tuple[Marriage, ...] = ()

    def find(self, code: str) -> Person:
        for person in self.members:
            if person.code == code:
                return person
        raise LookupError(f"家族に {code} はいない")

    def children_of(self, person: Person) -> list[Person]:
        return [m for m in self.members if any(p is person for p in m.parents)]

    def siblings_of(self, person: Person) -> list[Person]:
        """父母の一方または両方が同じ人（自分を除く）。"""
        return [
            m
            for m in self.members
            if m is not person
            and any(p is q for p in m.parents for q in person.parents)
        ]

    def spouse_of(self, person: Person) -> Person | None:
        for marriage in self.marriages:
            if marriage.partner is person:
                return marriage.other
            if marriage.other is person:
                return marriage.partner
        return None


class HeirRank(Enum):
    """血族の相続人の順位"""

    CHILD = ("子", Fraction(1, 2))
    ASCENDANT = ("直系尊属", Fraction(2, 3))
    SIBLING = ("兄弟姉妹", Fraction(3, 4))

    def __init__(self, label: str, spouse_share: Fraction) -> None:
        self.label = label
        self.spouse_share = spouse_share  # ともに相続する配偶者の相続分


def _lines(
    family: Family, people: list[Person], generations: int | None = None
) -> dict[str, Fraction]:
    """people の系統ごとに等分した割合。相続する人のいない系統は数えない。"""
    lines = [found for p in people if (found := _line(family, p, generations))]
    return {code: part / len(lines) for line in lines for code, part in line.items()}


def _line(
    family: Family, person: Person, generations: int | None = None
) -> dict[str, Fraction]:
    """person の系統で相続する人と、系統の中の割合（合計 1）。いなければ空。
    亡くなっていれば、その子が代わりに受ける（generations 代まで）。"""
    if person.renounced:
        return {}
    if person.alive:
        return {person.code: Fraction(1)}
    if generations == 0:
        return {}
    deeper = None if generations is None else generations - 1
    return _lines(family, family.children_of(person), deeper)


def _ascendants(person: Person) -> list[Person]:
    """生きている直系尊属のうち、親等の近い人。"""
    level = list(person.parents)
    while level:
        alive = [p for p in level if p.alive and not p.renounced]
        if alive:
            return alive
        level = [g for p in level for g in p.parents]
    return []


def blood_heirs(
    family: Family, decedent: Person
) -> tuple[HeirRank | None, dict[str, Fraction]]:
    """血族の相続人の順位と、順位の中の割合（合計 1）。"""
    children = _lines(family, family.children_of(decedent))
    if children:
        return HeirRank.CHILD, children
    ascendants = _ascendants(decedent)
    if ascendants:
        return HeirRank.ASCENDANT, _lines(family, ascendants)
    siblings = _lines(family, family.siblings_of(decedent), 1)
    if siblings:
        return HeirRank.SIBLING, siblings
    return None, {}


def _spouse_heir(family: Family, decedent: Person) -> Person | None:
    spouse = family.spouse_of(decedent)
    if spouse is None or not spouse.alive or spouse.renounced:
        return None
    return spouse


def statutory_shares(family: Family, decedent: Person) -> dict[str, Fraction]:
    """法定相続分。配偶者は常に相続人になり、血族の順位で割合が変わる。"""
    rank, blood = blood_heirs(family, decedent)
    spouse = _spouse_heir(family, decedent)
    if spouse is None:
        return blood
    if rank is None:
        return {spouse.code: Fraction(1)}
    rest = 1 - rank.spouse_share
    return {
        spouse.code: rank.spouse_share,
        **{code: rest * part for code, part in blood.items()},
    }


RESERVED_RATIO = Fraction(1, 2)  # 遺留分の全体の割合
ASCENDANTS_ONLY_RATIO = Fraction(1, 3)  # 直系尊属だけが相続人のとき


def reserved_portions(family: Family, decedent: Person) -> dict[str, Fraction]:
    """遺留分。全体の割合に各自の法定相続分を掛ける。兄弟姉妹にはない。"""
    rank, blood = blood_heirs(family, decedent)
    shares = statutory_shares(family, decedent)
    only_ascendants = rank is HeirRank.ASCENDANT and shares.keys() == blood.keys()
    ratio = ASCENDANTS_ONLY_RATIO if only_ascendants else RESERVED_RATIO
    excluded = blood.keys() if rank is HeirRank.SIBLING else set()
    return {c: ratio * s for c, s in shares.items() if c not in excluded}


ACCEPTANCE_MONTHS = 3  # 熟慮期間


class Acceptance(Enum):
    """相続の承認と放棄"""

    SIMPLE = "単純承認"
    LIMITED = "限定承認"
    RENUNCIATION = "相続放棄"


def acceptance_deadline(known_on: date) -> date:
    """相続の開始を知った日から 3 か月の期間が満了する日。"""
    return expiry_after_months(known_on, ACCEPTANCE_MONTHS)


def acceptance_violations(
    choice: Acceptance,
    applicants: set[str],
    heirs: set[str],
    filed_on: date,
    known_on: date,
) -> list[Violation]:
    """家庭裁判所への申述の違反。"""
    found = []
    if filed_on > acceptance_deadline(known_on):
        message = "3 か月の期間を過ぎた（単純承認をしたとみなされる）"
        found.append(Violation("民法 第 915 条", message))
    if choice is Acceptance.LIMITED and applicants != heirs:
        message = "限定承認は、相続人の全員が共同でしなければならない"
        found.append(Violation("民法 第 923 条", message))
    return found


class InsolvencyAim(Enum):
    """倒産の手続きの目的"""

    LIQUIDATION = "清算型"
    REBUILDING = "再建型"


class Debtor(Enum):
    """手続きを使える債務者"""

    ANY = "個人と法人"
    STOCK_COMPANY = "株式会社だけ"


class InsolvencyProcedure(Enum):
    """法的整理の手続き"""

    BANKRUPTCY = ("破産", InsolvencyAim.LIQUIDATION, Debtor.ANY)
    SPECIAL_LIQUIDATION = ("特別清算", InsolvencyAim.LIQUIDATION, Debtor.STOCK_COMPANY)
    REHABILITATION = ("民事再生", InsolvencyAim.REBUILDING, Debtor.ANY)
    REORGANIZATION = ("会社更生", InsolvencyAim.REBUILDING, Debtor.STOCK_COMPANY)

    def __init__(self, label: str, aim: InsolvencyAim, debtor: Debtor) -> None:
        self.label = label
        self.aim = aim
        self.debtor = debtor


def classify_procedure(aim: InsolvencyAim, debtor: Debtor) -> InsolvencyProcedure:
    """目的と、使える債務者の 2 つの軸から、手続きを 1 つに決める。"""
    return _BY_AXES[(aim, debtor)]


_BY_AXES = {(p.aim, p.debtor): p for p in InsolvencyProcedure}


_F = Person("F", alive=False)  # 被相続人（創業者）
_S = Person("S")
_A = Person("A", (_F, _S))
_AS = Person("AS")
_B = Person("B", (_F, _S), alive=False)
_BS = Person("BS")
KAKU_FAMILY = Family(
    (_F, _S, _A, _AS, _B, _BS, Person("B1", (_B, _BS)), Person("B2", (_B, _BS))),
    (Marriage(_F, _S), Marriage(_A, _AS), Marriage(_B, _BS)),
)


FAMILY_SCHEMA = """
CREATE TABLE person (  -- 人
    id INTEGER PRIMARY KEY,
    code TEXT NOT NULL UNIQUE,
    alive INTEGER NOT NULL CHECK (alive IN (0, 1)),
    renounced INTEGER NOT NULL CHECK (renounced IN (0, 1))
);
CREATE TABLE parentage (  -- 親子
    child_id INTEGER NOT NULL REFERENCES person (id),
    parent_id INTEGER NOT NULL REFERENCES person (id),
    PRIMARY KEY (child_id, parent_id),
    CHECK (child_id <> parent_id)
);
CREATE TABLE marriage (  -- 婚姻
    id INTEGER PRIMARY KEY,
    partner_id INTEGER NOT NULL REFERENCES person (id),
    other_id INTEGER NOT NULL REFERENCES person (id),
    CHECK (partner_id <> other_id)
);
"""
FAMILY_TABLES = ("person", "parentage", "marriage")


def connect_family() -> sqlite3.Connection:
    """人・親子・婚姻の表を持つデータベースを作る。"""
    connection = sqlite3.connect(":memory:")
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript(FAMILY_SCHEMA)
    return connection


def load_family_sample(connection: sqlite3.Connection) -> None:
    """共通データ（創業者の家族）を入れる。"""
    for table in FAMILY_TABLES:
        load_csv(connection, table, DATA_DIR / f"{table}.csv")


def load_family(connection: sqlite3.Connection) -> Family:
    """表から家族を組み立てる。親を先に作る。"""
    rows = connection.execute("SELECT id, code, alive, renounced FROM person")
    raw = {pid: (code, bool(a), bool(r)) for pid, code, a, r in rows}
    parents: dict[int, list[int]] = {pid: [] for pid in raw}
    for child, parent in connection.execute(
        "SELECT child_id, parent_id FROM parentage ORDER BY child_id, parent_id"
    ):
        parents[child].append(parent)
    built: dict[int, Person] = {}

    def build(pid: int) -> Person:
        if pid not in built:
            code, alive, renounced = raw[pid]
            ups = tuple(build(p) for p in parents[pid])
            built[pid] = Person(code, ups, alive, renounced)
        return built[pid]

    members = tuple(build(pid) for pid in sorted(raw))
    marriages = tuple(
        Marriage(built[a], built[b])
        for a, b in connection.execute(
            "SELECT partner_id, other_id FROM marriage ORDER BY id"
        )
    )
    return Family(members, marriages)


DESCENDANTS = """
WITH RECURSIVE descendant (id, generation) AS (
    SELECT child_id, 1 FROM parentage
    WHERE parent_id = (SELECT id FROM person WHERE code = :code)
    UNION
    SELECT parentage.child_id, descendant.generation + 1
    FROM parentage JOIN descendant ON parentage.parent_id = descendant.id
)
SELECT person.code, descendant.generation
FROM descendant JOIN person ON person.id = descendant.id
ORDER BY descendant.generation, person.code
"""


def descendants_in_table(
    connection: sqlite3.Connection, code: str
) -> list[tuple[str, int]]:
    """表から、子孫と世代（子が 1、孫が 2）を求める。"""
    return connection.execute(DESCENDANTS, {"code": code}).fetchall()
