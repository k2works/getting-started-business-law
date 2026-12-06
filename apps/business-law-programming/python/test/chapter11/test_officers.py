import sqlite3
from datetime import date

import pytest

from lib.chapter10.organ_design import Violation
from lib.chapter11.officers import (
    Appointment,
    OfficerRole,
    active_on,
    concurrent_violations,
    conflicting_appointments,
    connect_officers,
    load_officer_sample,
    officers_as_of,
    term_end,
    term_years,
)

R = OfficerRole


def test_任期の年数は役員ごとに決まっている() -> None:
    assert [term_years(role) for role in R] == [2, 4, 2, 1]


def test_公開会社でなければ定款で10年まで伸ばせる() -> None:
    assert term_years(R.DIRECTOR, public=False, articles_years=10) == 10
    assert term_years(R.AUDITOR, public=False, articles_years=10) == 10
    assert term_years(R.ACCOUNTING_ADVISOR, public=False, articles_years=10) == 10
    with pytest.raises(ValueError, match="10 年"):
        term_years(R.DIRECTOR, public=False, articles_years=11)


def test_公開会社と会計監査人は任期を伸ばせない() -> None:
    with pytest.raises(ValueError, match="取締役の任期は伸ばせない"):
        term_years(R.DIRECTOR, public=True, articles_years=3)
    with pytest.raises(ValueError, match="会計監査人の任期は伸ばせない"):
        term_years(R.ACCOUNTING_AUDITOR, public=False, articles_years=2)


def test_取締役は任期を短くできるが監査役はできない() -> None:
    assert term_years(R.DIRECTOR, articles_years=1) == 1
    assert term_years(R.DIRECTOR, articles_years=2) == 2
    assert term_years(R.ACCOUNTING_ADVISOR, articles_years=1) == 1
    with pytest.raises(ValueError, match="取締役の任期は伸ばせない"):
        term_years(R.DIRECTOR, articles_years=3)
    with pytest.raises(ValueError, match="監査役の任期は短くできない"):
        term_years(R.AUDITOR, articles_years=3)
    with pytest.raises(ValueError, match="1 年以上"):
        term_years(R.DIRECTOR, articles_years=0)


def test_任期は選任後の年数以内に終わる最後の事業年度の定時総会まで() -> None:
    assert term_end(date(2025, 6, 27), years=2) == date(2027, 3, 31)
    assert term_end(date(2024, 6, 28), years=2) == date(2026, 3, 31)
    assert term_end(date(2021, 6, 25), years=4) == date(2025, 3, 31)


def test_選任の日がちょうど事業年度の末日なら年数後の末日まで() -> None:
    assert term_end(date(2024, 3, 31), years=2) == date(2026, 3, 31)
    assert term_end(date(2024, 4, 1), years=2) == date(2026, 3, 31)
    assert term_end(date(2024, 3, 30), years=2) == date(2025, 3, 31)


def test_事業年度の末日の月を変えられる() -> None:
    assert term_end(date(2024, 3, 20), years=1, fiscal_year_end_month=12) == date(
        2024, 12, 31
    )
    assert term_end(date(2024, 2, 29), years=1, fiscal_year_end_month=2) == date(
        2025, 2, 28
    )


def test_就任は始まりを含み終わりを含まない() -> None:
    a = Appointment("O5", R.AUDITOR, date(2021, 6, 25), date(2025, 6, 27))
    assert a.is_active(date(2021, 6, 25)) is True
    assert a.is_active(date(2025, 6, 26)) is True
    assert a.is_active(date(2025, 6, 27)) is False
    assert a.is_active(date(2021, 6, 24)) is False
    assert (
        Appointment("O1", R.DIRECTOR, date(2025, 6, 27)).is_active(date(2099, 1, 1))
        is True
    )


def test_終わりは始まりより後() -> None:
    with pytest.raises(ValueError, match="終わり"):
        Appointment("O1", R.DIRECTOR, date(2025, 6, 27), date(2025, 6, 27))


APPOINTMENTS = [
    Appointment("O5", R.AUDITOR, date(2021, 6, 25), date(2025, 6, 27)),
    Appointment("O5", R.DIRECTOR, date(2025, 6, 27)),
    Appointment("O6", R.AUDITOR, date(2025, 6, 27)),
]


def test_ある日に在任している就任を選ぶ() -> None:
    assert active_on(APPOINTMENTS, date(2025, 6, 26)) == [APPOINTMENTS[0]]
    assert active_on(APPOINTMENTS, date(2025, 6, 27)) == APPOINTMENTS[1:]


def test_監査役を退いた日に取締役になるのは兼任でない() -> None:
    assert concurrent_violations(APPOINTMENTS) == []
    assert concurrent_violations(APPOINTMENTS[::-1]) == []


def test_監査役と取締役の期間が重なると兼任の違反() -> None:
    appointments = [
        Appointment("O5", R.AUDITOR, date(2021, 6, 25), date(2025, 6, 28)),
        Appointment("O5", R.DIRECTOR, date(2025, 6, 27)),
        Appointment("O6", R.DIRECTOR, date(2021, 6, 25)),
    ]
    assert concurrent_violations(appointments) == [
        Violation("第 335 条 第 2 項", "O5 は監査役と取締役を兼ねている")
    ]


def test_ほかの人の就任とは兼任にならない() -> None:
    appointments = [
        Appointment("O5", R.AUDITOR, date(2021, 6, 25)),
        Appointment("O6", R.DIRECTOR, date(2021, 6, 25)),
    ]
    assert concurrent_violations(appointments) == []


def test_ある日の役員を表から問い合わせる() -> None:
    connection = connect_officers()
    load_officer_sample(connection)
    assert officers_as_of(connection, 1, date(2023, 6, 23)) == [
        ("O1", "取締役"),
        ("O2", "取締役"),
        ("O4", "取締役"),
        ("O5", "監査役"),
    ]
    assert officers_as_of(connection, 1, date(2026, 12, 5)) == [
        ("O1", "取締役"),
        ("O2", "取締役"),
        ("O4", "取締役"),
        ("O5", "取締役"),
        ("O6", "監査役"),
        ("O7", "取締役"),
    ]


def test_期間の重なる兼任を表から問い合わせる() -> None:
    connection = connect_officers()
    load_officer_sample(connection)
    assert conflicting_appointments(connection) == []
    connection.execute(
        "INSERT INTO appointment VALUES (15, 1, 6, '取締役', '2026-12-01', NULL)"
    )
    assert conflicting_appointments(connection) == [("O6", "2025-06-27", "2026-12-01")]


def test_終わりが始まりより前の就任は登録できない() -> None:
    connection = connect_officers()
    load_officer_sample(connection)
    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        connection.execute(
            "INSERT INTO appointment VALUES (15, 1, 6, '取締役', '2026-12-01', '2026-11-30')"
        )
    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        connection.execute(
            "INSERT INTO appointment VALUES (16, 1, 6, '社長', '2026-12-01', NULL)"
        )


def test_うるう年の2月末に終わる事業年度も任期に入る() -> None:
    assert term_end(date(2023, 2, 28), 1, fiscal_year_end_month=2) == date(2024, 2, 29)
