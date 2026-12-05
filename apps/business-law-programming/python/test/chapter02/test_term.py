import dataclasses
from datetime import date

import pytest

from lib.chapter02.term import (
    PATENT_TERM,
    TRADEMARK_TERM,
    Filing,
    RegisteredRight,
    Term,
    expiry_date,
    term_for,
)


def test_満了日は起算日の応当日() -> None:
    assert expiry_date(date(2025, 4, 1), 20) == date(2045, 4, 1)


def test_うるう日が起算日なら応当日の前日の2月28日まで() -> None:
    assert expiry_date(date(2024, 2, 29), 10) == date(2034, 2, 28)


def test_2月28日が起算日で応当日がないときはその月の末日() -> None:
    assert expiry_date(date(2024, 2, 28), 10) == date(2034, 2, 28)


def test_うるう年に終わるならうるう日まで() -> None:
    assert expiry_date(date(2024, 2, 29), 20) == date(2044, 2, 29)


def test_同じ値の存続期間は等しい() -> None:
    assert Term(years=20, counted_from="出願日", renewable=False) == PATENT_TERM


def test_存続期間は作った後に変えられない() -> None:
    with pytest.raises(dataclasses.FrozenInstanceError):
        PATENT_TERM.years = 25  # type: ignore[misc]


def test_年数が0以下の存続期間は作れない() -> None:
    with pytest.raises(ValueError, match="正の数: 0"):
        Term(years=0, counted_from="出願日", renewable=False)


def test_年数が1の存続期間は作れる() -> None:
    assert Term(years=1, counted_from="出願日", renewable=False).years == 1


def test_出願は作った後に変えられない() -> None:
    filing = Filing(filed_on=date(2025, 4, 1), registered_on=date(2025, 4, 1))
    with pytest.raises(dataclasses.FrozenInstanceError):
        filing.filed_on = date(2025, 3, 1)  # type: ignore[misc]


def test_起算日の種類は出願日か登録日() -> None:
    with pytest.raises(ValueError, match="起算日の種類が違う: 公開日"):
        Term(years=20, counted_from="公開日", renewable=False)


def test_登録日が出願日より前の出願は作れない() -> None:
    with pytest.raises(ValueError, match="登録日が出願日より前"):
        Filing(filed_on=date(2025, 4, 1), registered_on=date(2025, 3, 31))


def test_出願日と登録日が同じ日の出願は作れる() -> None:
    filing = Filing(filed_on=date(2025, 4, 1), registered_on=date(2025, 4, 1))
    assert filing.registered_on == date(2025, 4, 1)


def test_特許権は出願日から20年() -> None:
    filing = Filing(filed_on=date(2025, 4, 1), registered_on=date(2027, 9, 10))
    assert PATENT_TERM.expiry(filing) == date(2045, 4, 1)


def test_商標権は登録日から10年() -> None:
    filing = Filing(filed_on=date(2015, 11, 2), registered_on=date(2016, 5, 20))
    assert TRADEMARK_TERM.expiry(filing) == date(2026, 5, 20)


def test_商標権は更新すると10年ずつ延びる() -> None:
    filing = Filing(filed_on=date(2015, 11, 2), registered_on=date(2016, 5, 20))
    assert TRADEMARK_TERM.expiry(filing, renewals=2) == date(2046, 5, 20)


def test_特許権は更新できない() -> None:
    filing = Filing(filed_on=date(2025, 4, 1), registered_on=date(2027, 9, 10))
    with pytest.raises(ValueError, match="更新できない権利"):
        PATENT_TERM.expiry(filing, renewals=1)


def test_権利の種類から存続期間を引く() -> None:
    assert term_for("特許権") == PATENT_TERM
    assert term_for("実用新案権") == Term(10, "出願日", renewable=False)
    assert term_for("意匠権") == Term(25, "出願日", renewable=False)
    assert term_for("商標権") == TRADEMARK_TERM


def test_存続期間を扱わない権利はエラーになる() -> None:
    with pytest.raises(ValueError, match="扱わない権利: 著作権"):
        term_for("著作権")


def test_登録された権利は自分の出願と存続期間から満了日を答える() -> None:
    umbrella = RegisteredRight(
        name="畳める傘",
        kind="特許権",
        filing=Filing(filed_on=date(2024, 2, 29), registered_on=date(2026, 7, 1)),
        term=term_for("特許権"),
    )
    assert umbrella.expiry() == date(2044, 2, 29)
