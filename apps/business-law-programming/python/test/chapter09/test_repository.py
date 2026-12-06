import pytest

from lib.chapter08.shareholders import connect, load_sample
from lib.chapter09.repository import (
    Holding,
    InMemoryShareholderRepository,
    ShareholderRegister,
    ShareholderRepository,
    SqliteShareholderRepository,
    votes_by_kind,
)
from lib.chapter09.resolution import Ballot, ResolutionKind, is_passed

REGISTER = ShareholderRegister(
    "架空技研", (Holding("S1", 300), Holding("S2", 200), Holding("S3", 500))
)


def test_株主名簿は議決権の合計を求める() -> None:
    assert REGISTER.total_votes() == 1000


def test_株主名簿から出席と賛成の株主を選んで議決権の行使を作る() -> None:
    ballots = REGISTER.ballots(present={"S1", "S2"}, in_favor={"S1"})
    assert ballots == [Ballot(300, True, True), Ballot(200, True), Ballot(500, False)]


def test_名簿にない株主は出席できない() -> None:
    with pytest.raises(ValueError, match="名簿にない株主: S9"):
        REGISTER.ballots(present={"S1", "S9"}, in_favor=set())


def test_名簿にない株主は賛成もできない() -> None:
    with pytest.raises(ValueError, match="名簿にない株主: S9"):
        REGISTER.ballots(present={"S1"}, in_favor={"S1", "S9"})


def test_メモリのリポジトリは保存した株主名簿を返す() -> None:
    repository: ShareholderRepository = InMemoryShareholderRepository([REGISTER])
    assert repository.find("架空技研") == REGISTER
    with pytest.raises(LookupError, match="会社 架空商事 はない"):
        repository.find("架空商事")


def test_SQLiteのリポジトリは表を結合して株主名簿を作る() -> None:
    connection = connect()
    load_sample(connection)
    repository: ShareholderRepository = SqliteShareholderRepository(connection)
    register = repository.find("架空技研")
    assert register.holdings[0] == Holding("S1", 300)
    assert register.holdings[-1] == Holding("S8", 30)
    assert register.total_votes() == 1000
    ballots = register.ballots(present={"S1", "S2", "S3"}, in_favor={"S1", "S3"})
    assert is_passed(ResolutionKind.ORDINARY, ballots) is True


def test_SQLiteのリポジトリはない会社を見つけられない() -> None:
    connection = connect()
    with pytest.raises(LookupError, match="会社 架空商事 はない"):
        SqliteShareholderRepository(connection).find("架空商事")


def test_株主のいない会社の名簿は空() -> None:
    connection = connect()
    connection.execute("INSERT INTO company VALUES (1, '架空技研', 100000, 100)")
    register = SqliteShareholderRepository(connection).find("架空技研")
    assert register.holdings == ()


def test_個人と法人ごとの議決権の合計を集計する() -> None:
    connection = connect()
    load_sample(connection)
    assert votes_by_kind(connection, company_id=1) == {"個人": 630, "法人": 370}
