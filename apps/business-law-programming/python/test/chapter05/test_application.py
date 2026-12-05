from datetime import date

import pytest

from lib.chapter05.application import (
    PATENT_TRANSITIONS,
    UTILITY_MODEL_TRANSITIONS,
    ApplicationState,
    Event,
    StateMachine,
    examination_request_deadline,
    transition,
)

S = ApplicationState
E = Event


def test_審査請求をすると審査に進む() -> None:
    assert transition(PATENT_TRANSITIONS, S.FILED, E.REQUEST_EXAMINATION) is S.EXAMINING


def test_審査請求をせずに期間が過ぎると取り下げたものとみなされる() -> None:
    assert transition(PATENT_TRANSITIONS, S.FILED, E.LAPSE) is S.WITHDRAWN


def test_同じ期間の経過でも状態によって行き先が違う() -> None:
    assert transition(PATENT_TRANSITIONS, S.REFUSED, E.LAPSE) is S.REJECTED
    assert transition(PATENT_TRANSITIONS, S.REGISTERED, E.LAPSE) is S.EXPIRED


def test_審査請求の前に特許料は納められない() -> None:
    with pytest.raises(ValueError, match="出願中で特許料の納付は起こらない"):
        transition(PATENT_TRANSITIONS, S.FILED, E.PAY_FEE)


def test_審査請求の最後の日は出願の3年後の同じ日() -> None:
    assert examination_request_deadline(date(2025, 4, 1)) == date(2028, 4, 1)


def test_補正して特許になり登録される手続き() -> None:
    machine = StateMachine(PATENT_TRANSITIONS)
    for event in (
        E.REQUEST_EXAMINATION,
        E.NOTIFY_REASON,
        E.AMEND,
        E.GRANT,
        E.PAY_FEE,
    ):
        machine.fire(event)
    assert machine.state is S.REGISTERED
    assert machine.history == [
        S.FILED,
        S.EXAMINING,
        S.REASON_NOTIFIED,
        S.EXAMINING,
        S.ALLOWED,
    ]


def test_拒絶査定に不服審判で争い特許になる手続き() -> None:
    machine = StateMachine(PATENT_TRANSITIONS)
    for event in (E.REQUEST_EXAMINATION, E.NOTIFY_REASON, E.REFUSE, E.APPEAL):
        machine.fire(event)
    assert machine.fire(E.GRANT) is S.ALLOWED


def test_起こらない出来事では状態も履歴も変わらない() -> None:
    machine = StateMachine(PATENT_TRANSITIONS)
    with pytest.raises(ValueError):
        machine.fire(E.GRANT)
    assert machine.state is S.FILED
    assert machine.history == []


def test_取下げと拒絶の確定と消滅は終わりの状態() -> None:
    finals = [s for s in S if StateMachine(PATENT_TRANSITIONS, s).is_final()]
    assert finals == [S.WITHDRAWN, S.REJECTED, S.EXPIRED]


def test_実用新案は審査請求なしで登録される() -> None:
    machine = StateMachine(UTILITY_MODEL_TRANSITIONS)
    assert machine.fire(E.REGISTER) is S.REGISTERED
    with pytest.raises(ValueError, match="登録で審査請求は起こらない"):
        machine.fire(E.REQUEST_EXAMINATION)
