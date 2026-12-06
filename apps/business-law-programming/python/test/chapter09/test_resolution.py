from fractions import Fraction

import pytest

from lib.chapter09.resolution import (
    MAJORITY,
    RESOLUTION_FOR,
    TWO_THIRDS,
    Ballot,
    Matter,
    MinorityRight,
    ResolutionKind,
    Threshold,
    has_right,
    is_passed,
)

ORDINARY = ResolutionKind.ORDINARY
SPECIAL = ResolutionKind.SPECIAL
EXTRA = ResolutionKind.EXTRA_SPECIAL


def test_過半数はちょうど半分を含まない() -> None:
    assert MAJORITY.is_met(501, 1000) is True
    assert MAJORITY.is_met(500, 1000) is False
    assert MAJORITY.is_met(1, 1) is True


def test_3分の2以上はちょうど3分の2を含む() -> None:
    assert TWO_THIRDS.is_met(2, 3) is True
    assert TWO_THIRDS.is_met(666, 1000) is False
    assert TWO_THIRDS.is_met(667, 1000) is True


def test_全体が0の割合は判定できない() -> None:
    with pytest.raises(ValueError, match="全体"):
        Threshold(Fraction(1, 2), inclusive=True).is_met(0, 0)


def test_欠席した株主は賛成できない() -> None:
    with pytest.raises(ValueError, match="欠席"):
        Ballot(votes=10, present=False, in_favor=True)


def test_出席が過半数で賛成が出席の過半数なら普通決議は成立する() -> None:
    ballots = [Ballot(300, True, True), Ballot(300, True), Ballot(400, False)]
    assert is_passed(ORDINARY, ballots) is False
    ballots = [Ballot(301, True, True), Ballot(299, True), Ballot(400, False)]
    assert is_passed(ORDINARY, ballots) is True


def test_出席がちょうど半分なら定足数に足りない() -> None:
    ballots = [Ballot(500, True, True), Ballot(500, False)]
    assert is_passed(ORDINARY, ballots) is False
    assert is_passed(SPECIAL, ballots) is False


def test_特別決議は出席の3分の2以上の賛成が要る() -> None:
    ballots = [Ballot(400, True, True), Ballot(200, True), Ballot(400, False)]
    assert is_passed(ORDINARY, ballots) is True
    assert is_passed(SPECIAL, ballots) is True
    ballots = [Ballot(399, True, True), Ballot(201, True), Ballot(400, False)]
    assert is_passed(SPECIAL, ballots) is False


def test_特殊決議は株主の頭数の半数以上と全体の3分の2以上の賛成が要る() -> None:
    ballots = [Ballot(700, True, True), Ballot(100, True), Ballot(200, True)]
    assert is_passed(EXTRA, ballots) is False
    ballots = [Ballot(400, True, True), Ballot(300, True, True), Ballot(300, False)]
    assert is_passed(EXTRA, ballots) is True
    ballots = [
        Ballot(400, True, True),
        Ballot(300, True, True),
        Ballot(150, False),
        Ballot(150, False),
    ]
    assert is_passed(EXTRA, ballots) is True
    ballots = [
        Ballot(400, True, True),
        Ballot(267, True, True),
        Ballot(333, False),
        Ballot(0, False),
        Ballot(0, False),
    ]
    assert is_passed(EXTRA, ballots) is True
    ballots = [
        Ballot(700, True, True),
        Ballot(1, True, True),
        Ballot(1, True, True),
        Ballot(149, False),
        Ballot(149, False),
    ]
    assert is_passed(EXTRA, ballots) is True


def test_特殊決議の賛成は欠席を含む全体の議決権で割る() -> None:
    ballots = [Ballot(600, True, True), Ballot(100, True, True), Ballot(300, False)]
    assert is_passed(SPECIAL, ballots) is True
    ballots = [Ballot(660, True, True), Ballot(1, True, True), Ballot(339, False)]
    assert is_passed(EXTRA, ballots) is False


def test_議決権のある株主がいなければ判定できない() -> None:
    with pytest.raises(ValueError, match="議決権"):
        is_passed(ORDINARY, [Ballot(0, True, True)])
    assert is_passed(ORDINARY, [Ballot(1, True, True)]) is True


def test_決議事項から決議の種類を引く() -> None:
    assert RESOLUTION_FOR[Matter.ELECT_DIRECTOR] is ORDINARY
    assert RESOLUTION_FOR[Matter.DISMISS_DIRECTOR] is ORDINARY
    assert RESOLUTION_FOR[Matter.DISMISS_AUDITOR] is SPECIAL
    assert RESOLUTION_FOR[Matter.AMEND_ARTICLES] is SPECIAL
    assert RESOLUTION_FOR[Matter.RESTRICT_TRANSFER] is EXTRA
    assert set(RESOLUTION_FOR) == set(Matter)


def test_招集の請求は議決権の3パーセント以上を6か月持つ株主() -> None:
    right = MinorityRight.CALL_MEETING
    assert has_right(right, votes=30, total=1000, months_held=6) is True
    assert has_right(right, votes=29, total=1000, months_held=6) is False
    assert has_right(right, votes=30, total=1000, months_held=5) is False
    assert has_right(right, votes=300, total=10100, months_held=6) is False


def test_公開会社でなければ保有の期間を問わない() -> None:
    right = MinorityRight.CALL_MEETING
    assert has_right(right, 30, 1000, months_held=0, public=False) is True


def test_議題の提案は1パーセント以上か300個以上() -> None:
    right = MinorityRight.PROPOSE_AGENDA
    assert has_right(right, votes=10, total=1000, months_held=6) is True
    assert has_right(right, votes=9, total=1000, months_held=6) is False
    assert has_right(right, votes=300, total=100000, months_held=6) is True
    assert has_right(right, votes=299, total=100000, months_held=6) is False
    assert has_right(right, votes=100, total=10100, months_held=6) is False


def test_全体の議決権が0なら少数株主権は判定できない() -> None:
    with pytest.raises(ValueError, match="全体"):
        has_right(MinorityRight.CALL_MEETING, 0, 0, months_held=6)
