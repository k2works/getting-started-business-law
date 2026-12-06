from datetime import date

import pytest

from lib.chapter18.contract_types import connect_contracts, load_contract_sample
from lib.chapter19.limitation import (
    LIMITATION_RULES,
    Limitation,
    LimitationKind,
    barred_claims,
    expiry_after_months,
    is_time_barred,
    limitation_deadline,
)

K = LimitationKind
GENERAL = LIMITATION_RULES[K.GENERAL]


def test_知った時から5年が先に来れば5年で満了する() -> None:
    deadline = limitation_deadline(GENERAL, date(2020, 4, 1), date(2020, 4, 1))
    assert deadline == date(2025, 4, 1)


def test_知らなければ行使できる時から10年で満了する() -> None:
    assert limitation_deadline(GENERAL, date(2020, 4, 1)) == date(2030, 4, 1)


def test_遅れて知れば10年のほうが先に来る() -> None:
    deadline = limitation_deadline(GENERAL, date(2020, 4, 1), date(2027, 1, 10))
    assert deadline == date(2030, 4, 1)


@pytest.mark.parametrize(
    ("kind", "subjective", "objective"),
    [
        (K.GENERAL, 5, 10),
        (K.BODILY_INJURY, 5, 20),
        (K.TORT, 3, 20),
        (K.TORT_BODILY_INJURY, 5, 20),
        (K.RESCISSION, 5, 20),
        (K.FRAUDULENT_ACT, 2, 10),
        (K.NONCONFORMITY_NOTICE, 1, None),
    ],
)
def test_規則は2つの起算点の年数を持つ(
    kind: LimitationKind, subjective: int, objective: int | None
) -> None:
    rule = LIMITATION_RULES[kind]
    assert (rule.subjective_years, rule.objective_years) == (subjective, objective)


def test_通知の期間は知らなければ数え始められない() -> None:
    rule = LIMITATION_RULES[K.NONCONFORMITY_NOTICE]
    with pytest.raises(ValueError, match="不適合の通知の期間を数え始める日がない"):
        limitation_deadline(rule, date(2026, 4, 1))
    assert limitation_deadline(rule, date(2026, 4, 1), date(2026, 5, 1)) == date(
        2027, 5, 1
    )


@pytest.mark.parametrize(
    ("origin", "expected"),
    [
        (date(2026, 3, 31), date(2026, 9, 30)),
        (date(2026, 4, 1), date(2026, 10, 1)),
        (date(2025, 8, 30), date(2026, 2, 28)),
        (date(2026, 3, 29), date(2026, 9, 29)),
        (date(2026, 7, 15), date(2027, 1, 15)),
    ],
)
def test_月で数える期間は初日を数えず暦で数える(origin: date, expected: date) -> None:
    assert expiry_after_months(origin, 6) == expected


def test_満了の日までは完成せず翌日に完成する() -> None:
    limitation = Limitation(GENERAL, date(2020, 4, 1), date(2020, 4, 1))
    assert is_time_barred(limitation, date(2025, 4, 1)) is False
    assert is_time_barred(limitation, date(2025, 4, 2)) is True


def test_承認があればその日から新たに進む() -> None:
    renewed = Limitation(
        GENERAL, date(2020, 4, 1), date(2020, 4, 1), acknowledged_on=date(2024, 1, 10)
    )
    assert renewed.deadline() == date(2029, 1, 10)


def test_満了の日の承認でも更新する() -> None:
    on_last_day = Limitation(
        GENERAL, date(2020, 4, 1), date(2020, 4, 1), acknowledged_on=date(2025, 4, 1)
    )
    assert on_last_day.deadline() == date(2030, 4, 1)


def test_完成した後の承認では更新しない() -> None:
    late = Limitation(
        GENERAL, date(2020, 4, 1), date(2020, 4, 1), acknowledged_on=date(2025, 4, 2)
    )
    assert late.deadline() == date(2025, 4, 1)


def test_催告から6か月は完成しない() -> None:
    demanded = Limitation(
        GENERAL, date(2020, 4, 1), date(2020, 4, 1), demanded_on=date(2025, 3, 1)
    )
    assert demanded.deadline() == date(2025, 9, 1)
    on_last_day = Limitation(
        GENERAL, date(2020, 4, 1), date(2020, 4, 1), demanded_on=date(2025, 4, 1)
    )
    assert on_last_day.deadline() == date(2025, 10, 1)


def test_早すぎる催告は満了日を縮めない() -> None:
    early = Limitation(
        GENERAL, date(2020, 4, 1), date(2020, 4, 1), demanded_on=date(2021, 1, 1)
    )
    assert early.deadline() == date(2025, 4, 1)


def test_完成した後の催告では猶予しない() -> None:
    late = Limitation(
        GENERAL, date(2020, 4, 1), date(2020, 4, 1), demanded_on=date(2025, 4, 2)
    )
    assert late.deadline() == date(2025, 4, 1)


def test_催告の猶予の間の承認でも更新する() -> None:
    in_grace = Limitation(
        GENERAL,
        date(2020, 4, 1),
        date(2020, 4, 1),
        acknowledged_on=date(2025, 6, 1),
        demanded_on=date(2025, 3, 1),
    )
    assert in_grace.deadline() == date(2030, 6, 1)


def test_表の債権のうち時効が完成したもの() -> None:
    connection = connect_contracts()
    load_contract_sample(connection)
    assert barred_claims(connection, date(2026, 3, 31)) == []
    assert barred_claims(connection, date(2026, 4, 1)) == [1]
