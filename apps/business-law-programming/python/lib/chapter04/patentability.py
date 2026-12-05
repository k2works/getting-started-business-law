from dataclasses import dataclass
from datetime import date
from enum import Enum

from lib.chapter02.term import expiry_date

# 新規性喪失の例外: 公開した日から何年以内に出願すればよいか
GRACE_PERIOD_YEARS = 1


class RejectionReason(Enum):
    """拒絶の理由"""

    NOT_INDUSTRIAL = "産業上利用できない"
    NOT_NOVEL = "新規性がない"
    OBVIOUS = "進歩性がない"
    NOT_FIRST = "先願ではない"
    PUBLIC_ORDER = "公序良俗に反する"


@dataclass(frozen=True)
class PatentClaim:
    """特許出願の発明"""

    title: str
    filed_on: date
    industrially_applicable: bool = True
    disclosed_on: date | None = None
    disclosed_by_applicant: bool = False
    easily_made: bool = False
    earlier_application_exists: bool = False
    against_public_order: bool = False


def within_grace_period(
    disclosed_on: date, filed_on: date, years: int = GRACE_PERIOD_YEARS
) -> bool:
    """公開した日から years 年以内に出願したか。"""
    return filed_on <= expiry_date(disclosed_on, years)


def is_novel(claim: PatentClaim) -> bool:
    """出願の前に公開されていないか、公開が新規性喪失の例外に当たるか。

    前後は時刻で決まるが、日付しか持たないので、出願と同じ日の公開は前として扱う。
    """
    if claim.disclosed_on is None or claim.disclosed_on > claim.filed_on:
        return True
    return claim.disclosed_by_applicant and within_grace_period(
        claim.disclosed_on, claim.filed_on
    )


def assess_patentability(claim: PatentClaim) -> RejectionReason | None:
    """要件を順に調べ、最初に満たさない要件の拒絶の理由を返す。満たせば None。"""
    if not claim.industrially_applicable:
        return RejectionReason.NOT_INDUSTRIAL
    if not is_novel(claim):
        return RejectionReason.NOT_NOVEL
    if claim.easily_made:
        return RejectionReason.OBVIOUS
    if claim.earlier_application_exists:
        return RejectionReason.NOT_FIRST
    if claim.against_public_order:
        return RejectionReason.PUBLIC_ORDER
    return None
