from dataclasses import dataclass
from enum import Enum


class RightKind(Enum):
    """産業財産権の種類"""

    PATENT = "特許権"
    UTILITY_MODEL = "実用新案権"
    DESIGN = "意匠権"
    TRADEMARK = "商標権"


class Challenge(Enum):
    """権利を争う制度"""

    OPPOSITION = "異議申立て"
    INVALIDATION = "無効審判"
    NON_USE_CANCELLATION = "不使用取消審判"


@dataclass(frozen=True)
class RightProfile:
    """権利の特徴"""

    subject: str
    examined: bool
    laid_open: bool
    licence_survives_transfer: bool
    negligence_presumed: bool


@dataclass(frozen=True)
class ChallengeRule:
    """争う制度の決まり"""

    who: str
    months: int | None


RIGHT_PROFILES: dict[RightKind, RightProfile] = {
    RightKind.PATENT: RightProfile("発明", True, True, True, True),
    RightKind.UTILITY_MODEL: RightProfile("考案", False, False, True, False),
    RightKind.DESIGN: RightProfile("意匠", True, False, True, True),
    RightKind.TRADEMARK: RightProfile("商標", True, True, False, True),
}

CHALLENGE_RULES: dict[tuple[RightKind, Challenge], ChallengeRule] = {
    (RightKind.PATENT, Challenge.OPPOSITION): ChallengeRule("何人も", 6),
    (RightKind.PATENT, Challenge.INVALIDATION): ChallengeRule("利害関係人", None),
    (RightKind.UTILITY_MODEL, Challenge.INVALIDATION): ChallengeRule("何人も", None),
    (RightKind.DESIGN, Challenge.INVALIDATION): ChallengeRule("何人も", None),
    (RightKind.TRADEMARK, Challenge.OPPOSITION): ChallengeRule("何人も", 2),
    (RightKind.TRADEMARK, Challenge.INVALIDATION): ChallengeRule("利害関係人", None),
    (RightKind.TRADEMARK, Challenge.NON_USE_CANCELLATION): ChallengeRule(
        "何人も", None
    ),
}


def challenges_for(kind: RightKind) -> list[Challenge]:
    """その権利を争える制度を、列挙型の定義の順に返す。"""
    return [c for c in Challenge if (kind, c) in CHALLENGE_RULES]


def who_can_challenge(kind: RightKind, challenge: Challenge) -> str:
    """その制度を請求・申し立てできる人。制度がなければエラー。"""
    rule = CHALLENGE_RULES.get((kind, challenge))
    if rule is None:
        raise ValueError(f"{kind.value}には{challenge.value}がない")
    return rule.who


def kinds_where(attribute: str) -> list[RightKind]:
    """特徴（RightProfile の属性の名前）が True の権利を返す。"""
    return [k for k, p in RIGHT_PROFILES.items() if getattr(p, attribute) is True]
