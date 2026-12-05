import sqlite3

import pytest

from lib.chapter08.shareholders import (
    connect,
    load_sample,
    votes_by_shareholder,
    voting_rights,
)


def test_単元株式数を定めなければ1株に1個の議決権がある() -> None:
    assert voting_rights(150) == 150


def test_単元株式数を定めると1単元に1個の議決権がある() -> None:
    assert voting_rights(150, unit=100) == 1
    assert voting_rights(200, unit=100) == 2


def test_1単元に満たない株式には議決権がない() -> None:
    assert voting_rights(99, unit=100) == 0
    assert voting_rights(0, unit=100) == 0


def test_株式の数と単元株式数の範囲を検査する() -> None:
    with pytest.raises(ValueError, match="株式の数"):
        voting_rights(-1)
    with pytest.raises(ValueError, match="単元株式数"):
        voting_rights(100, unit=0)
    assert voting_rights(100, unit=1) == 100


def test_データベースには3つのテーブルがある() -> None:
    connection = connect()
    rows = connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name"
    ).fetchall()
    assert rows == [("company",), ("shareholder",), ("shareholding",)]


def test_同じ会社の同じ株主の保有は2行にできない() -> None:
    connection = connect()
    connection.execute("INSERT INTO company VALUES (1, '架空技研', 100000, 100)")
    connection.execute("INSERT INTO shareholder VALUES (1, 'S1', '個人')")
    connection.execute("INSERT INTO shareholding VALUES (1, 1, 30000)")
    with pytest.raises(sqlite3.IntegrityError, match="UNIQUE"):
        connection.execute("INSERT INTO shareholding VALUES (1, 1, 100)")


def test_いない株主の保有は登録できない() -> None:
    connection = connect()
    connection.execute("INSERT INTO company VALUES (1, '架空技研', 100000, 100)")
    with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
        connection.execute("INSERT INTO shareholding VALUES (1, 99, 30000)")


def test_株主の記号は空にできない() -> None:
    connection = connect()
    with pytest.raises(sqlite3.IntegrityError, match="NOT NULL"):
        connection.execute("INSERT INTO shareholder VALUES (1, NULL, '個人')")


def test_共通データを読み込む() -> None:
    connection = connect()
    load_sample(connection)
    count = "SELECT COUNT(*) FROM {}"
    assert connection.execute(count.format("company")).fetchone() == (1,)
    assert connection.execute(count.format("shareholder")).fetchone() == (8,)
    assert connection.execute(count.format("shareholding")).fetchone() == (8,)


def test_株主ごとの議決権の数を求める() -> None:
    connection = connect()
    load_sample(connection)
    votes = votes_by_shareholder(connection, company_id=1)
    assert votes[1] == 300
    assert votes[8] == 30
    assert sum(votes.values()) == 1000


def test_株主のいない会社の議決権は空() -> None:
    connection = connect()
    connection.execute("INSERT INTO company VALUES (1, '架空技研', 100000, 100)")
    assert votes_by_shareholder(connection, company_id=1) == {}


def test_ない会社の議決権は求められない() -> None:
    connection = connect()
    with pytest.raises(LookupError, match="会社 9 はない"):
        votes_by_shareholder(connection, company_id=9)
