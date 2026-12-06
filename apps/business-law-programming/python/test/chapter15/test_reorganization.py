from fractions import Fraction

import pytest

from lib.chapter15.reorganization import (
    POLICIES,
    Reorganization,
    ReorganizationKind,
    Side,
    Succession,
    has_appraisal_right,
    is_short_form,
    is_simplified,
    requires_creditor_protection,
    requires_shareholder_approval,
)

K = ReorganizationKind
A = Side.ACQUIRING
T = Side.TRANSFERRING


def deal(
    kind: ReorganizationKind,
    side: Side,
    amount: int,
    controller_votes: Fraction = Fraction(0),
    only_shares: bool = True,
) -> Reorganization:
    """基準（純資産額・総資産額）を 1,000 にした事業再編。"""
    return Reorganization(kind, side, amount, 1000, controller_votes, only_shares)


def test_合併と会社分割は包括承継で事業譲渡は個別の移転() -> None:
    assert POLICIES[K.MERGER].succession is Succession.UNIVERSAL
    assert POLICIES[K.COMPANY_SPLIT].succession is Succession.UNIVERSAL
    assert POLICIES[K.BUSINESS_TRANSFER].succession is Succession.INDIVIDUAL
    assert POLICIES[K.SHARE_EXCHANGE].succession is Succession.SHARES
    assert POLICIES[K.SHARE_TRANSFER].succession is Succession.SHARES


def test_対価が5分の1を超えなければ受ける側は簡易() -> None:
    assert is_simplified(deal(K.MERGER, A, 200)) is True
    assert is_simplified(deal(K.MERGER, A, 201)) is False


@pytest.mark.parametrize(
    ("kind", "side", "expected"),
    [
        (K.MERGER, T, False),
        (K.COMPANY_SPLIT, A, True),
        (K.COMPANY_SPLIT, T, True),
        (K.SHARE_EXCHANGE, A, True),
        (K.SHARE_EXCHANGE, T, False),
        (K.SHARE_TRANSFER, T, False),
        (K.BUSINESS_TRANSFER, A, True),
        (K.BUSINESS_TRANSFER, T, True),
    ],
)
def test_簡易にできる立場は手法ごとに決まる(
    kind: ReorganizationKind, side: Side, expected: bool
) -> None:
    assert is_simplified(deal(kind, side, 100)) is expected


def test_相手方が議決権の10分の9以上を持てば略式() -> None:
    nine_tenths = deal(K.MERGER, T, 900, controller_votes=Fraction(9, 10))
    below = deal(K.MERGER, T, 900, controller_votes=Fraction(899, 1000))
    assert is_short_form(nine_tenths) is True
    assert is_short_form(below) is False


def test_株式移転には相手方がなく略式にならない() -> None:
    transfer = deal(K.SHARE_TRANSFER, T, 900, controller_votes=Fraction(1))
    assert is_short_form(transfer) is False


@pytest.mark.parametrize(
    "kind",
    [K.MERGER, K.COMPANY_SPLIT, K.SHARE_EXCHANGE, K.BUSINESS_TRANSFER],
)
def test_相手方のある手法は略式にできる(kind: ReorganizationKind) -> None:
    short = deal(kind, T, 900, controller_votes=Fraction(9, 10))
    assert is_short_form(short) is True


def test_簡易か略式なら株主総会の承認が要らない() -> None:
    assert requires_shareholder_approval(deal(K.MERGER, A, 201)) is True
    assert requires_shareholder_approval(deal(K.MERGER, A, 200)) is False
    short = deal(K.MERGER, T, 900, controller_votes=Fraction(9, 10))
    assert requires_shareholder_approval(short) is False


def test_簡易なら反対株主の買取請求権はない() -> None:
    assert has_appraisal_right(deal(K.COMPANY_SPLIT, T, 200)) is False
    short = deal(K.MERGER, T, 900, controller_votes=Fraction(9, 10))
    assert has_appraisal_right(short) is True


@pytest.mark.parametrize(
    ("kind", "side", "only_shares", "expected"),
    [
        (K.MERGER, A, True, True),
        (K.MERGER, T, True, True),
        (K.COMPANY_SPLIT, T, True, True),
        (K.SHARE_EXCHANGE, A, True, False),
        (K.SHARE_EXCHANGE, A, False, True),
        (K.SHARE_EXCHANGE, T, False, False),
        (K.SHARE_TRANSFER, T, True, False),
        (K.BUSINESS_TRANSFER, T, False, False),
    ],
)
def test_債権者の異議の手続きの要否は方針の関数で決まる(
    kind: ReorganizationKind, side: Side, only_shares: bool, expected: bool
) -> None:
    target = deal(kind, side, 500, only_shares=only_shares)
    assert requires_creditor_protection(target) is expected
