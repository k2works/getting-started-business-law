import sqlite3

import pytest

from lib.chapter10.organ_design import Organ, Violation
from lib.chapter13.share_classes import (
    ShareClass,
    ShareClassTerm,
    ShareFeature,
    authorized_shares_violations,
    class_violations,
    connect_share_classes,
    issuing_body,
    load_share_class_sample,
    share_classes_of,
)

F = ShareFeature
PREFERRED = ShareClass(
    "A種優先株式",
    (
        ShareClassTerm(F.DIVIDEND, "1 株につき年 50 円を先に配当"),
        ShareClassTerm(F.VOTING, "議決権なし"),
    ),
)
ELECTION = ShareClass("B種株式", (ShareClassTerm(F.ELECTION, "取締役 1 人"),))


def test_種類株式の内容は9つ() -> None:
    assert len(ShareFeature) == 9


def test_株式の種類は内容の定めを複数持つ() -> None:
    assert PREFERRED.features == {F.DIVIDEND, F.VOTING}
    assert ShareClass("普通株式").features == frozenset()


def test_同じ内容を2つ定めることはできない() -> None:
    with pytest.raises(ValueError, match="同じ内容の定めが 2 つある"):
        ShareClass("C種", (ShareClassTerm(F.PUT, "a"), ShareClassTerm(F.PUT, "b")))


def test_公開会社でなければ役員の選任権の株式を発行できる() -> None:
    assert class_violations(ELECTION, public=False) == []
    assert class_violations(PREFERRED, public=True) == []


def test_公開会社と指名委員会等設置会社は役員の選任権の株式を発行できない() -> None:
    message = "公開会社と指名委員会等設置会社は役員の選任権の株式を発行できない"
    expected = [Violation("第 108 条 第 1 項", message)]
    assert class_violations(ELECTION, public=True) == expected
    assert class_violations(ELECTION, False, nominating_committees=True) == expected


def test_公開会社は有利発行でなければ取締役会が募集事項を決める() -> None:
    assert issuing_body(public=True, favorable=False) is Organ.BOARD
    assert issuing_body(public=True, favorable=True) is Organ.SHAREHOLDERS_MEETING


def test_公開会社でなければ株主総会が募集事項を決める() -> None:
    assert issuing_body(public=False, favorable=False) is Organ.SHAREHOLDERS_MEETING
    assert issuing_body(public=False, favorable=True) is Organ.SHAREHOLDERS_MEETING


def test_公開会社の発行可能株式総数は発行済株式の4倍まで() -> None:
    assert authorized_shares_violations(400_000, 100_000, public=True) == []
    assert authorized_shares_violations(400_001, 100_000, public=True) == [
        Violation("第 113 条 第 3 項", "発行済株式の総数の 4 倍を超える")
    ]


def test_公開会社でなければ4倍の上限はない() -> None:
    assert authorized_shares_violations(1_000_000, 100_000, public=False) == []


def test_発行可能株式総数は発行済株式の総数を下回れない() -> None:
    assert authorized_shares_violations(100_000, 100_000, public=False) == []
    assert authorized_shares_violations(99_999, 100_000, public=False) == [
        Violation("第 113 条 第 2 項", "発行済株式の総数を下回る")
    ]


def test_表から株式の種類と内容の定めを読み込む() -> None:
    connection = connect_share_classes()
    load_share_class_sample(connection)
    common, preferred = share_classes_of(connection, "架空技研")
    assert common == ShareClass("普通株式")
    assert preferred.name == "A種優先株式"
    assert [term.feature for term in preferred.terms] == [F.DIVIDEND, F.VOTING, F.PUT]


def test_ない会社の株式の種類は空() -> None:
    connection = connect_share_classes()
    load_share_class_sample(connection)
    assert share_classes_of(connection, "架空商事") == []


def test_表は9つの内容のほかを入れられない() -> None:
    connection = connect_share_classes()
    load_share_class_sample(connection)
    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        connection.execute(
            "INSERT INTO share_class_feature VALUES (1, '黄金株', '拒否権のこと')"
        )


def test_同じ種類に同じ内容を2つ入れられない() -> None:
    connection = connect_share_classes()
    load_share_class_sample(connection)
    with pytest.raises(sqlite3.IntegrityError, match="UNIQUE"):
        connection.execute(
            "INSERT INTO share_class_feature VALUES (2, '取得請求権', '重ねて')"
        )
