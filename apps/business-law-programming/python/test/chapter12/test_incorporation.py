import pytest

from lib.chapter12.incorporation import (
    ArticlesOfIncorporation,
    IncorporationError,
    IncorporationEvent,
    IncorporationMethod,
    IncorporationProcess,
    IncorporationState,
    MandatoryItem,
    missing_mandatory_items,
    needs_inspection,
)

E = IncorporationEvent
S = IncorporationState
ALL_ITEMS = frozenset(MandatoryItem)
COMPLETE = ArticlesOfIncorporation(
    items=ALL_ITEMS, authorized_shares=4000, issued_shares=1000
)


def test_全部の絶対的記載事項があれば欠けていない() -> None:
    assert missing_mandatory_items(ArticlesOfIncorporation(ALL_ITEMS)) == []


def test_欠けている絶対的記載事項を定義の順に返す() -> None:
    articles = ArticlesOfIncorporation(
        items=ALL_ITEMS - {MandatoryItem.PROMOTERS, MandatoryItem.PURPOSE}
    )
    assert missing_mandatory_items(articles) == [
        MandatoryItem.PURPOSE,
        MandatoryItem.PROMOTERS,
    ]


def test_発起設立は認証から登記まで進んで成立する() -> None:
    process = IncorporationProcess(IncorporationMethod.PROMOTERS, COMPLETE)
    for event in [E.NOTARIZE, E.PAY_IN, E.ELECT_OFFICERS, E.REGISTER]:
        process.fire(event)
    assert process.state is S.INCORPORATED
    assert process.history == [E.NOTARIZE, E.PAY_IN, E.ELECT_OFFICERS, E.REGISTER]


def test_募集設立は引受人の払込みと創立総会を経る() -> None:
    process = IncorporationProcess(IncorporationMethod.SUBSCRIPTION, COMPLETE)
    events = [
        E.NOTARIZE,
        E.PAY_IN,
        E.SUBSCRIBE,
        E.ORGANIZATIONAL_MEETING,
        E.REGISTER,
    ]
    for event in events:
        process.fire(event)
    assert process.state is S.INCORPORATED


def test_募集設立では発起人だけで役員を選任できない() -> None:
    process = IncorporationProcess(IncorporationMethod.SUBSCRIPTION, COMPLETE)
    process.fire(E.NOTARIZE)
    process.fire(E.PAY_IN)
    with pytest.raises(
        IncorporationError, match="出資済みで設立時役員の選任はできない"
    ):
        process.fire(E.ELECT_OFFICERS)
    assert process.state is S.PAID_IN


def test_絶対的記載事項が欠けた定款は認証できない() -> None:
    articles = ArticlesOfIncorporation(items=ALL_ITEMS - {MandatoryItem.TRADE_NAME})
    process = IncorporationProcess(IncorporationMethod.PROMOTERS, articles)
    with pytest.raises(IncorporationError, match="絶対的記載事項がない: 商号"):
        process.fire(E.NOTARIZE)
    assert process.state is S.DRAFTED
    assert process.history == []


def test_現物出資が500万円を超えると検査役の調査が要る() -> None:
    assert needs_inspection(ArticlesOfIncorporation(ALL_ITEMS, 5_000_000)) is False
    assert needs_inspection(ArticlesOfIncorporation(ALL_ITEMS, 5_000_001)) is True


def test_検査役の調査の前に出資の履行はできない() -> None:
    articles = ArticlesOfIncorporation(
        ALL_ITEMS, 6_000_000, authorized_shares=4000, issued_shares=1000
    )
    process = IncorporationProcess(IncorporationMethod.PROMOTERS, articles)
    process.fire(E.NOTARIZE)
    with pytest.raises(IncorporationError, match="検査役の調査が済んでいない"):
        process.fire(E.PAY_IN)
    process.fire(E.INSPECT)
    assert process.fire(E.PAY_IN) is S.PAID_IN


def _ready_to_register(articles: ArticlesOfIncorporation) -> IncorporationProcess:
    process = IncorporationProcess(IncorporationMethod.PROMOTERS, articles)
    for event in [E.NOTARIZE, E.PAY_IN, E.ELECT_OFFICERS]:
        process.fire(event)
    return process


def test_発行可能株式総数がなければ登記できない() -> None:
    process = _ready_to_register(ArticlesOfIncorporation(ALL_ITEMS, issued_shares=1))
    with pytest.raises(IncorporationError, match="発行可能株式総数を定めていない"):
        process.fire(E.REGISTER)
    assert process.state is S.OFFICERS_ELECTED


def test_公開会社は設立時発行株式が4分の1以上() -> None:
    quarter = ArticlesOfIncorporation(
        ALL_ITEMS, authorized_shares=4000, issued_shares=1000, public=True
    )
    assert _ready_to_register(quarter).fire(E.REGISTER) is S.INCORPORATED
    short = ArticlesOfIncorporation(
        ALL_ITEMS, authorized_shares=4001, issued_shares=1000, public=True
    )
    with pytest.raises(IncorporationError, match="4 分の 1 未満"):
        _ready_to_register(short).fire(E.REGISTER)


def test_公開会社でなければ4分の1の制限はない() -> None:
    articles = ArticlesOfIncorporation(
        ALL_ITEMS, authorized_shares=100_000, issued_shares=1
    )
    assert _ready_to_register(articles).fire(E.REGISTER) is S.INCORPORATED


def test_成立した後は手続きを進められない() -> None:
    process = _ready_to_register(COMPLETE)
    process.fire(E.REGISTER)
    with pytest.raises(IncorporationError, match="成立で設立の登記はできない"):
        process.fire(E.REGISTER)


def test_設立の方法は名前と遷移の表を持つ() -> None:
    assert IncorporationMethod.PROMOTERS.label == "発起設立"
    assert IncorporationMethod.SUBSCRIPTION.label == "募集設立"
    subscription = IncorporationMethod.SUBSCRIPTION.transitions
    assert subscription[S.DRAFTED] == {E.NOTARIZE: S.NOTARIZED}
