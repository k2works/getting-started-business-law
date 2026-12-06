from dataclasses import dataclass, field
from enum import Enum

# 検査役の調査が要らない現物出資などの総額の上限（第 33 条 第 10 項 第 1 号）
INSPECTION_EXEMPT_LIMIT = 5_000_000
# 公開会社の設立時発行株式は、発行可能株式総数の 4 分の 1 以上（第 37 条 第 3 項）
MIN_ISSUED_RATIO_DENOMINATOR = 4


class MandatoryItem(Enum):
    """絶対的記載事項"""

    PURPOSE = "目的"
    TRADE_NAME = "商号"
    HEAD_OFFICE = "本店の所在地"
    CONTRIBUTION = "設立に際して出資される財産の価額又はその最低額"
    PROMOTERS = "発起人の氏名又は名称及び住所"


@dataclass(frozen=True)
class ArticlesOfIncorporation:
    """定款"""

    items: frozenset[MandatoryItem]
    in_kind_total: int = 0  # 現物出資・財産引受けの財産の価額の総額
    authorized_shares: int | None = None  # 発行可能株式総数
    issued_shares: int = 0  # 設立時発行株式の総数
    public: bool = False


def missing_mandatory_items(articles: ArticlesOfIncorporation) -> list[MandatoryItem]:
    """定款に欠けている絶対的記載事項（定義の順）。"""
    return [item for item in MandatoryItem if item not in articles.items]


class IncorporationState(Enum):
    """設立の手続きの状態"""

    DRAFTED = "定款の作成"
    NOTARIZED = "認証済み"
    INSPECTED = "調査済み"
    PAID_IN = "出資済み"
    SUBSCRIBED = "払込み済み"
    OFFICERS_ELECTED = "役員の選任済み"
    INCORPORATED = "成立"


class IncorporationEvent(Enum):
    """設立の手続きの出来事"""

    NOTARIZE = "定款の認証"
    INSPECT = "検査役の調査"
    PAY_IN = "発起人の出資の履行"
    SUBSCRIBE = "引受人の払込み"
    ELECT_OFFICERS = "設立時役員の選任"
    ORGANIZATIONAL_MEETING = "創立総会"
    REGISTER = "設立の登記"


_S = IncorporationState
_E = IncorporationEvent

PROMOTER_TRANSITIONS: dict[_S, dict[_E, _S]] = {
    _S.DRAFTED: {_E.NOTARIZE: _S.NOTARIZED},
    _S.NOTARIZED: {_E.INSPECT: _S.INSPECTED, _E.PAY_IN: _S.PAID_IN},
    _S.INSPECTED: {_E.PAY_IN: _S.PAID_IN},
    _S.PAID_IN: {_E.ELECT_OFFICERS: _S.OFFICERS_ELECTED},
    _S.OFFICERS_ELECTED: {_E.REGISTER: _S.INCORPORATED},
}

SUBSCRIPTION_TRANSITIONS: dict[_S, dict[_E, _S]] = {
    **PROMOTER_TRANSITIONS,
    _S.PAID_IN: {_E.SUBSCRIBE: _S.SUBSCRIBED},
    _S.SUBSCRIBED: {_E.ORGANIZATIONAL_MEETING: _S.OFFICERS_ELECTED},
}


class IncorporationMethod(Enum):
    """設立の方法"""

    PROMOTERS = ("発起設立", PROMOTER_TRANSITIONS)
    SUBSCRIPTION = ("募集設立", SUBSCRIPTION_TRANSITIONS)

    def __init__(self, label: str, transitions: dict[_S, dict[_E, _S]]) -> None:
        self.label = label
        self.transitions = transitions


class IncorporationError(Exception):
    """設立の手続きの前提を満たさない"""


def needs_inspection(articles: ArticlesOfIncorporation) -> bool:
    """検査役の調査が要るか（専門家の証明などの例外は扱わない）。"""
    return articles.in_kind_total > INSPECTION_EXEMPT_LIMIT


@dataclass
class IncorporationProcess:
    """設立の手続き"""

    method: IncorporationMethod
    articles: ArticlesOfIncorporation
    state: IncorporationState = IncorporationState.DRAFTED
    history: list[IncorporationEvent] = field(default_factory=list)

    def fire(self, event: IncorporationEvent) -> IncorporationState:
        next_state = self.method.transitions.get(self.state, {}).get(event)
        if next_state is None:
            raise IncorporationError(f"{self.state.value}で{event.value}はできない")
        self._check(event)
        self.history.append(event)
        self.state = next_state
        return next_state

    def _check(self, event: IncorporationEvent) -> None:
        if event is _E.NOTARIZE:
            missing = missing_mandatory_items(self.articles)
            if missing:
                names = "、".join(item.value for item in missing)
                raise IncorporationError(f"絶対的記載事項がない: {names}")
        if event is _E.PAY_IN and self.state is _S.NOTARIZED:
            if needs_inspection(self.articles):
                raise IncorporationError("検査役の調査が済んでいない")
        if event is _E.REGISTER:
            self._check_authorized_shares()

    def _check_authorized_shares(self) -> None:
        authorized = self.articles.authorized_shares
        if authorized is None:
            raise IncorporationError("発行可能株式総数を定めていない")
        issued = self.articles.issued_shares
        if self.articles.public and issued * MIN_ISSUED_RATIO_DENOMINATOR < authorized:
            raise IncorporationError("設立時発行株式が発行可能株式総数の 4 分の 1 未満")
