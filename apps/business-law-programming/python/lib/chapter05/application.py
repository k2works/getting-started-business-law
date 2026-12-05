from dataclasses import dataclass, field
from datetime import date
from enum import Enum

from lib.chapter02.term import expiry_date

# 出願審査の請求ができる期間（出願の日から）
EXAMINATION_REQUEST_YEARS = 3


class ApplicationState(Enum):
    """出願の状態"""

    FILED = "出願中"
    EXAMINING = "審査中"
    REASON_NOTIFIED = "拒絶理由の通知"
    ALLOWED = "特許査定"
    REFUSED = "拒絶査定"
    APPEALED = "審判中"
    REGISTERED = "登録"
    WITHDRAWN = "取下げ"
    REJECTED = "拒絶の確定"
    EXPIRED = "消滅"


class Event(Enum):
    """出来事"""

    REQUEST_EXAMINATION = "審査請求"
    NOTIFY_REASON = "拒絶理由の通知"
    AMEND = "意見書・補正"
    GRANT = "特許すべき旨の査定・審決"
    REFUSE = "拒絶すべき旨の査定・審決"
    APPEAL = "拒絶査定不服審判の請求"
    PAY_FEE = "特許料の納付"
    LAPSE = "期間の経過"
    REGISTER = "登録"


S = ApplicationState
E = Event

PATENT_TRANSITIONS: dict[ApplicationState, dict[Event, ApplicationState]] = {
    S.FILED: {E.REQUEST_EXAMINATION: S.EXAMINING, E.LAPSE: S.WITHDRAWN},
    S.EXAMINING: {E.NOTIFY_REASON: S.REASON_NOTIFIED, E.GRANT: S.ALLOWED},
    S.REASON_NOTIFIED: {E.AMEND: S.EXAMINING, E.REFUSE: S.REFUSED},
    S.REFUSED: {E.APPEAL: S.APPEALED, E.LAPSE: S.REJECTED},
    S.APPEALED: {E.GRANT: S.ALLOWED, E.REFUSE: S.REJECTED},
    S.ALLOWED: {E.PAY_FEE: S.REGISTERED},
    S.REGISTERED: {E.LAPSE: S.EXPIRED},
}

# 実用新案: 実体審査をせずに登録する
UTILITY_MODEL_TRANSITIONS: dict[ApplicationState, dict[Event, ApplicationState]] = {
    S.FILED: {E.REGISTER: S.REGISTERED},
    S.REGISTERED: {E.LAPSE: S.EXPIRED},
}


def transition(
    table: dict[ApplicationState, dict[Event, ApplicationState]],
    state: ApplicationState,
    event: Event,
) -> ApplicationState:
    """遷移の表から、次の状態を返す。表にない組み合わせはエラー。"""
    next_state = table.get(state, {}).get(event)
    if next_state is None:
        raise ValueError(f"{state.value}で{event.value}は起こらない")
    return next_state


def examination_request_deadline(filed_on: date) -> date:
    """出願審査の請求ができる最後の日。"""
    return expiry_date(filed_on, EXAMINATION_REQUEST_YEARS)


@dataclass
class StateMachine:
    """出願の手続き"""

    table: dict[ApplicationState, dict[Event, ApplicationState]]
    state: ApplicationState = ApplicationState.FILED
    history: list[ApplicationState] = field(default_factory=list)

    def fire(self, event: Event) -> ApplicationState:
        next_state = transition(self.table, self.state, event)
        self.history.append(self.state)
        self.state = next_state
        return next_state

    def is_final(self) -> bool:
        return self.state not in self.table
