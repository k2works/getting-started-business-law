import pytest

from lib.chapter03.rights import (
    CHALLENGE_RULES,
    RIGHT_PROFILES,
    Challenge,
    RightKind,
    challenges_for,
    kinds_where,
    who_can_challenge,
)


def test_権利の種類は名前の文字列から引ける() -> None:
    assert RightKind("特許権") is RightKind.PATENT


def test_書き間違えた種類はエラーになる() -> None:
    with pytest.raises(ValueError, match="'特許' is not a valid RightKind"):
        RightKind("特許")


def test_4つの権利すべてに特徴がある() -> None:
    assert set(RIGHT_PROFILES) == set(RightKind)


def test_実体審査がないのは実用新案権だけ() -> None:
    assert RIGHT_PROFILES[RightKind.UTILITY_MODEL].examined is False
    assert kinds_where("examined") == [
        RightKind.PATENT,
        RightKind.DESIGN,
        RightKind.TRADEMARK,
    ]


def test_出願公開があるのは特許と商標() -> None:
    assert kinds_where("laid_open") == [RightKind.PATENT, RightKind.TRADEMARK]


def test_過失の推定がないのは実用新案権() -> None:
    assert RightKind.UTILITY_MODEL not in kinds_where("negligence_presumed")
    assert len(kinds_where("negligence_presumed")) == 3


def test_当然対抗がないのは商標権() -> None:
    assert kinds_where("licence_survives_transfer") == [
        RightKind.PATENT,
        RightKind.UTILITY_MODEL,
        RightKind.DESIGN,
    ]


def test_特許異議は誰でも6月以内() -> None:
    rule = CHALLENGE_RULES[(RightKind.PATENT, Challenge.OPPOSITION)]
    assert rule.who == "何人も"
    assert rule.months == 6


def test_特許無効審判は利害関係人で期限がない() -> None:
    rule = CHALLENGE_RULES[(RightKind.PATENT, Challenge.INVALIDATION)]
    assert rule.who == "利害関係人"
    assert rule.months is None


def test_商標の異議は2月以内() -> None:
    assert CHALLENGE_RULES[(RightKind.TRADEMARK, Challenge.OPPOSITION)].months == 2


def test_実用新案と意匠の無効審判は誰でも請求できる() -> None:
    assert (
        who_can_challenge(RightKind.UTILITY_MODEL, Challenge.INVALIDATION) == "何人も"
    )
    assert who_can_challenge(RightKind.DESIGN, Challenge.INVALIDATION) == "何人も"


def test_ない制度を聞くとエラーになる() -> None:
    with pytest.raises(ValueError, match="意匠権には異議申立てがない"):
        who_can_challenge(RightKind.DESIGN, Challenge.OPPOSITION)


def test_争う制度は権利ごとに違う() -> None:
    assert challenges_for(RightKind.PATENT) == [
        Challenge.OPPOSITION,
        Challenge.INVALIDATION,
    ]
    assert challenges_for(RightKind.DESIGN) == [Challenge.INVALIDATION]
    assert challenges_for(RightKind.TRADEMARK) == list(Challenge)
