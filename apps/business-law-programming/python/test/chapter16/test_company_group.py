import sqlite3

import pytest

from lib.chapter10.organ_design import Violation
from lib.chapter16.company_group import (
    CompanyGroup,
    GroupCompany,
    MemberLiability,
    MembershipCompanyKind,
    connect_group,
    liability_cap,
    load_group,
    load_group_sample,
    member_violations,
    subsidiaries_in_table,
)

G1 = GroupCompany("G1", "架空技研")
G2 = GroupCompany("G2", "架空ソフト", G1, 1000, 1000)
G3 = GroupCompany("G3", "架空販売", G1, 600, 1000)
G4 = GroupCompany("G4", "架空物流", G3, 550, 1000)
G5 = GroupCompany("G5", "架空精機", G1, 300, 1000)
G6 = GroupCompany("G6", "架空工業", G5, 600, 1000)
GROUP = CompanyGroup((G1, G2, G3, G4, G5, G6))
U = MemberLiability.UNLIMITED
L = MemberLiability.LIMITED


def test_親が議決権の過半数を持てば子会社() -> None:
    assert G3.is_controlled() is True
    assert GroupCompany("X", "x", G1, 501, 1000).is_controlled() is True
    assert GroupCompany("Y", "y", G1, 500, 1000).is_controlled() is False
    assert G1.is_controlled() is False


def test_すべての議決権を持てば完全子会社() -> None:
    assert G2.is_wholly_owned() is True
    assert G3.is_wholly_owned() is False
    assert GroupCompany("Z", "z", None, 1, 1).is_wholly_owned() is False


def test_子会社の子会社も子会社() -> None:
    assert GROUP.subsidiaries("G1") == [G2, G3, G4]


def test_子会社でない会社の先はたどらない() -> None:
    assert GROUP.subsidiaries("G5") == [G6]
    assert G6 not in GROUP.subsidiaries("G1")


def test_グループにない会社はエラー() -> None:
    with pytest.raises(LookupError, match="グループに G9 はない"):
        GROUP.subsidiaries("G9")


def test_持分会社の種類と社員の責任() -> None:
    general = MembershipCompanyKind.GENERAL
    limited = MembershipCompanyKind.LIMITED
    llc = MembershipCompanyKind.LLC
    assert member_violations(general, [U, U]) == []
    assert member_violations(limited, [U, L, L]) == []
    assert member_violations(llc, [L]) == []


def test_社員の責任の組み合わせが種類に合わなければ違反() -> None:
    assert member_violations(MembershipCompanyKind.LIMITED, [U, U]) == [
        Violation(
            "第 576 条", "合資会社の社員は無限責任と有限責任の社員でなければならない"
        )
    ]
    assert member_violations(MembershipCompanyKind.LLC, [L, U]) == [
        Violation("第 576 条", "合同会社の社員は有限責任の社員でなければならない")
    ]


def test_社員のいない持分会社はエラー() -> None:
    with pytest.raises(ValueError, match="社員が 1 人もいない"):
        member_violations(MembershipCompanyKind.GENERAL, [])


def test_有限責任社員は未履行の出資の価額まで責任を負う() -> None:
    assert liability_cap(L, contribution=1_000_000, paid=600_000) == 400_000
    assert liability_cap(U, contribution=1_000_000, paid=600_000) is None


def _sample() -> sqlite3.Connection:
    connection = connect_group()
    load_group_sample(connection)
    return connection


def test_表から子会社を深さとともに再帰でたどる() -> None:
    assert subsidiaries_in_table(_sample(), "G1") == [("G2", 1), ("G3", 1), ("G4", 2)]


def test_表から読み込んだグループの子会社は再帰の問い合わせと一致する() -> None:
    connection = _sample()
    group = load_group(connection)
    assert [c.code for c in group.subsidiaries("G1")] == ["G2", "G3", "G4"]
    assert group.find("G4").parent == group.find("G3")


def test_自分を親にできない() -> None:
    connection = _sample()
    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        connection.execute("UPDATE group_company SET parent_id = 2 WHERE id = 2")


def test_循環した会社は根からたどれず読み込まれない() -> None:
    connection = _sample()
    connection.execute("UPDATE group_company SET parent_id = 4 WHERE id = 3")
    codes = [company.code for company in load_group(connection).companies]
    assert codes == ["G1", "G2", "G5", "G6"]


def test_循環があっても表の子会社の検索は止まる() -> None:
    connection = _sample()
    connection.execute("UPDATE group_company SET parent_id = 4 WHERE id = 3")
    assert subsidiaries_in_table(connection, "G3") == [("G4", 1)]


def test_払込み済みが出資の価額を超えるとエラー() -> None:
    with pytest.raises(ValueError, match="出資の価額"):
        liability_cap(L, 100, 150)
