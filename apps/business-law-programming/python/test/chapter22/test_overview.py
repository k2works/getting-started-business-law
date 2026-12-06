import pytest

from lib.chapter22.overview import (
    ALL_TABLES,
    SERIES_DOMAINS,
    Incoterm,
    Party,
    Point,
    connect_all,
    cross_domain_references,
    load_all_samples,
    risk_bearer,
    risk_transfer_point,
    row_counts,
)


def test_FOBとCIFは本船の船上で危険が移る() -> None:
    assert risk_transfer_point(Incoterm.FOB) is Point.ON_BOARD
    assert risk_transfer_point(Incoterm.CIF) is Point.ON_BOARD


def test_EXWは売主の施設で危険が移りDAPは仕向地で移る() -> None:
    assert risk_transfer_point(Incoterm.EXW) is Point.SELLER_PREMISES
    assert risk_transfer_point(Incoterm.DAP) is Point.DESTINATION


def test_CIFは運賃と保険料を売主が払っても海上の危険は買主() -> None:
    assert risk_bearer(Incoterm.CIF, Point.ON_BOARD) is Party.BUYER


@pytest.mark.parametrize(
    ("term", "freight", "insurance"),
    [
        (Incoterm.EXW, False, False),
        (Incoterm.FOB, False, False),
        (Incoterm.CIF, True, True),
        (Incoterm.DAP, True, False),
    ],
)
def test_運賃と保険料を売主が払うか(
    term: Incoterm, freight: bool, insurance: bool
) -> None:
    assert (term.seller_pays_freight, term.seller_insures) == (freight, insurance)


@pytest.mark.parametrize(
    ("passed", "bearer"),
    [
        (None, Party.SELLER),
        (Point.SELLER_PREMISES, Party.SELLER),
        (Point.ON_BOARD, Party.BUYER),
        (Point.DESTINATION, Party.BUYER),
    ],
)
def test_FOBで滅失したときに危険を負う人(passed: Point | None, bearer: Party) -> None:
    assert risk_bearer(Incoterm.FOB, passed) is bearer


def test_DAPでは海上で滅失すれば売主() -> None:
    assert risk_bearer(Incoterm.DAP, Point.ON_BOARD) is Party.SELLER
    assert risk_bearer(Incoterm.DAP, Point.DESTINATION) is Party.BUYER


def test_表はどれか1つのドメインに属する() -> None:
    owned = [table for domain in SERIES_DOMAINS for table in domain.tables]
    assert sorted(owned) == sorted(ALL_TABLES)
    assert len(owned) == len(set(owned))


def test_ドメインは第1章から第22章までを重ならずに覆う() -> None:
    chapters = [c for domain in SERIES_DOMAINS for c in domain.chapters]
    assert chapters == list(range(1, 23))


def test_すべての表を1つのデータベースに作り共通データを入れられる() -> None:
    connection = connect_all()
    load_all_samples(connection)
    assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
    counts = dict(row_counts(connection))
    assert counts["shareholder"] == 8
    assert counts["contract"] == 8
    assert counts["consumer_transaction"] == 4
    assert counts["person"] == 8


def test_境界をまたぐ外部キーは会社の表への2本だけ() -> None:
    assert cross_domain_references(connect_all()) == [
        ("share_class", "company"),
        ("balance_sheet", "company"),
    ]
