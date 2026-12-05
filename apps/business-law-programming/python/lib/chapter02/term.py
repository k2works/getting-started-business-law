from dataclasses import dataclass
from datetime import date, timedelta

# 存続期間を数え始める日（起算日）の種類
COUNTED_FROM = ("出願日", "登録日")


def expiry_date(origin: date, years: int) -> date:
    """起算日 origin から years 年の期間が満了する日。初日は数えず、暦で数える。"""
    first = origin + timedelta(days=1)
    try:
        anniversary = first.replace(year=first.year + years)
    except ValueError:
        return date(first.year + years, 2, 28)
    return anniversary - timedelta(days=1)


@dataclass(frozen=True)
class Filing:
    """出願"""

    filed_on: date
    registered_on: date

    def __post_init__(self) -> None:
        if self.registered_on < self.filed_on:
            raise ValueError("登録日が出願日より前になっている")


@dataclass(frozen=True)
class Term:
    """存続期間"""

    years: int
    counted_from: str
    renewable: bool

    def __post_init__(self) -> None:
        if self.years <= 0:
            raise ValueError(f"存続期間の年数は正の数: {self.years}")
        if self.counted_from not in COUNTED_FROM:
            raise ValueError(f"起算日の種類が違う: {self.counted_from}")

    def expiry(self, filing: Filing, renewals: int = 0) -> date:
        if renewals and not self.renewable:
            raise ValueError("更新できない権利")
        origin = filing.filed_on
        if self.counted_from == "登録日":
            origin = filing.registered_on
        return expiry_date(origin, self.years * (renewals + 1))


PATENT_TERM = Term(years=20, counted_from="出願日", renewable=False)
UTILITY_MODEL_TERM = Term(years=10, counted_from="出願日", renewable=False)
DESIGN_TERM = Term(years=25, counted_from="出願日", renewable=False)
TRADEMARK_TERM = Term(years=10, counted_from="登録日", renewable=True)


def term_for(kind: str) -> Term:
    """産業財産権の種類から、存続期間を返す。"""
    if kind == "特許権":
        return PATENT_TERM
    if kind == "実用新案権":
        return UTILITY_MODEL_TERM
    if kind == "意匠権":
        return DESIGN_TERM
    if kind == "商標権":
        return TRADEMARK_TERM
    raise ValueError(f"存続期間を扱わない権利: {kind}")


@dataclass(frozen=True)
class RegisteredRight:
    """登録された権利"""

    name: str
    kind: str
    filing: Filing
    term: Term

    def expiry(self, renewals: int = 0) -> date:
        return self.term.expiry(self.filing, renewals)
