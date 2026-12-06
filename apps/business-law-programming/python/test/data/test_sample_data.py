from datetime import date
from decimal import Decimal

from lib.chapter08.shareholders import connect, load_sample
from lib.chapter10.organ_design import (
    CompanyProfile,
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
from lib.chapter13.share_classes import (
    class_violations,
    connect_share_classes,
    load_share_class_sample,
    share_classes_of,
)
from lib.chapter14.dividends import (
    balance_sheet_on,
    connect_balance_sheets,
    load_balance_sheet_sample,
)
from lib.chapter16.company_group import connect_group, load_group, load_group_sample
from lib.chapter18.contract_types import (
    Claim,
    Guarantee,
    GuaranteeKind,
    connect_contracts,
    guarantee_violations,
    load_contract_sample,
)
from lib.chapter20.consumer import connect_consumer, load_consumer_sample
from lib.chapter21.inheritance import (
    connect_family,
    descendants_in_table,
    load_family_sample,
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


def _profile() -> CompanyProfile:
    organs = connect_organs()
    load_organ_sample(organs)
    return profile_of(organs, 1)


def test_種類株式の定めは会社の分類に違反しない() -> None:
    connection = connect_share_classes()
    load_share_class_sample(connection)
    public = _profile().public
    for share_class in share_classes_of(connection, "架空技研"):
        assert class_violations(share_class, public) == []


def test_最新の決算の資本金は会社の分類の資本金と一致する() -> None:
    connection = connect_balance_sheets()
    load_balance_sheet_sample(connection)
    sheet = balance_sheet_on(connection, 1, "2026-03-31")
    assert sheet.capital == Decimal(_profile().capital)


def test_企業グループの木に循環がない() -> None:
    connection = connect_group()
    load_group_sample(connection)
    (count,) = connection.execute("SELECT COUNT(*) FROM group_company").fetchone()
    assert len(load_group(connection).companies) == count


def test_取引先5社と契約8件() -> None:
    connection = connect_contracts()
    load_contract_sample(connection)
    row = connection.execute(
        "SELECT COUNT(DISTINCT counterparty_id), COUNT(*) FROM contract"
    ).fetchone()
    assert row == (5, 8)


def test_共通データの保証は書面と極度額の規則を満たす() -> None:
    # 表に「事業のための貸金等の債務か」の列はない。公正証書の規則（第 465 条の 6）は、
    # この整合テストでは確かめない（Guarantee の business_loan は既定の False のまま）
    connection = connect_contracts()
    load_contract_sample(connection)
    rows = connection.execute(
        "SELECT guarantee.kind, claim.amount, claim.due_on, guarantee.individual,"
        " guarantee.revolving, guarantee.max_amount, contract.concluded_on"
        " FROM guarantee"
        " JOIN claim ON claim.id = guarantee.claim_id"
        " JOIN contract ON contract.id = claim.contract_id"
    ).fetchall()
    kinds = {kind.label: kind for kind in GuaranteeKind}
    guarantees = [
        Guarantee(
            kinds[kind],
            Claim("架空技研", "取引先", amount, date.fromisoformat(due)),
            date.fromisoformat(on),
            True,
            bool(i),
            bool(r),
            cap,
        )
        for kind, amount, due, i, r, cap, on in rows
    ]
    assert len(guarantees) == 3
    assert all(guarantee_violations(g) == [] for g in guarantees)


def test_消費者との取引は4件() -> None:
    connection = connect_consumer()
    load_consumer_sample(connection)
    (count,) = connection.execute(
        "SELECT COUNT(*) FROM consumer_transaction"
    ).fetchone()
    assert count == 4


def test_家系図は3世代8人で循環がない() -> None:
    connection = connect_family()
    load_family_sample(connection)
    codes = [code for (code,) in connection.execute("SELECT code FROM person")]
    assert len(codes) == 8
    for code in codes:
        assert code not in [d for d, _ in descendants_in_table(connection, code)]
    assert max(g for _, g in descendants_in_table(connection, "F")) == 2
