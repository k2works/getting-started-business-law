from dataclasses import replace
from datetime import date

import pytest

from lib.chapter07.copyright_and_competition import (
    Creation,
    Credit,
    Information,
    UnfairCompetition,
    Work,
    all_of,
    any_of,
    copyright_expiry,
    is_shared_data,
    is_trade_secret,
    is_work_for_hire,
    negate,
)


def is_even(n: int) -> bool:
    return n % 2 == 0


def is_positive(n: int) -> bool:
    return n > 0


def test_条件の組み合わせ() -> None:
    assert all_of(is_even, is_positive)(4) is True
    assert all_of(is_even, is_positive)(-4) is False
    assert any_of(is_even, is_positive)(-4) is True
    assert any_of(is_even, is_positive)(-3) is False
    assert negate(is_even)(3) is True


RECIPE = Information(managed_as_secret=True, useful=True, publicly_known=False)


def test_営業秘密は3つの要件をすべて満たす情報() -> None:
    assert is_trade_secret(RECIPE) is True


def test_秘密として管理していなければ営業秘密ではない() -> None:
    info = Information(managed_as_secret=False, useful=True, publicly_known=False)
    assert is_trade_secret(info) is False


def test_知られている情報は営業秘密ではない() -> None:
    info = Information(managed_as_secret=True, useful=True, publicly_known=True)
    assert is_trade_secret(info) is False


def test_役に立たない情報は営業秘密ではない() -> None:
    info = Information(managed_as_secret=True, useful=False, publicly_known=False)
    assert is_trade_secret(info) is False


SENSOR_DATA = Information(
    managed_as_secret=False,
    useful=True,
    publicly_known=False,
    provided_to_specific_parties=True,
    accumulated_in_quantity=True,
    managed_electronically=True,
)


def test_限定提供データの要件は1つでも欠ければ当たらない() -> None:
    base = Information(managed_as_secret=False, useful=True, publicly_known=False)
    no_provision = replace(
        base, accumulated_in_quantity=True, managed_electronically=True
    )
    no_quantity = replace(
        base, provided_to_specific_parties=True, managed_electronically=True
    )
    no_management = replace(
        base, provided_to_specific_parties=True, accumulated_in_quantity=True
    )
    assert is_shared_data(no_provision) is False
    assert is_shared_data(no_quantity) is False
    assert is_shared_data(no_management) is False


def test_限定提供データは3つの要件をすべて満たすデータ() -> None:
    assert is_shared_data(SENSOR_DATA) is True


def test_相当量が蓄積されていなければ限定提供データではない() -> None:
    info = Information(False, True, False, True, False, True)
    assert is_shared_data(info) is False


def test_営業秘密に当たるデータは限定提供データから除く() -> None:
    info = Information(True, True, False, True, True, True)
    assert is_trade_secret(info) is True
    assert is_shared_data(info) is False


def test_実名の著作物は著作者の死後70年の年末まで() -> None:
    history = Work("社史", Credit.REAL_NAME, published_in=2020, author_died_in=2030)
    assert copyright_expiry(history) == date(2100, 12, 31)


def test_団体名義の著作物は公表後70年の年末まで() -> None:
    manual = Work("取扱説明書", Credit.ORGANIZATION, published_in=2025)
    assert copyright_expiry(manual) == date(2095, 12, 31)


def test_数え始める年が分からなければエラーになる() -> None:
    work = Work("社歌", Credit.REAL_NAME, published_in=2025)
    with pytest.raises(ValueError, match="社歌: 期間を数え始める年が分からない"):
        copyright_expiry(work)


def test_会社の発意で職務上作り会社の名義で公表すれば職務著作() -> None:
    assert is_work_for_hire(Creation(True, True, True)) is True


def test_契約で従業者を著作者と定めれば職務著作ではない() -> None:
    assert is_work_for_hire(Creation(True, True, True, True)) is False


def test_従業者の名義で公表すれば職務著作ではない() -> None:
    assert is_work_for_hire(Creation(True, True, False)) is False


def test_不正競争の類型ごとに要件が違う() -> None:
    assert UnfairCompetition.CONFUSION.reputation == "周知"
    assert UnfairCompetition.CONFUSION.confusion is True
    assert UnfairCompetition.FAMOUS_MARK.confusion is False
    assert UnfairCompetition.IMITATION.reputation is None
    assert UnfairCompetition.IMITATION.confusion is False
    assert UnfairCompetition.IMITATION.label == "商品形態模倣"
