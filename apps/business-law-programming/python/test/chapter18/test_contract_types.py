import sqlite3
from dataclasses import replace
from datetime import date

import pytest

from lib.chapter10.organ_design import Violation
from lib.chapter18.contract_types import (
    SERVICE_DUTIES,
    Claim,
    ClaimOrigin,
    ContractType,
    Guarantee,
    GuaranteeKind,
    Onerosity,
    ServiceDuty,
    by_axis,
    can_set_off,
    connect_contracts,
    guarantee_violations,
    guarantees_per_claim,
    guarantor_liability,
    load_contract_sample,
)

T = ContractType
DAY = date(2026, 6, 1)
JOINT = GuaranteeKind.JOINT
LOAN = Claim("銀行", "架空技研", 800, DAY)


def test_典型契約は13種類() -> None:
    assert len(ContractType) == 13
    assert T.WORK.label == "請負"


def test_有償と無償で分ける() -> None:
    groups = by_axis(lambda t: t.onerosity)
    assert groups[Onerosity.GRATUITOUS] == [
        T.GIFT,
        T.LOAN_FOR_CONSUMPTION,
        T.LOAN_FOR_USE,
        T.MANDATE,
        T.DEPOSIT,
        T.LIFE_ANNUITY,
    ]
    assert len(groups[Onerosity.ONEROUS]) == 7


def test_要物契約は消費貸借だけ() -> None:
    assert by_axis(lambda t: t.consensual)[False] == [T.LOAN_FOR_CONSUMPTION]


def test_双務契約はすべて有償() -> None:
    bilateral = by_axis(lambda t: t.bilateral)[True]
    assert bilateral == by_axis(lambda t: t.onerosity)[Onerosity.ONEROUS]
    assert T.GIFT.bilateral is False


def test_請負は結果に委任は過程に責任を負う() -> None:
    assert SERVICE_DUTIES[T.WORK] is ServiceDuty.COMPLETION
    assert SERVICE_DUTIES[T.MANDATE] is ServiceDuty.CARE


def test_互いの債権で自働債権が弁済期にあれば相殺できる() -> None:
    mine = Claim("A", "B", 100, date(2026, 6, 1))
    theirs = Claim("B", "A", 80, date(2026, 12, 1))
    assert can_set_off(mine, theirs, DAY) is True
    assert can_set_off(theirs, mine, DAY) is False
    assert can_set_off(mine, Claim("C", "A", 80, DAY), DAY) is False
    assert can_set_off(mine, Claim("B", "C", 80, DAY), DAY) is False


@pytest.mark.parametrize(
    ("origin", "expected"),
    [
        (ClaimOrigin.CONTRACT, True),
        (ClaimOrigin.MALICIOUS_TORT, False),
        (ClaimOrigin.BODILY_INJURY, False),
    ],
)
def test_不法行為の損害賠償の債務は受働債権にできない(
    origin: ClaimOrigin, expected: bool
) -> None:
    mine = Claim("A", "B", 100, DAY)
    theirs = Claim("B", "A", 80, DAY, origin)
    assert can_set_off(mine, theirs, DAY) is expected


def test_連帯保証には抗弁がない() -> None:
    assert GuaranteeKind.ORDINARY.has_defenses is True
    assert JOINT.has_defenses is False
    assert JOINT.label == "連帯保証"


def test_書面でない保証は効力を生じない() -> None:
    oral = Guarantee(GuaranteeKind.ORDINARY, LOAN, DAY, in_writing=False)
    assert guarantee_violations(oral) == [
        Violation("第 446 条 第 2 項", "書面でしていない")
    ]
    assert guarantee_violations(Guarantee(GuaranteeKind.ORDINARY, LOAN, DAY)) == []


def test_個人根保証は極度額がなければ効力を生じない() -> None:
    no_cap = Guarantee(JOINT, LOAN, DAY, individual=True, revolving=True)
    assert [v.article for v in guarantee_violations(no_cap)] == [
        "第 465 条の 2 第 2 項"
    ]
    capped = Guarantee(JOINT, LOAN, DAY, individual=True, revolving=True, max_amount=1)
    assert guarantee_violations(capped) == []
    company = Guarantee(JOINT, LOAN, DAY, revolving=True)
    assert guarantee_violations(company) == []


@pytest.mark.parametrize(
    ("concluded_on", "notarized_on", "ok"),
    [
        (date(2026, 6, 15), date(2026, 5, 15), True),
        (date(2026, 6, 15), date(2026, 5, 14), False),
        (date(2026, 6, 15), date(2026, 6, 15), True),
        (date(2026, 6, 15), date(2026, 6, 16), False),
        (date(2026, 3, 31), date(2026, 2, 28), True),
        (date(2026, 3, 31), date(2026, 2, 27), False),
        (date(2026, 1, 10), date(2025, 12, 10), True),
        (date(2026, 1, 10), date(2025, 12, 9), False),
        (date(2026, 2, 10), date(2026, 1, 10), True),
        (date(2026, 2, 10), date(2026, 1, 9), False),
        (date(2026, 6, 15), None, False),
    ],
)
def test_事業の貸金の個人保証は1か月以内の公正証書が要る(
    concluded_on: date, notarized_on: date | None, ok: bool
) -> None:
    guarantee = Guarantee(
        JOINT,
        LOAN,
        concluded_on,
        individual=True,
        business_loan=True,
        notarized_on=notarized_on,
    )
    assert (guarantee_violations(guarantee) == []) is ok


def test_法人の保証人には公正証書が要らない() -> None:
    assert guarantee_violations(Guarantee(JOINT, LOAN, DAY, business_loan=True)) == []


def test_保証人は主たる債務の残高と極度額の小さいほうを負う() -> None:
    capped = Guarantee(
        JOINT, LOAN, DAY, individual=True, revolving=True, max_amount=500
    )
    assert guarantor_liability(capped) == 500
    small = replace(capped, principal=replace(LOAN, amount=300))
    assert guarantor_liability(small) == 300
    assert guarantor_liability(Guarantee(JOINT, LOAN, DAY)) == 800
    repaid = Guarantee(JOINT, replace(LOAN, amount=0), DAY)
    assert guarantor_liability(repaid) == 0


def test_債権ごとの保証の数は0以上() -> None:
    connection = connect_contracts()
    load_contract_sample(connection)
    rows = guarantees_per_claim(connection)
    assert len(rows) == 8
    assert rows[5] == (6, "債権", 2)
    assert rows[0] == (1, "債権", 0)


def test_極度額のない個人根保証は表に入らない() -> None:
    connection = connect_contracts()
    load_contract_sample(connection)
    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        connection.execute(
            "INSERT INTO guarantee VALUES (9, 1, 'P9', '保証', 1, 1, NULL)"
        )


def test_典型契約でない種類は表に入らない() -> None:
    connection = connect_contracts()
    load_contract_sample(connection)
    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        connection.execute("INSERT INTO contract VALUES (9, 1, 'リース', '2026-01-01')")
