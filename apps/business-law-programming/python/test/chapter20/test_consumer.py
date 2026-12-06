from datetime import date

import pytest

from lib.chapter19.limitation import limitation_deadline
from lib.chapter20.consumer import (
    CONSUMER_RULES,
    MAIL_ORDER_RETURN_DAYS,
    AntimonopolyConduct,
    ConsumerRemedy,
    ConsumerTransaction,
    TransactionType,
    can_cool_off,
    can_return_goods,
    connect_consumer,
    consumer_remedies,
    cooling_off_deadline,
    load_consumer_sample,
    remedies,
)

T = TransactionType


def test_訪問販売は書面を受け取った日を1日目として8日目まで() -> None:
    assert cooling_off_deadline(T.DOOR_TO_DOOR, date(2026, 11, 20)) == date(
        2026, 11, 27
    )


def test_連鎖販売取引は20日目まで() -> None:
    assert cooling_off_deadline(T.MULTILEVEL, date(2026, 11, 20)) == date(2026, 12, 9)


def test_最後の日に通知を発すれば届くのが後でもできる() -> None:
    assert can_cool_off(T.DOOR_TO_DOOR, date(2026, 11, 20), date(2026, 11, 27))


def test_最後の日の翌日に発した通知ではできない() -> None:
    assert not can_cool_off(T.DOOR_TO_DOOR, date(2026, 11, 20), date(2026, 11, 28))


def test_書面を受け取っていなければいつでもできる() -> None:
    assert can_cool_off(T.TELEMARKETING, None, date(2027, 6, 1))


def test_通信販売にはクーリングオフがない() -> None:
    assert can_cool_off(T.MAIL_ORDER, date(2026, 11, 20), date(2026, 11, 21)) is False
    with pytest.raises(ValueError, match="通信販売"):
        cooling_off_deadline(T.MAIL_ORDER, date(2026, 11, 20))


@pytest.mark.parametrize(
    ("kind", "days"),
    [
        (T.DOOR_TO_DOOR, 8),
        (T.TELEMARKETING, 8),
        (T.MULTILEVEL, 20),
        (T.CONTINUOUS_SERVICE, 8),
        (T.BUSINESS_OPPORTUNITY, 20),
        (T.DOOR_TO_DOOR_PURCHASE, 8),
        (T.MAIL_ORDER, None),
    ],
)
def test_取引の類型ごとの日数(kind: TransactionType, days: int | None) -> None:
    assert kind.cooling_off_days == days


def test_通信販売は特約がなければ商品を受け取った日から8日目まで返品できる() -> None:
    assert MAIL_ORDER_RETURN_DAYS == 8
    assert can_return_goods(date(2026, 11, 20), date(2026, 11, 27))
    assert not can_return_goods(date(2026, 11, 20), date(2026, 11, 28))


def test_返品の特約があれば特約に従う() -> None:
    assert can_return_goods(date(2026, 11, 20), date(2026, 11, 21), True) is False


def test_消費者契約の取消しは知った時から1年と契約から5年() -> None:
    rule = CONSUMER_RULES[ConsumerRemedy.RESCISSION]
    assert (rule.subjective_years, rule.objective_years) == (1, 5)
    deadline = limitation_deadline(rule, date(2026, 6, 1), date(2026, 9, 15))
    assert deadline == date(2027, 9, 15)


@pytest.mark.parametrize(
    ("remedy", "subjective", "objective"),
    [
        (ConsumerRemedy.PRODUCT_LIABILITY, 3, 10),
        (ConsumerRemedy.PRODUCT_LIABILITY_BODILY, 5, 10),
    ],
)
def test_製造物責任の期間(
    remedy: ConsumerRemedy, subjective: int, objective: int
) -> None:
    rule = CONSUMER_RULES[remedy]
    assert (rule.subjective_years, rule.objective_years) == (subjective, objective)


def test_期間内ならクーリングオフと取消しの両方を使える() -> None:
    tx = ConsumerTransaction(
        T.DOOR_TO_DOOR,
        date(2026, 6, 1),
        document_received_on=date(2026, 6, 1),
        misrepresented=True,
        known_on=date(2026, 6, 3),
    )
    found = remedies(tx, date(2026, 6, 8))
    assert [(r.label, r.last_day) for r in found] == [
        ("クーリング・オフ", date(2026, 6, 8)),
        ("消費者契約の取消し", date(2027, 6, 3)),
    ]


def test_クーリングオフの期間が過ぎても取消しは残る() -> None:
    tx = ConsumerTransaction(
        T.DOOR_TO_DOOR,
        date(2026, 6, 1),
        document_received_on=date(2026, 6, 1),
        misrepresented=True,
        known_on=date(2026, 6, 3),
    )
    assert [r.label for r in remedies(tx, date(2026, 6, 9))] == ["消費者契約の取消し"]
    assert [r.label for r in remedies(tx, date(2027, 6, 3))] == ["消費者契約の取消し"]
    assert remedies(tx, date(2027, 6, 4)) == []


def test_書面がなければクーリングオフの最後の日はない() -> None:
    tx = ConsumerTransaction(T.TELEMARKETING, date(2026, 11, 25))
    [remedy] = remedies(tx, date(2027, 6, 1))
    assert (remedy.label, remedy.last_day) == ("クーリング・オフ", None)


def test_通信販売で不実告知もなければ使える手段はない() -> None:
    tx = ConsumerTransaction(T.MAIL_ORDER, date(2026, 11, 28))
    assert remedies(tx, date(2026, 11, 29)) == []


def test_独占禁止法の行為の類型() -> None:
    assert [c.label for c in AntimonopolyConduct] == [
        "私的独占",
        "不当な取引制限",
        "不公正な取引方法",
    ]


def test_共通データの消費者との取引ごとに使える手段() -> None:
    connection = connect_consumer()
    load_consumer_sample(connection)
    assert consumer_remedies(connection, date(2026, 12, 1)) == [
        (2, "クーリング・オフ"),
        (4, "消費者契約の取消し"),
    ]


def test_表は取引の類型の名前だけを受け付ける() -> None:
    connection = connect_consumer()
    with pytest.raises(Exception, match="CHECK"):
        connection.execute(
            "INSERT INTO consumer_transaction (kind, concluded_on, misrepresented)"
            " VALUES ('押し売り', '2026-01-01', 0)"
        )
