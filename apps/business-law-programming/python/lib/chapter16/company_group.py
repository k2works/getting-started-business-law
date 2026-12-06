import sqlite3
from dataclasses import dataclass
from enum import Enum

from lib.chapter08.shareholders import DATA_DIR, load_csv
from lib.chapter09.resolution import MAJORITY
from lib.chapter10.organ_design import Violation


@dataclass(frozen=True)
class GroupCompany:
    """グループの会社"""

    code: str
    name: str
    parent: "GroupCompany | None" = None
    votes_held: int = 0  # 親が持つ議決権の数
    total_votes: int = 1

    def is_controlled(self) -> bool:
        """親が議決権の過半数を持つか。"""
        if self.parent is None:
            return False
        return MAJORITY.is_met(self.votes_held, self.total_votes)

    def is_wholly_owned(self) -> bool:
        """親がすべての議決権を持つか。"""
        return self.parent is not None and self.votes_held == self.total_votes


@dataclass(frozen=True)
class CompanyGroup:
    """企業グループ"""

    companies: tuple[GroupCompany, ...]

    def find(self, code: str) -> GroupCompany:
        for company in self.companies:
            if company.code == code:
                return company
        raise LookupError(f"グループに {code} はない")

    def subsidiaries(self, code: str) -> list[GroupCompany]:
        """子会社（子会社の子会社を含む）。"""
        top = self.find(code)
        found = []
        for company in self.companies:
            if company.parent is top and company.is_controlled():
                found.append(company)
                found.extend(self.subsidiaries(company.code))
        return found


class MemberLiability(Enum):
    """社員の責任"""

    UNLIMITED = "無限責任"
    LIMITED = "有限責任"


class MembershipCompanyKind(Enum):
    """持分会社の種類"""

    GENERAL = ("合名会社", frozenset({MemberLiability.UNLIMITED}))
    LIMITED = ("合資会社", frozenset(MemberLiability))
    LLC = ("合同会社", frozenset({MemberLiability.LIMITED}))

    def __init__(self, label: str, liabilities: frozenset[MemberLiability]) -> None:
        self.label = label
        self.liabilities = liabilities  # 社員の責任の組み合わせ


def member_violations(
    kind: MembershipCompanyKind, members: list[MemberLiability]
) -> list[Violation]:
    """持分会社の種類と、社員の責任の組み合わせの違反。"""
    if not members:
        raise ValueError("社員が 1 人もいない")
    if set(members) != kind.liabilities:
        names = "と".join(r.value for r in MemberLiability if r in kind.liabilities)
        message = f"{kind.label}の社員は{names}の社員でなければならない"
        return [Violation("第 576 条", message)]
    return []


def liability_cap(
    liability: MemberLiability, contribution: int, paid: int
) -> int | None:
    """会社の債務を弁済する責任の上限（無限責任は上限がない）。"""
    if paid > contribution:
        raise ValueError("払込み済みの額が出資の価額を超えている")
    if liability is MemberLiability.UNLIMITED:
        return None
    return contribution - paid


GROUP_SCHEMA = """
CREATE TABLE group_company (  -- グループの会社
    id INTEGER PRIMARY KEY,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    parent_id INTEGER REFERENCES group_company (id) CHECK (parent_id <> id),
    votes_held INTEGER NOT NULL,
    total_votes INTEGER NOT NULL CHECK (total_votes >= 1),
    CHECK (votes_held BETWEEN 0 AND total_votes)
);
"""


def connect_group() -> sqlite3.Connection:
    """グループの会社の表を持つデータベースを作る。"""
    connection = sqlite3.connect(":memory:")
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript(GROUP_SCHEMA)
    return connection


def load_group_sample(connection: sqlite3.Connection) -> None:
    """共通データ（企業グループ）を入れる。"""
    load_csv(connection, "group_company", DATA_DIR / "group_company.csv")


SUBSIDIARIES = """
WITH RECURSIVE subsidiary (id, code, depth, path) AS (
    SELECT id, code, 1, '/' || :code || '/' || code || '/' FROM group_company
    WHERE parent_id = (SELECT id FROM group_company WHERE code = :code)
        AND votes_held * 2 > total_votes
    UNION ALL
    SELECT child.id, child.code, subsidiary.depth + 1,
        subsidiary.path || child.code || '/'
    FROM group_company AS child
    JOIN subsidiary ON child.parent_id = subsidiary.id
    WHERE child.votes_held * 2 > child.total_votes
        AND instr(subsidiary.path, '/' || child.code || '/') = 0  -- 循環で止める
)
SELECT code, depth FROM subsidiary ORDER BY depth, code
"""


def subsidiaries_in_table(
    connection: sqlite3.Connection, code: str
) -> list[tuple[str, int]]:
    """表から、子会社（子会社の子会社を含む）と、親からの深さを求める。"""
    return connection.execute(SUBSIDIARIES, {"code": code}).fetchall()


FROM_ROOTS = """
WITH RECURSIVE tree (id, depth) AS (
    SELECT id, 0 FROM group_company WHERE parent_id IS NULL
    UNION ALL
    SELECT child.id, tree.depth + 1
    FROM group_company AS child JOIN tree ON child.parent_id = tree.id
)
SELECT group_company.id, code, name, parent_id, votes_held, total_votes
FROM tree JOIN group_company ON group_company.id = tree.id
ORDER BY tree.depth, group_company.id
"""


def load_group(connection: sqlite3.Connection) -> CompanyGroup:
    """表から、親を先に作りながら、企業グループを読み込む。"""
    built: dict[int, GroupCompany] = {}
    for key, code, name, parent_id, held, total in connection.execute(FROM_ROOTS):
        parent = None if parent_id is None else built[parent_id]
        built[key] = GroupCompany(code, name, parent, held, total)
    return CompanyGroup(tuple(built.values()))
