import sqlite3
from dataclasses import dataclass
from typing import Protocol

from lib.chapter08.shareholders import voting_rights
from lib.chapter09.resolution import Ballot


@dataclass(frozen=True)
class Holding:
    """株主の議決権"""

    shareholder: str
    votes: int


@dataclass(frozen=True)
class ShareholderRegister:
    """株主名簿"""

    company: str
    holdings: tuple[Holding, ...]

    def total_votes(self) -> int:
        return sum(h.votes for h in self.holdings)

    def ballots(self, present: set[str], in_favor: set[str]) -> list[Ballot]:
        unknown = sorted((present | in_favor) - {h.shareholder for h in self.holdings})
        if unknown:
            raise ValueError(f"名簿にない株主: {', '.join(unknown)}")
        return [
            Ballot(h.votes, h.shareholder in present, h.shareholder in in_favor)
            for h in self.holdings
        ]


class ShareholderRepository(Protocol):
    """株主名簿のリポジトリ"""

    def find(self, company: str) -> ShareholderRegister: ...


class InMemoryShareholderRepository(ShareholderRepository):
    """株主名簿のリポジトリ（メモリ）"""

    def __init__(self, registers: list[ShareholderRegister]) -> None:
        self._registers = {r.company: r for r in registers}

    def find(self, company: str) -> ShareholderRegister:
        if company not in self._registers:
            raise LookupError(f"会社 {company} はない")
        return self._registers[company]


FIND_HOLDINGS = """
SELECT shareholder.code, shareholding.shares, company.share_unit
FROM company
JOIN shareholding ON shareholding.company_id = company.id
JOIN shareholder ON shareholder.id = shareholding.shareholder_id
WHERE company.name = ?
ORDER BY shareholder.code
"""


class SqliteShareholderRepository(ShareholderRepository):
    """株主名簿のリポジトリ（SQLite）"""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection

    def find(self, company: str) -> ShareholderRegister:
        found = self._connection.execute(
            "SELECT id FROM company WHERE name = ?", (company,)
        ).fetchone()
        if found is None:
            raise LookupError(f"会社 {company} はない")
        rows = self._connection.execute(FIND_HOLDINGS, (company,)).fetchall()
        holdings = tuple(
            Holding(code, voting_rights(shares, unit)) for code, shares, unit in rows
        )
        return ShareholderRegister(company, holdings)


VOTES_BY_KIND = """
SELECT shareholder.kind, SUM(shareholding.shares / company.share_unit)
FROM shareholding
JOIN shareholder ON shareholder.id = shareholding.shareholder_id
JOIN company ON company.id = shareholding.company_id
WHERE shareholding.company_id = ?
GROUP BY shareholder.kind
ORDER BY shareholder.kind
"""


def votes_by_kind(connection: sqlite3.Connection, company_id: int) -> dict[str, int]:
    """株主の種類（個人・法人）ごとの議決権の合計を、SQL の集計で求める。"""
    return dict(connection.execute(VOTES_BY_KIND, (company_id,)).fetchall())
