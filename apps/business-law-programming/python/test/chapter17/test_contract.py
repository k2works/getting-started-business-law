from datetime import date

import pytest

from lib.chapter17.contract import (
    CONTRACT_TRANSITIONS,
    Contract,
    ContractError,
    ContractEvent,
    ContractState,
    Defect,
    LegalCapacity,
    Message,
    Validity,
    can_rescind_for_mistake,
    effective_on,
    is_limited_by_capacity,
    void_or_voidable,
)

E = ContractEvent
S = ContractState
DAY = date(2026, 4, 1)
ACCEPTANCE = Message(sent_on=date(2026, 3, 30), arrived_on=date(2026, 4, 1))


def concluded(defects: frozenset[Defect] = frozenset()) -> Contract:
    contract = Contract(defects)
    contract.accept(ACCEPTANCE)
    return contract


def test_意思表示は到達した日に効力を生じる() -> None:
    assert effective_on(ACCEPTANCE) == date(2026, 4, 1)


def test_承諾が到達した日に契約が成立する() -> None:
    contract = concluded()
    assert contract.state is S.CONCLUDED
    assert contract.concluded_on == date(2026, 4, 1)


def test_無効が取消しより強い() -> None:
    both = frozenset({Defect.FRAUD, Defect.AGAINST_PUBLIC_ORDER})
    assert void_or_voidable(both) is Validity.VOID
    assert void_or_voidable(frozenset({Defect.DURESS})) is Validity.VOIDABLE
    assert void_or_voidable(frozenset()) is Validity.VALID


def test_無効な契約は成立に進めない() -> None:
    contract = Contract(frozenset({Defect.NO_MENTAL_CAPACITY}))
    with pytest.raises(ContractError, match="無効な契約は効力を生じない"):
        contract.accept(ACCEPTANCE)
    assert contract.state is S.OFFERED


@pytest.mark.parametrize(
    ("capacity", "consented", "expected"),
    [
        (LegalCapacity.FULL, False, False),
        (LegalCapacity.MINOR, False, True),
        (LegalCapacity.MINOR, True, False),
        (LegalCapacity.ADULT_WARD, True, True),
        (LegalCapacity.UNDER_CURATORSHIP, False, True),
        (LegalCapacity.UNDER_ASSISTANCE, True, False),
    ],
)
def test_行為能力の制限による取消し(
    capacity: LegalCapacity, consented: bool, expected: bool
) -> None:
    assert is_limited_by_capacity(capacity, consented) is expected


def test_重大な過失による錯誤は例外のときだけ取り消せる() -> None:
    assert can_rescind_for_mistake(True, False) is True
    assert can_rescind_for_mistake(False, False) is False
    assert can_rescind_for_mistake(True, True) is False
    assert can_rescind_for_mistake(True, True, other_party_knew=True) is True
    assert can_rescind_for_mistake(True, True, common_mistake=True) is True


def test_詐欺による契約は取り消せて原状回復の義務を負う() -> None:
    contract = concluded(frozenset({Defect.FRAUD}))
    assert contract.must_restore() is False
    contract.fire(E.RESCIND, DAY)
    assert contract.state is S.RESCINDED
    assert contract.must_restore() is True


def test_取り消す原因がなければ取り消せない() -> None:
    contract = concluded()
    with pytest.raises(ContractError, match="取り消す原因がない"):
        contract.fire(E.RESCIND, DAY)


def test_追認した契約は取り消せない() -> None:
    contract = concluded(frozenset({Defect.MISTAKE}))
    contract.ratify()
    assert contract.state is S.CONCLUDED
    with pytest.raises(ContractError, match="追認した契約は取り消せない"):
        contract.fire(E.RESCIND, DAY)


def test_取り消す原因がなければ追認もない() -> None:
    with pytest.raises(ContractError, match="取り消すことができる契約ではない"):
        concluded().ratify()


def test_催告の期間が過ぎてから解除できる() -> None:
    contract = concluded()
    contract.fire(E.MISS_DUE_DATE, date(2026, 5, 1))
    contract.demand(date(2026, 5, 7), deadline=date(2026, 5, 21))
    with pytest.raises(ContractError, match="催告で定めた期間が過ぎていない"):
        contract.fire(E.TERMINATE, date(2026, 5, 21))
    assert contract.fire(E.TERMINATE, date(2026, 5, 22)) is S.TERMINATED
    assert contract.must_restore() is True


def test_履行不能なら催告せずに解除できる() -> None:
    contract = concluded()
    contract.fire(E.MISS_DUE_DATE, DAY)
    contract.fire(E.BECOME_IMPOSSIBLE, DAY)
    assert contract.fire(E.TERMINATE, DAY) is S.TERMINATED
    assert contract.history == [
        E.ACCEPT,
        E.MISS_DUE_DATE,
        E.BECOME_IMPOSSIBLE,
        E.TERMINATE,
    ]


def test_催告の前には解除できない() -> None:
    contract = concluded()
    contract.fire(E.MISS_DUE_DATE, DAY)
    with pytest.raises(ContractError, match="履行遅滞で解除の意思表示はできない"):
        contract.fire(E.TERMINATE, DAY)


def test_履行済みの契約も取り消せるが解除や取消しの後は何もできない() -> None:
    assert E.RESCIND in CONTRACT_TRANSITIONS[S.PERFORMED]
    assert S.RESCINDED not in CONTRACT_TRANSITIONS
    assert S.TERMINATED not in CONTRACT_TRANSITIONS


def test_事情は名前と効力を持つ() -> None:
    assert Defect.MISTAKE.label == "錯誤"
    assert Defect.AGAINST_PUBLIC_ORDER.validity is Validity.VOID
