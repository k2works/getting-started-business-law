from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date
from enum import Enum


@dataclass(frozen=True)
class Message:
    """意思表示の通知"""

    sent_on: date
    arrived_on: date


def effective_on(message: Message) -> date:
    """意思表示が効力を生じる日（到達した日）。"""
    return message.arrived_on


class Validity(Enum):
    """法律行為の効力"""

    VALID = "有効"
    VOID = "無効"
    VOIDABLE = "取り消すことができる"


class Defect(Enum):
    """法律行為の効力を妨げる事情"""

    NO_MENTAL_CAPACITY = ("意思能力がない", Validity.VOID)
    AGAINST_PUBLIC_ORDER = ("公序良俗に反する", Validity.VOID)
    LIMITED_CAPACITY = ("行為能力の制限", Validity.VOIDABLE)
    MISTAKE = ("錯誤", Validity.VOIDABLE)
    FRAUD = ("詐欺", Validity.VOIDABLE)
    DURESS = ("強迫", Validity.VOIDABLE)

    def __init__(self, label: str, validity: Validity) -> None:
        self.label = label
        self.validity = validity


def void_or_voidable(defects: frozenset[Defect]) -> Validity:
    """事情の組から、法律行為の効力を決める。無効が取消しより強い。"""
    validities = {defect.validity for defect in defects}
    for validity in [Validity.VOID, Validity.VOIDABLE]:
        if validity in validities:
            return validity
    return Validity.VALID


class LegalCapacity(Enum):
    """行為能力"""

    FULL = "行為能力者"
    MINOR = "未成年者"
    ADULT_WARD = "成年被後見人"
    UNDER_CURATORSHIP = "被保佐人"
    UNDER_ASSISTANCE = "被補助人"


def is_limited_by_capacity(capacity: LegalCapacity, consented: bool) -> bool:
    """行為能力の制限によって取り消すことができるか（日用品の購入などは扱わない）。"""
    if capacity is LegalCapacity.FULL:
        return False
    if capacity is LegalCapacity.ADULT_WARD:
        return True
    return not consented


def can_rescind_for_mistake(
    material: bool,
    gross_negligence: bool,
    other_party_knew: bool = False,
    common_mistake: bool = False,
) -> bool:
    """錯誤による取消しができるか。重大な過失があっても、例外の 2 つなら取り消せる。"""
    if not material:
        return False
    return not gross_negligence or other_party_knew or common_mistake


class ContractState(Enum):
    """契約の状態"""

    OFFERED = "申込み"
    CONCLUDED = "成立"
    IN_DEFAULT = "履行遅滞"
    DEMANDED = "催告済み"
    IMPOSSIBLE = "履行不能"
    PERFORMED = "履行済み"
    RESCINDED = "取消し"
    TERMINATED = "解除"


class ContractEvent(Enum):
    """契約の出来事"""

    ACCEPT = "承諾の到達"
    PERFORM = "履行"
    MISS_DUE_DATE = "履行期の経過"
    DEMAND = "履行の催告"
    BECOME_IMPOSSIBLE = "履行ができなくなる"
    RESCIND = "取消しの意思表示"
    TERMINATE = "解除の意思表示"


_S = ContractState
_E = ContractEvent
_OPEN = [_S.CONCLUDED, _S.IN_DEFAULT, _S.DEMANDED, _S.IMPOSSIBLE, _S.PERFORMED]

CONTRACT_TRANSITIONS: dict[_S, dict[_E, _S]] = {
    _S.OFFERED: {_E.ACCEPT: _S.CONCLUDED},
    _S.CONCLUDED: {_E.PERFORM: _S.PERFORMED, _E.MISS_DUE_DATE: _S.IN_DEFAULT},
    _S.IN_DEFAULT: {
        _E.PERFORM: _S.PERFORMED,
        _E.DEMAND: _S.DEMANDED,
        _E.BECOME_IMPOSSIBLE: _S.IMPOSSIBLE,
    },
    _S.DEMANDED: {_E.PERFORM: _S.PERFORMED, _E.TERMINATE: _S.TERMINATED},
    _S.IMPOSSIBLE: {_E.TERMINATE: _S.TERMINATED},
}
for _state in _OPEN:
    CONTRACT_TRANSITIONS.setdefault(_state, {})[_E.RESCIND] = _S.RESCINDED


class ContractError(Exception):
    """契約の出来事の前提（ガード）を満たさない"""


@dataclass
class Contract:
    """契約"""

    defects: frozenset[Defect] = frozenset()
    state: ContractState = ContractState.OFFERED
    concluded_on: date | None = None
    demand_deadline: date | None = None  # 催告で定めた相当の期間の最後の日
    ratified: bool = False
    history: list[ContractEvent] = field(default_factory=list)

    def accept(self, acceptance: Message) -> None:
        self.fire(_E.ACCEPT, effective_on(acceptance))
        self.concluded_on = effective_on(acceptance)

    def demand(self, on: date, deadline: date) -> None:
        self.fire(_E.DEMAND, on)
        self.demand_deadline = deadline

    def ratify(self) -> None:
        """追認する。以後は取り消せない（状態は変えない）。"""
        if void_or_voidable(self.defects) is not Validity.VOIDABLE:
            raise ContractError("取り消すことができる契約ではない")
        self.ratified = True

    def fire(self, event: ContractEvent, on: date) -> ContractState:
        next_state = CONTRACT_TRANSITIONS.get(self.state, {}).get(event)
        if next_state is None:
            raise ContractError(f"{self.state.value}で{event.value}はできない")
        guard = GUARDS.get(event)
        reason = guard(self, on) if guard else None
        if reason:
            raise ContractError(reason)
        self.history.append(event)
        self.state = next_state
        return next_state

    def must_restore(self) -> bool:
        """各当事者が原状回復の義務を負うか。"""
        return self.state in (_S.RESCINDED, _S.TERMINATED)


def _acceptable(contract: Contract, on: date) -> str | None:
    if void_or_voidable(contract.defects) is Validity.VOID:
        return "無効な契約は効力を生じない"
    return None


def _rescindable(contract: Contract, on: date) -> str | None:
    if void_or_voidable(contract.defects) is not Validity.VOIDABLE:
        return "取り消す原因がない"
    if contract.ratified:
        return "追認した契約は取り消せない"
    return None


def _terminable(contract: Contract, on: date) -> str | None:
    deadline = contract.demand_deadline
    if contract.state is _S.DEMANDED and deadline is not None and on <= deadline:
        return "催告で定めた期間が過ぎていない"
    return None


GUARDS: dict[ContractEvent, Callable[[Contract, date], str | None]] = {
    _E.ACCEPT: _acceptable,
    _E.RESCIND: _rescindable,
    _E.TERMINATE: _terminable,
}
