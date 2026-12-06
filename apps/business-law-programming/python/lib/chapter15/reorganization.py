from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum
from fractions import Fraction

from lib.chapter09.resolution import Threshold

# 簡易: 対価や移す資産が基準の 5 分の 1 を超えなければ、株主総会の承認が要らない
SIMPLIFIED_LIMIT = Threshold(Fraction(1, 5), inclusive=False)
# 略式: 相手方が議決権の 10 分の 9 以上を持つ（特別支配会社）
SHORT_FORM = Threshold(Fraction(9, 10), inclusive=True)


class ReorganizationKind(Enum):
    """事業再編の手法"""

    MERGER = "合併"
    COMPANY_SPLIT = "会社分割"
    SHARE_EXCHANGE = "株式交換"
    SHARE_TRANSFER = "株式移転"
    BUSINESS_TRANSFER = "事業譲渡"


class Side(Enum):
    """当事者の立場"""

    ACQUIRING = "受ける側"
    TRANSFERRING = "出す側"


class Succession(Enum):
    """承継の方式"""

    UNIVERSAL = "包括承継"
    INDIVIDUAL = "個別の移転"
    SHARES = "株式の取得"


@dataclass(frozen=True)
class Reorganization:
    """事業再編"""

    kind: ReorganizationKind
    side: Side
    amount: int  # 受ける側は交付する対価の額、出す側は移す資産の帳簿価額
    base: int  # 受ける側は純資産額、出す側は総資産額
    controller_votes: Fraction = Fraction(0)  # 相手方が持つ自社の議決権の割合
    only_shares: bool = True  # 対価が株式だけか


def always(deal: Reorganization) -> bool:
    return True


def never(deal: Reorganization) -> bool:
    return False


def acquirer_pays_other_than_shares(deal: Reorganization) -> bool:
    return deal.side is Side.ACQUIRING and not deal.only_shares


@dataclass(frozen=True)
class ReorganizationPolicy:
    """再編の方針"""

    succession: Succession
    simplifiable: frozenset[Side]
    has_counterparty: bool
    creditor_protection: Callable[[Reorganization], bool]


K = ReorganizationKind
BOTH = frozenset(Side)

POLICIES: dict[ReorganizationKind, ReorganizationPolicy] = {
    K.MERGER: ReorganizationPolicy(
        Succession.UNIVERSAL, frozenset({Side.ACQUIRING}), True, always
    ),
    K.COMPANY_SPLIT: ReorganizationPolicy(Succession.UNIVERSAL, BOTH, True, always),
    K.SHARE_EXCHANGE: ReorganizationPolicy(
        Succession.SHARES,
        frozenset({Side.ACQUIRING}),
        True,
        acquirer_pays_other_than_shares,
    ),
    K.SHARE_TRANSFER: ReorganizationPolicy(
        Succession.SHARES, frozenset(), False, never
    ),
    K.BUSINESS_TRANSFER: ReorganizationPolicy(Succession.INDIVIDUAL, BOTH, True, never),
}


def is_simplified(deal: Reorganization) -> bool:
    """簡易の手続き（株主総会の承認が要らない）に当たるか。"""
    if deal.side not in POLICIES[deal.kind].simplifiable:
        return False
    return not SIMPLIFIED_LIMIT.is_met(deal.amount, deal.base)


def is_short_form(deal: Reorganization) -> bool:
    """略式の手続き（相手方が特別支配会社）に当たるか。"""
    if not POLICIES[deal.kind].has_counterparty:
        return False
    votes = deal.controller_votes
    return SHORT_FORM.is_met(votes.numerator, votes.denominator)


def requires_shareholder_approval(deal: Reorganization) -> bool:
    """株主総会の特別決議による承認が要るか。"""
    return not (is_simplified(deal) or is_short_form(deal))


def has_appraisal_right(deal: Reorganization) -> bool:
    """反対株主に株式買取請求権があるか。"""
    return not is_simplified(deal)


def requires_creditor_protection(deal: Reorganization) -> bool:
    """債権者の異議の手続きが要るか。"""
    return POLICIES[deal.kind].creditor_protection(deal)
