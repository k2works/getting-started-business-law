import sqlite3
from dataclasses import replace

import pytest

from lib.chapter10.organ_design import (
    COMMITTEES,
    CompanyProfile,
    Organ,
    Violation,
    connect_organs,
    is_large_company,
    load_organ_sample,
    profile_of,
    required_organs,
    validate_organ_design,
)

BASE = {Organ.SHAREHOLDERS_MEETING, Organ.DIRECTOR}
# 公開会社でない、大会社でない、取締役会と監査役を置く会社
SMALL = CompanyProfile(
    public=False,
    capital=300_000_000,
    liabilities=5_000_000_000,
    organs=frozenset({Organ.BOARD, Organ.AUDITOR}),
    directors=3,
    auditors=1,
)
# 公開会社である大会社の、監査役会を置く会社
LARGE = CompanyProfile(
    public=True,
    capital=500_000_000,
    liabilities=0,
    organs=frozenset(
        {Organ.BOARD, Organ.AUDITOR, Organ.AUDIT_BOARD, Organ.ACCOUNTING_AUDITOR}
    ),
    directors=5,
    auditors=3,
    outside_auditors=2,
)


def articles(profile: CompanyProfile) -> list[str]:
    return [v.article for v in validate_organ_design(profile)]


def test_資本金5億円以上か負債200億円以上なら大会社() -> None:
    assert is_large_company(capital=500_000_000, liabilities=0) is True
    assert is_large_company(capital=499_999_999, liabilities=0) is False
    assert is_large_company(capital=0, liabilities=20_000_000_000) is True
    assert is_large_company(capital=0, liabilities=19_999_999_999) is False


def test_公開会社でも大会社でもなければ株主総会と取締役だけでよい() -> None:
    assert required_organs(public=False, large=False) == BASE


def test_公開会社は取締役会と監査役を置く() -> None:
    assert required_organs(public=True, large=False) == BASE | {
        Organ.BOARD,
        Organ.AUDITOR,
    }


def test_公開会社でない大会社は会計監査人と監査役を置く() -> None:
    expected = BASE | {Organ.AUDITOR, Organ.ACCOUNTING_AUDITOR}
    assert required_organs(public=False, large=True) == expected


def test_公開会社である大会社は監査役会と会計監査人を置く() -> None:
    expected = BASE | {
        Organ.BOARD,
        Organ.AUDITOR,
        Organ.AUDIT_BOARD,
        Organ.ACCOUNTING_AUDITOR,
    }
    assert required_organs(public=True, large=True) == expected


def test_規則を満たす機関設計には違反がない() -> None:
    assert validate_organ_design(SMALL) == []
    assert validate_organ_design(LARGE) == []
    minimal = CompanyProfile(False, 10_000_000, 0, frozenset())
    assert validate_organ_design(minimal) == []


def test_公開会社が取締役会を置かないと違反() -> None:
    profile = replace(SMALL, public=True, organs=frozenset({Organ.AUDITOR}))
    assert validate_organ_design(profile) == [
        Violation("第 327 条 第 1 項", "公開会社は取締役会を置く")
    ]


def test_取締役会を置く会社の取締役は3人以上() -> None:
    assert articles(replace(SMALL, directors=2)) == ["第 331 条 第 5 項"]
    assert articles(replace(SMALL, directors=0, organs=frozenset())) == [
        "第 326 条 第 1 項"
    ]


def test_取締役会を置く会社は監査役を置く() -> None:
    assert articles(replace(SMALL, organs=frozenset({Organ.BOARD}))) == [
        "第 327 条 第 2 項・第 3 項"
    ]


def test_公開会社でなければ会計参与で監査役に代えられる() -> None:
    profile = replace(SMALL, organs=frozenset({Organ.BOARD, Organ.ACCOUNTING_ADVISOR}))
    assert validate_organ_design(profile) == []
    assert articles(replace(profile, public=True)) == ["第 327 条 第 2 項・第 3 項"]


def test_会計監査人を置く会社は監査役を置く() -> None:
    profile = CompanyProfile(
        False, 10_000_000, 0, frozenset({Organ.ACCOUNTING_AUDITOR})
    )
    assert articles(profile) == ["第 327 条 第 2 項・第 3 項"]


def test_監査役会は監査役3人以上で半数以上が社外() -> None:
    assert articles(replace(LARGE, auditors=2, outside_auditors=1)) == [
        "第 335 条 第 3 項"
    ]
    assert articles(replace(LARGE, auditors=4, outside_auditors=1)) == [
        "第 335 条 第 3 項"
    ]
    assert articles(replace(LARGE, outside_auditors=1)) == ["第 335 条 第 3 項"]
    assert validate_organ_design(replace(LARGE, auditors=4, outside_auditors=2)) == []


def test_大会社は会計監査人を置き公開会社なら監査役会も置く() -> None:
    profile = replace(LARGE, organs=frozenset({Organ.BOARD, Organ.AUDITOR}))
    assert articles(profile) == ["第 328 条", "第 328 条 第 1 項"]
    profile = replace(SMALL, capital=500_000_000)
    assert articles(profile) == ["第 328 条"]


def test_委員会型の会社は監査役を置けず会計監査人を置く() -> None:
    organs = frozenset({Organ.BOARD, Organ.AUDIT_COMMITTEE, Organ.AUDITOR})
    profile = replace(LARGE, organs=organs)
    assert articles(profile) == ["第 327 条 第 4 項", "第 328 条", "第 327 条 第 5 項"]
    organs = frozenset({Organ.BOARD, Organ.AUDIT_COMMITTEE, Organ.ACCOUNTING_AUDITOR})
    assert validate_organ_design(replace(LARGE, organs=organs)) == []


def test_委員会を置く会社は取締役会を置く() -> None:
    organs = frozenset({Organ.NOMINATING_COMMITTEES, Organ.ACCOUNTING_AUDITOR})
    assert articles(replace(SMALL, organs=organs)) == ["第 327 条 第 1 項"]


def test_指名委員会等と監査等委員会は両方を置けない() -> None:
    organs = frozenset(
        {
            Organ.BOARD,
            Organ.NOMINATING_COMMITTEES,
            Organ.AUDIT_COMMITTEE,
            Organ.ACCOUNTING_AUDITOR,
        }
    )
    assert articles(replace(LARGE, organs=organs)) == ["第 327 条 第 6 項"]
    assert articles(replace(SMALL, organs=frozenset(COMMITTEES))) == [
        "第 327 条 第 1 項",
        "第 327 条 第 6 項",
    ]


def test_人数の範囲を検査する() -> None:
    with pytest.raises(ValueError, match="社外監査役"):
        replace(LARGE, outside_auditors=4)
    with pytest.raises(ValueError, match="人数"):
        replace(LARGE, auditors=-1)


def test_機関の表に入れられる名前は株主総会と取締役を除く機関() -> None:
    connection = connect_organs()
    connection.execute("INSERT INTO company VALUES (1, '架空技研', 100000, 100)")
    for organ in set(Organ) - BASE:
        connection.execute("INSERT INTO organ VALUES (1, ?)", (organ.value,))
    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        connection.execute("INSERT INTO organ VALUES (1, '取締役')")


def test_社外監査役の数は監査役の数を超えられない() -> None:
    connection = connect_organs()
    connection.execute("INSERT INTO company VALUES (1, '架空技研', 100000, 100)")
    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        connection.execute(
            "INSERT INTO company_profile VALUES (1, 0, 300000000, 0, 3, 1, 2)"
        )


def test_取締役のいない会社は登録できない() -> None:
    connection = connect_organs()
    connection.execute("INSERT INTO company VALUES (1, '架空技研', 100000, 100)")
    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        connection.execute(
            "INSERT INTO company_profile VALUES (1, 0, 300000000, 0, 0, 0, 0)"
        )


def test_表から機関設計を読み込んで検査する() -> None:
    connection = connect_organs()
    load_organ_sample(connection)
    profile = profile_of(connection, company_id=1)
    assert profile == replace(SMALL, directors=5, outside_auditors=1)
    assert validate_organ_design(profile) == []


def test_ない会社の機関設計は読み込めない() -> None:
    connection = connect_organs()
    with pytest.raises(LookupError, match="会社 9 はない"):
        profile_of(connection, company_id=9)
