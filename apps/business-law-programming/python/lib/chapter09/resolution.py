from dataclasses import dataclass
from enum import Enum
from fractions import Fraction

HOLDING_MONTHS = 6


@dataclass(frozen=True)
class Threshold:
    """割合の基準"""

    ratio: Fraction
    inclusive: bool  # True は「以上」、False は「を超える」

    def is_met(self, part: int, whole: int) -> bool:
        if whole <= 0:
            raise ValueError("全体は 1 以上でなければならない")
        share = Fraction(part, whole)
        return share >= self.ratio if self.inclusive else share > self.ratio


MAJORITY = Threshold(Fraction(1, 2), inclusive=False)  # 過半数
HALF_OR_MORE = Threshold(Fraction(1, 2), inclusive=True)  # 半数以上
TWO_THIRDS = Threshold(Fraction(2, 3), inclusive=True)  # 3 分の 2 以上


class ResolutionKind(Enum):
    """決議の種類"""

    ORDINARY = ("普通決議", MAJORITY, MAJORITY, None)
    SPECIAL = ("特別決議", MAJORITY, TWO_THIRDS, None)
    EXTRA_SPECIAL = ("特殊決議", None, TWO_THIRDS, HALF_OR_MORE)

    def __init__(
        self,
        label: str,
        quorum: Threshold | None,
        approval: Threshold,
        heads: Threshold | None,
    ) -> None:
        self.label = label
        self.quorum = quorum  # 出席した議決権 / 全体の議決権
        self.approval = approval  # 賛成の議決権 / 出席（特殊決議は全体）の議決権
        self.heads = heads  # 賛成した株主の数 / 議決権のある株主の数


@dataclass(frozen=True)
class Ballot:
    """議決権の行使"""

    votes: int
    present: bool
    in_favor: bool = False

    def __post_init__(self) -> None:
        if self.in_favor and not self.present:
            raise ValueError("欠席した株主は賛成できない")


def is_passed(kind: ResolutionKind, ballots: list[Ballot]) -> bool:
    """株主総会の決議が成立するか。"""
    total = sum(b.votes for b in ballots)
    if total == 0:
        raise ValueError("議決権のある株主がいない")
    favor = sum(b.votes for b in ballots if b.in_favor)
    if kind.heads is not None:
        voters = [b for b in ballots if b.votes > 0]
        heads = sum(1 for b in voters if b.in_favor)
        return kind.heads.is_met(heads, len(voters)) and kind.approval.is_met(
            favor, total
        )
    assert kind.quorum is not None
    present = sum(b.votes for b in ballots if b.present)
    return kind.quorum.is_met(present, total) and kind.approval.is_met(favor, present)


class Matter(Enum):
    """決議事項"""

    ELECT_DIRECTOR = "取締役の選任"
    DISMISS_DIRECTOR = "取締役の解任"
    DISMISS_AUDITOR = "監査役の解任"
    APPROVE_STATEMENTS = "計算書類の承認"
    AMEND_ARTICLES = "定款の変更"
    MERGER = "合併契約の承認"
    RESTRICT_TRANSFER = "株式の譲渡制限を設ける定款の変更"


RESOLUTION_FOR = {
    Matter.ELECT_DIRECTOR: ResolutionKind.ORDINARY,
    Matter.DISMISS_DIRECTOR: ResolutionKind.ORDINARY,
    Matter.DISMISS_AUDITOR: ResolutionKind.SPECIAL,
    Matter.APPROVE_STATEMENTS: ResolutionKind.ORDINARY,
    Matter.AMEND_ARTICLES: ResolutionKind.SPECIAL,
    Matter.MERGER: ResolutionKind.SPECIAL,
    Matter.RESTRICT_TRANSFER: ResolutionKind.EXTRA_SPECIAL,
}


class MinorityRight(Enum):
    """少数株主権"""

    CALL_MEETING = ("株主総会の招集の請求", Fraction(3, 100), None)
    PROPOSE_AGENDA = ("議題の提案", Fraction(1, 100), 300)

    def __init__(self, label: str, ratio: Fraction, votes: int | None) -> None:
        self.label = label
        self.ratio = ratio  # 全体の議決権に対する割合（以上）
        self.votes = votes  # 割合に代えて足りる議決権の数（以上）


def has_right(
    right: MinorityRight,
    votes: int,
    total: int,
    months_held: int,
    public: bool = True,
    holding_months: int = HOLDING_MONTHS,
) -> bool:
    """株主が少数株主権を使えるか。公開会社では、議決権を続けて持った月数も問う。"""
    if public and months_held < holding_months:
        return False
    if right.votes is not None and votes >= right.votes:
        return True
    return Threshold(right.ratio, inclusive=True).is_met(votes, total)
