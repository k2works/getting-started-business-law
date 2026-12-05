from datetime import date

from lib.chapter08.shareholders import connect, load_sample
from lib.chapter10.organ_design import (
    connect_organs,
    load_organ_sample,
    profile_of,
    validate_organ_design,
)
from lib.chapter11.officers import (
    conflicting_appointments,
    connect_officers,
    load_officer_sample,
    officers_as_of,
)


def test_持株の合計は発行済株式の数を超えない() -> None:
    connection = connect()
    load_sample(connection)
    rows = connection.execute(
        "SELECT company.issued_shares, SUM(shareholding.shares) FROM company"
        " JOIN shareholding ON shareholding.company_id = company.id"
        " GROUP BY company.id"
    ).fetchall()
    assert rows
    assert all(total <= issued for issued, total in rows)


def test_株主は個人5人と法人3社() -> None:
    connection = connect()
    load_sample(connection)
    rows = connection.execute(
        "SELECT kind, COUNT(*) FROM shareholder GROUP BY kind ORDER BY kind"
    ).fetchall()
    assert rows == [("個人", 5), ("法人", 3)]


def test_共通データの機関設計に違反がない() -> None:
    connection = connect_organs()
    load_organ_sample(connection)
    assert validate_organ_design(profile_of(connection, company_id=1)) == []


def test_就任の履歴に兼任がなく取締役は常に3人以上() -> None:
    connection = connect_officers()
    load_officer_sample(connection)
    assert conflicting_appointments(connection) == []
    days = connection.execute(
        "SELECT valid_from FROM appointment UNION SELECT valid_to FROM appointment"
        " WHERE valid_to IS NOT NULL"
    ).fetchall()
    for (day,) in days:
        officers = officers_as_of(connection, 1, date.fromisoformat(day))
        assert sum(1 for _, role in officers if role == "取締役") >= 3


def test_今の役員の人数は会社の分類の表と同じ() -> None:
    connection = connect_officers()
    load_officer_sample(connection)
    officers = officers_as_of(connection, 1, date(2026, 12, 5))
    roles = [role for _, role in officers]
    profile_connection = connect_organs()
    load_organ_sample(profile_connection)
    profile = profile_of(profile_connection, company_id=1)
    assert roles.count("取締役") == profile.directors
    assert roles.count("監査役") == profile.auditors
