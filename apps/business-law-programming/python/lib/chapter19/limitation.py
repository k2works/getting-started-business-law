import sqlite3
from calendar import monthrange
from dataclasses import dataclass
from datetime import date, timedelta
from enum import Enum

from lib.chapter02.term import expiry_date

DEMAND_MONTHS = 6  # 催告から時効の完成が猶予される月数


@dataclass(frozen=True)
class LimitationRule:
    """期間の制限の規則"""

    label: str
    subjective_years: int | None  # 知った時から
    objective_years: int | None  # 行使できる時（行為の時）から
    article: str


class LimitationKind(Enum):
    """期間の制限の種類"""

    GENERAL = "債権"
    BODILY_INJURY = "生命・身体の侵害の損害賠償（債務不履行）"
    TORT = "不法行為の損害賠償"
    TORT_BODILY_INJURY = "生命・身体を害する不法行為の損害賠償"
    RESCISSION = "取消権"
    FRAUDULENT_ACT = "詐害行為取消請求"
    NONCONFORMITY_NOTICE = "種類・品質の契約不適合の通知"


_K = LimitationKind
LIMITATION_RULES: dict[LimitationKind, LimitationRule] = {
    _K.GENERAL: LimitationRule("債権", 5, 10, "第 166 条 第 1 項"),
    _K.BODILY_INJURY: LimitationRule("生命・身体", 5, 20, "第 167 条"),
    _K.TORT: LimitationRule("不法行為", 3, 20, "第 724 条"),
    _K.TORT_BODILY_INJURY: LimitationRule("不法行為・生命", 5, 20, "第 724 条の 2"),
    _K.RESCISSION: LimitationRule("取消権", 5, 20, "第 126 条"),
    _K.FRAUDULENT_ACT: LimitationRule("詐害行為", 2, 10, "第 426 条"),
    _K.NONCONFORMITY_NOTICE: LimitationRule("不適合の通知", 1, None, "第 566 条"),
}


def limitation_deadline(
    rule: LimitationRule, exercisable_on: date, known_on: date | None = None
) -> date:
    """期間が満了する日。2 つの起算点から数えた満了日の、早いほう。"""
    candidates = []
    if rule.subjective_years is not None and known_on is not None:
        candidates.append(expiry_date(known_on, rule.subjective_years))
    if rule.objective_years is not None:
        candidates.append(expiry_date(exercisable_on, rule.objective_years))
    if not candidates:
        raise ValueError(f"{rule.label}の期間を数え始める日がない")
    return min(candidates)


def expiry_after_months(origin: date, months: int) -> date:
    """origin から months か月の期間が満了する日（初日は数えない）。"""
    first = origin + timedelta(days=1)
    total = first.month - 1 + months
    year, month = first.year + total // 12, total % 12 + 1
    last = monthrange(year, month)[1]
    if first.day > last:
        return date(year, month, last)
    return date(year, month, first.day) - timedelta(days=1)


@dataclass(frozen=True)
class Limitation:
    """時効の進行"""

    rule: LimitationRule
    exercisable_on: date
    known_on: date | None = None
    acknowledged_on: date | None = None  # 債務者が権利を承認した日（更新）
    demanded_on: date | None = None  # 債権者が催告した日（完成猶予）

    def deadline(self) -> date:
        """時効が完成する日（この日が過ぎると完成する）。"""
        end = limitation_deadline(self.rule, self.exercisable_on, self.known_on)
        events = [(self.acknowledged_on, True), (self.demanded_on, False)]
        for day, renews in sorted((d, r) for d, r in events if d is not None):
            if day > end:  # 完成した後の承認・催告は、何もしない
                continue
            if renews:
                end = limitation_deadline(self.rule, day, day)
            else:
                end = max(end, expiry_after_months(day, DEMAND_MONTHS))
        return end


def is_time_barred(limitation: Limitation, today: date) -> bool:
    """today の時点で、時効が完成しているか（援用は別に要る）。"""
    return today > limitation.deadline()


OUTSTANDING_CLAIMS = """
SELECT id, due_on FROM claim WHERE direction = '債権' ORDER BY id
"""


def barred_claims(connection: sqlite3.Connection, today: date) -> list[int]:
    """契約の債権のうち、today の時点で時効が完成しているもの。"""
    rule = LIMITATION_RULES[LimitationKind.GENERAL]
    barred = []
    for claim_id, due_on in connection.execute(OUTSTANDING_CLAIMS):
        due = date.fromisoformat(due_on)
        if is_time_barred(Limitation(rule, due, known_on=due), today):
            barred.append(claim_id)
    return barred
