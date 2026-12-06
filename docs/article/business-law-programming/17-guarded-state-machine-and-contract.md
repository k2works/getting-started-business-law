---
type: Article
title: "第 17 章: ガードのある状態機械で契約の成立から解除までを追う"
description: "申込みと承諾の到達、無効と取消し、制限行為能力者・錯誤・詐欺・強迫、追認、催告による解除と原状回復を題材に、出来事ごとの前提（ガード）を関数にして状態機械に持たせる。"
tags: [article,business-law-programming,python]
status: draft
generated: { by: claude-code, at: 2026-12-06T00:00:00Z }
---

# 第 17 章: ガードのある状態機械で契約の成立から解除までを追う

## 17.1 この章の地図

第 4 部では、会社が外の相手と結ぶ **契約** を扱います。最初は、契約の一生です。申込みに承諾が届いて契約が成立し、約束どおりに履行されれば終わります。履行されなければ、催告をして解除します。契約に欠陥（詐欺や錯誤など）があれば、取り消せます。

第 5 章では出願を、第 12 章では設立の手続きを状態機械にしました。第 12 章では、前提の検査を `_check` の 1 つのメソッドに書きました。この章では、前提を **出来事ごとのガード（関数）** に分け、表で出来事と結び付けます。ガードは、状態機械図の矢印に付く `[条件]` にあたります。

| 項目 | 内容 |
| :--- | :--- |
| 経営法務の題材 | 契約の成立（申込みと承諾、到達主義）、無効（意思能力・公序良俗）と取消し（制限行為能力者・錯誤・詐欺・強迫）、追認、債務不履行（履行遅滞・履行不能）と解除、原状回復 |
| 新しく使う Python | 新出なし（第 5 章の遷移の表、第 12 章の独自の例外の復習）。関数を値として辞書に入れる（`dict[ContractEvent, Callable[...]]`） |
| 新しく使うモデリング | ガード（遷移の前提）を持つ状態機械。内部遷移（状態を変えない出来事） |
| 完成形 | `Contract`「契約」、`ContractState`・`ContractEvent`、`Defect`「法律行為の効力を妨げる事情」、`Validity`「法律行為の効力」、`LegalCapacity`「行為能力」、`void_or_voidable`・`can_rescind_for_mistake` |
| ファイル | 実装: `lib/chapter17/contract.py`／テスト: `test/chapter17/`（自分で書くときは `practice/chapter17/`） |
| 前提 | 第 5 章（状態機械）、第 12 章（独自の例外） |

### 用語とコードの対応

| 経営法務の言葉 | 意味 | コードの名前 |
| :--- | :--- | :--- |
| 申込みと承諾 | 契約の内容を示して締結を申し入れる意思表示と、それに応じる意思表示 | `ContractState.OFFERED`、`ContractEvent.ACCEPT` |
| 到達主義 | 意思表示は、相手方に届いた時から効力を生じる | `Message`、`effective_on` |
| 無効 | 初めから効力がない | `Validity.VOID` |
| 取消し | 取り消すまでは有効で、取り消すと初めから無効だったことになる | `Validity.VOIDABLE`、`ContractEvent.RESCIND` |
| 追認 | 取り消すことができる行為を、取り消さないと決めること | `Contract.ratify` |
| 履行遅滞・履行不能 | 履行の期限を過ぎても履行しない／履行ができなくなる | `IN_DEFAULT`・`IMPOSSIBLE` |
| 解除 | 債務不履行を理由に、一方の意思表示で契約をなくすこと | `ContractEvent.TERMINATE` |
| 原状回復 | 受け取ったものを返し、契約の前の状態に戻すこと | `Contract.must_restore` |

## 17.2 予想する

架空技研が、取引先 C5 に部品を売る契約を結びます。

1. C5 が、3 月 30 日に承諾の通知を発送し、4 月 1 日に届きました。契約は何日に成立しますか
2. 契約が、詐欺によるものであり、しかも公序良俗に反するものでした。この契約は、無効ですか、取り消すことができますか
3. 未成年者が、法定代理人の同意なしに契約しました。取り消せますか。同意があったらどうですか。成年被後見人が、成年後見人の同意を得て契約したらどうですか
4. 架空技研の担当者が、重大な過失で錯誤に陥って契約しました。取り消せますか。相手方が錯誤を知っていたらどうですか
5. C5 が、履行期を過ぎても代金を払いません。架空技研は 5 月 7 日に催告し、5 月 21 日までに払うよう求めました。5 月 21 日に解除できますか。5 月 22 日ならどうですか
6. 錯誤による契約を、取り消せることを知った後に追認しました。その後で取り消せますか
7. **図を描く**: 契約の状態機械図を描いてください。状態は「申込み」から「解除」「取消し」まで、矢印には出来事の名前と、前提があれば `[前提]` を付けます

図の枠の例です。

<!-- diagram: manual -->
```plantuml
@startuml
state "申込み" as OFFERED
state "成立" as CONCLUDED
state "解除" as TERMINATED
[*] --> OFFERED
OFFERED --> CONCLUDED : 承諾の到達
CONCLUDED --> TERMINATED : ? [?]
@enduml
```

## 17.3 契約の一生

### 成立と到達主義

契約は、申込みに対して相手方が承諾をしたときに成立します。法令に特別の定めがある場合を除き、書面などの方式は要りません（民法 第 522 条。2026 年 12 月 6 日に、民法の条文で確かめました。以下同じ）。

意思表示は、その通知が相手方に **到達した時** から効力を生じます（第 97 条 第 1 項）。承諾も意思表示なので、承諾が届いた日に契約が成立します。発送した日ではありません。

### 無効と取消し

契約に欠陥があると、効力が妨げられます。欠陥の重さで、2 つに分かれます。

| 効力 | 意味 | 事情 | 条文 |
| :--- | :--- | :--- | :--- |
| 無効 | 初めから効力がない。誰も主張しなくても、効力はない | 意思能力がない、公序良俗に反する | 第 3 条の 2、第 90 条 |
| 取り消すことができる | 取り消すまでは有効。取り消すと、初めから無効だったことになる | 行為能力の制限、錯誤、詐欺、強迫 | 第 5 条・第 9 条ほか、第 95 条、第 96 条、第 121 条 |

- **無効と取消しの両方の事情があれば、無効** として扱います。この章のモデルの決め方です（「このモデルが成り立たない場面」を参照）
- 取り消せるのは、制限行為能力者・瑕疵ある意思表示をした者と、その代理人・承継人などに限られます（第 120 条）
- 取り消すことができる行為は、**追認** をすると、以後は取り消せません（第 122 条）。追認は、取消しの原因となっていた状況が消滅し、取消権を持つことを知った後にしなければ、効力を生じません（第 124 条）

### 行為能力の制限

制限行為能力者は、4 種類です。

| 種類 | 取り消すことができる行為 | 条文 |
| :--- | :--- | :--- |
| 未成年者 | 法定代理人の同意を得ない行為（単に権利を得る行為などを除く） | 第 5 条 |
| 成年被後見人 | 同意の有無にかかわらず、すべての行為（日用品の購入など日常生活に関する行為を除く） | 第 9 条 |
| 被保佐人 | 保佐人の同意が要る行為で、同意を得ないもの | 第 13 条 |
| 被補助人 | 補助人の同意が要ると定められた行為で、同意を得ないもの | 第 17 条 |

### 錯誤

錯誤による意思表示は、その錯誤が、法律行為の目的と取引上の社会通念に照らして **重要なもの** であれば、取り消せます（第 95 条 第 1 項）。ただし、表意者に **重大な過失** があれば、取り消せません。例外が 2 つあります（同条 第 3 項）。

1. 相手方が、表意者に錯誤があることを知り、又は重大な過失によって知らなかったとき
2. 相手方が、表意者と同一の錯誤に陥っていたとき

### 債務不履行と解除

| 場面 | 解除の前提 | 条文 |
| :--- | :--- | :--- |
| 履行遅滞 | 相当の期間を定めて催告し、その期間内に履行がない（不履行が軽微なときを除く） | 第 541 条 |
| 履行不能 | 催告は要らない | 第 542 条 |

解除をすると、各当事者は、相手方を **原状に復させる義務** を負います（第 545 条 第 1 項）。取り消された契約で給付を受けた者も、原状回復の義務を負います（第 121 条の 2 第 1 項）。

### 状態機械と前提

状態機械図の矢印に、前提を `[ ]` で書き添えると、次のようになります。手で描いた図です。

<!-- diagram: manual -->
```plantuml
@startuml
state "申込み" as OFFERED
state "成立" as CONCLUDED
state "履行遅滞" as IN_DEFAULT
state "催告済み" as DEMANDED
state "履行不能" as IMPOSSIBLE
state "解除" as TERMINATED
state "取消し" as RESCINDED
[*] --> OFFERED
OFFERED --> CONCLUDED : 承諾の到達 [無効の事情がない]
CONCLUDED --> IN_DEFAULT : 履行期の経過
IN_DEFAULT --> DEMANDED : 履行の催告
IN_DEFAULT --> IMPOSSIBLE : 履行ができなくなる
DEMANDED --> TERMINATED : 解除の意思表示 [催告で定めた期間が過ぎた]
IMPOSSIBLE --> TERMINATED : 解除の意思表示
CONCLUDED --> RESCINDED : 取消しの意思表示 [取り消す原因があり、追認していない]
CONCLUDED --> CONCLUDED : 追認
@enduml
```

- **ガード** は、出来事が起きたときに遷移してよいかを決める条件です。表に矢印があっても、ガードが偽なら遷移しません
- **追認は、状態を変えない出来事** です。成立のまま、「取り消せない」という性質だけが変わります。図では、自分に戻る矢印で描きます

## 17.4 ドメインモデル

### Red: 到達と効力のテストを書く

`practice/chapter17/test_contract.py` に書きます。

<!-- replay: set practice/chapter17/test_contract.py -->
```python
from datetime import date

from practice.chapter17.contract import (
    Defect,
    Message,
    Validity,
    effective_on,
    void_or_voidable,
)

ACCEPTANCE = Message(sent_on=date(2026, 3, 30), arrived_on=date(2026, 4, 1))


def test_意思表示は到達した日に効力を生じる() -> None:
    assert effective_on(ACCEPTANCE) == date(2026, 4, 1)


def test_無効が取消しより強い() -> None:
    both = frozenset({Defect.FRAUD, Defect.AGAINST_PUBLIC_ORDER})
    assert void_or_voidable(both) is Validity.VOID
    assert void_or_voidable(frozenset({Defect.DURESS})) is Validity.VOIDABLE
    assert void_or_voidable(frozenset()) is Validity.VALID
```

<!-- replay: run -->
```text
ModuleNotFoundError
```

### Green: 意思表示と効力

<!-- replay: set practice/chapter17/contract.py -->
```python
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
```

<!-- replay: run -->
```text
2 passed
```

- **通知は、発送した日と到達した日を持つ値オブジェクト**: 効力を生じる日を決めるのは、`effective_on` の 1 か所です
- **事情は、名前と効力の組を持つ列挙型**: 第 12 章の設立の方法と同じ形です。「詐欺なら取り消せる」という知識が、表（列挙型の定義）にあります
- **無効が取消しより強い**: `void_or_voidable` は、強い順に並べた効力を前から確かめ、最初に見つかったものを返します。事情の集合の順は関係しません

### Red: 契約の状態機械のテストを書く

`import` の行を書き換えて、テストを足します。

<!-- replay: imports practice/chapter17/test_contract.py -->
```python
from datetime import date

import pytest

from practice.chapter17.contract import (
    Contract,
    ContractError,
    ContractEvent,
    ContractState,
    Defect,
    Message,
    Validity,
    effective_on,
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
```

<!-- replay: add practice/chapter17/test_contract.py -->
```python
def test_承諾が到達した日に契約が成立する() -> None:
    contract = concluded()
    assert contract.state is S.CONCLUDED
    assert contract.concluded_on == date(2026, 4, 1)


def test_詐欺による契約は取り消せて原状回復の義務を負う() -> None:
    contract = concluded(frozenset({Defect.FRAUD}))
    assert contract.must_restore() is False
    contract.fire(E.RESCIND, DAY)
    assert contract.state is S.RESCINDED
    assert contract.must_restore() is True


def test_追認した契約は取り消せない() -> None:
    contract = concluded(frozenset({Defect.MISTAKE}))
    contract.ratify()
    assert contract.state is S.CONCLUDED
    with pytest.raises(ContractError, match="追認した契約は取り消せない"):
        contract.fire(E.RESCIND, DAY)


def test_催告の期間が過ぎてから解除できる() -> None:
    contract = concluded()
    contract.fire(E.MISS_DUE_DATE, date(2026, 5, 1))
    contract.demand(date(2026, 5, 7), deadline=date(2026, 5, 21))
    with pytest.raises(ContractError, match="催告で定めた期間が過ぎていない"):
        contract.fire(E.TERMINATE, date(2026, 5, 21))
    assert contract.fire(E.TERMINATE, date(2026, 5, 22)) is S.TERMINATED
    assert contract.must_restore() is True
```

<!-- replay: run -->
```text
ImportError: cannot import name 'Contract'
```

### Green: ガードを持つ状態機械

末尾に足します。

<!-- replay: add practice/chapter17/contract.py -->
```python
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
```

<!-- replay: run -->
```text
6 passed
```

- **取消しの矢印は、ループで足す**: 取消しは、成立から履行済みまでの、どの状態からもできます。5 本の矢印を表に書き並べず、`for` で足します。`setdefault` は、表に状態の行がなければ空の辞書を作ってから返します（履行済みの行は、ここで初めてできます）
- **ガードは、契約と日付を受け取り、遷移できない理由を返す関数**: 遷移できるときは `None` を返します。理由を文字列で返すので、`fire` はそれをそのまま例外の文にできます
- **`GUARDS` は、出来事からガードへの辞書**: 関数も値なので、辞書に入れられます。型は `Callable[[Contract, date], str | None]`（契約と日付を受け取り、文字列か `None` を返す関数）です。ガードのない出来事は、辞書にありません（`GUARDS.get(event)` が `None`）
- **第 12 章の `_check` との違い**: 第 12 章は、出来事ごとの `if` を 1 つのメソッドに並べました。この章は、出来事ごとに関数を分け、表で結び付けます。出来事を足すときは、表に 1 行足せば、`fire` は変わりません
- **追認と催告は、メソッドで包む**: `ratify` は状態を変えず、`ratified` だけを変えます（内部遷移）。`demand` は、出来事を起こしてから、催告で定めた期間の最後の日を覚えます
- `fire` が日付 `on` を受け取るのは、解除のガードが「催告で定めた期間を過ぎたか」を確かめるためです。期間の最後の日（`demand_deadline`）は、その日を含みます。翌日から解除できます

完成形のテストには、ここまでの 6 件に加えて、無効な契約を成立に進めないこと、行為能力の制限（6 つの組み合わせ）、錯誤の重大な過失と 2 つの例外、取り消す原因がない場合、取り消す原因がなければ追認もないこと、履行不能による解除、催告の前の解除、終わった後の遷移、事情の属性のテストがあります。行為能力と錯誤の判定（`is_limited_by_capacity`・`can_rescind_for_mistake`）は、17.3 の表と箇条書きを、そのまま `if` にした関数です。`lib/chapter17/contract.py` を読んでください。章全体のテストは次のとおりです。

```bash
uv run pytest test/chapter17
```

```text
20 passed
```

## 17.5 データモデル

この章では、表を足しません。契約の表は、次の第 18 章で、契約の種類・債権・保証と一緒に作ります。

契約の状態を表に持たせるなら、第 12 章の練習問題と同じく、状態の列を上書きせず、**出来事の履歴**（どの契約で、何日に、どの出来事があったか）の表にします。取消しは「初めから無効だったことになる」ので、状態の列を上書きすると、取り消す前に何があったかが失われます。

## 17.6 予想の答え合わせ

次の内容を `practice/chapter17/answer.py` に保存して、`uv run python -m practice.chapter17.answer` で実行します。

```python
from datetime import date

from lib.chapter17.contract import (
    Contract,
    ContractError,
    ContractEvent,
    Defect,
    LegalCapacity,
    Message,
    can_rescind_for_mistake,
    is_limited_by_capacity,
    void_or_voidable,
)

E = ContractEvent
contract = Contract()
contract.accept(Message(date(2026, 3, 30), date(2026, 4, 1)))
print(contract.concluded_on)
print(void_or_voidable(frozenset({Defect.FRAUD, Defect.AGAINST_PUBLIC_ORDER})).value)
print(
    is_limited_by_capacity(LegalCapacity.MINOR, consented=False),
    is_limited_by_capacity(LegalCapacity.MINOR, consented=True),
    is_limited_by_capacity(LegalCapacity.ADULT_WARD, consented=True),
)
print(
    can_rescind_for_mistake(True, gross_negligence=True),
    can_rescind_for_mistake(True, gross_negligence=True, other_party_knew=True),
)
contract.fire(E.MISS_DUE_DATE, date(2026, 5, 1))
contract.demand(date(2026, 5, 7), deadline=date(2026, 5, 21))
for day in [date(2026, 5, 21), date(2026, 5, 22)]:
    try:
        print(day, contract.fire(E.TERMINATE, day).value)
    except ContractError as error:
        print(day, error)
mistaken = Contract(frozenset({Defect.MISTAKE}))
mistaken.accept(Message(date(2026, 4, 1), date(2026, 4, 1)))
mistaken.ratify()
try:
    mistaken.fire(E.RESCIND, date(2026, 6, 1))
except ContractError as error:
    print(error)
```

```text
2026-04-01
無効
True False True
False True
2026-05-21 催告で定めた期間が過ぎていない
2026-05-22 解除
追認した契約は取り消せない
```

- 1 つ目の問い: 4 月 1 日です。承諾が到達した日に成立します。発送した 3 月 30 日ではありません
- 2 つ目の問い: 無効です。無効の事情があれば、取り消すまでもなく、初めから効力がありません
- 3 つ目の問い: 未成年者は、同意がなければ取り消せ、同意があれば取り消せません。成年被後見人は、同意があっても取り消せます
- 4 つ目の問い: 重大な過失があれば、取り消せません。相手方が錯誤を知っていれば、取り消せます
- 5 つ目の問い: 5 月 21 日は、催告で定めた期間の中なので、解除できません。5 月 22 日に解除できます
- 6 つ目の問い: 取り消せません。追認した後は、取り消すことができない行為になります

状態機械図とクラス図は、遷移の表と実装から生成したものです。

<!-- diagram: ch17-contract -->
```plantuml
@startuml
title 契約の成立から解除まで（第 17 章）
state "OFFERED「申込み」" as OFFERED
state "CONCLUDED「成立」" as CONCLUDED
state "IN_DEFAULT「履行遅滞」" as IN_DEFAULT
state "DEMANDED「催告済み」" as DEMANDED
state "IMPOSSIBLE「履行不能」" as IMPOSSIBLE
state "PERFORMED「履行済み」" as PERFORMED
state "RESCINDED「取消し」" as RESCINDED
state "TERMINATED「解除」" as TERMINATED
[*] --> OFFERED
OFFERED --> CONCLUDED : 承諾の到達
CONCLUDED --> PERFORMED : 履行
CONCLUDED --> IN_DEFAULT : 履行期の経過
CONCLUDED --> RESCINDED : 取消しの意思表示
IN_DEFAULT --> PERFORMED : 履行
IN_DEFAULT --> DEMANDED : 履行の催告
IN_DEFAULT --> IMPOSSIBLE : 履行ができなくなる
IN_DEFAULT --> RESCINDED : 取消しの意思表示
DEMANDED --> PERFORMED : 履行
DEMANDED --> TERMINATED : 解除の意思表示
DEMANDED --> RESCINDED : 取消しの意思表示
IMPOSSIBLE --> TERMINATED : 解除の意思表示
IMPOSSIBLE --> RESCINDED : 取消しの意思表示
PERFORMED --> RESCINDED : 取消しの意思表示
@enduml
```

<!-- diagram: ch17-contract-class -->
```plantuml
@startuml
title 契約と効力を妨げる事情（第 17 章）
hide empty members
class "Contract「契約」" as Contract {
  + state: ContractState
  + concluded_on: date | None
  + demand_deadline: date | None
  + ratified: bool
  + history: list[ContractEvent]
  + accept(acceptance: Message): None
  + demand(on: date, deadline: date): None
  + ratify(): None
  + fire(event: ContractEvent, on: date): ContractState
  + must_restore(): bool
}
enum "Defect「法律行為の効力を妨げる事情」" as Defect {
  NO_MENTAL_CAPACITY「意思能力がない」
  AGAINST_PUBLIC_ORDER「公序良俗に反する」
  LIMITED_CAPACITY「行為能力の制限」
  MISTAKE「錯誤」
  FRAUD「詐欺」
  DURESS「強迫」
}
enum "Validity「法律行為の効力」" as Validity {
  VALID「有効」
  VOID「無効」
  VOIDABLE「取り消すことができる」
}
Contract --> "*" Defect : defects
@enduml
```

見比べる観点です。

- **取消しの矢印の多さ**: 成立・履行遅滞・催告済み・履行不能・履行済みの 5 つから、取消しへの矢印が出ています。手で描いた図では、1 本にまとめたかもしれません。生成した図は表をそのまま描くので、ループで足した 5 本が並びます。UML では、5 つの状態を **複合状態**（「有効な契約」）で囲み、そこから 1 本を出す描き方もあります
- **ガードと内部遷移は、生成した図に出ない**: 遷移の表は「状態 × 出来事 → 次の状態」だけを持ちます。ガードは `GUARDS` に、追認は `ratify` メソッドにあるので、図には現れません。17.3 の手で描いた図と並べると、表に何があり、何がないかが分かります
- **効力はクラスの属性ではない**: クラス図の `Contract` は、事情（`Defect`）の集合を持ち、効力（`Validity`）を持ちません。効力は、事情から `void_or_voidable` で導きます。持たせると、事情と効力が食い違うことができてしまいます

## 17.7 規則で言うと

1. **遷移の前提は、出来事ごとのガード関数にして、表で結び付ける。** `fire` は、表を引き、ガードを呼び、通ったときだけ状態を変える
2. **ガードは、遷移できない理由を返す。** 理由を例外の文にするので、なぜ止まったかが呼び出す側に伝わる
3. **状態を変えない出来事（追認）は、性質の値を変える。** 状態を増やさない

| 混同しやすい点 | モデルの違い |
| :--- | :--- |
| 無効と取消し | 効力の値の違いです。無効は成立に進めず、取消しは成立した後に、取消しの出来事で取消しの状態に移ります |
| 取消しと解除 | 出来事を起こせる前提の違いです。取消しは契約の成立の時の欠陥（事情）、解除は成立した後の債務不履行（催告の期間の経過か履行不能）が前提です。どちらも原状回復の義務を生みます |
| 履行遅滞と履行不能 | 状態の違いです。解除の前に、履行遅滞は催告を経る（催告済みの状態を通る）、履行不能は経ない |
| 発信と到達 | 通知の 2 つの日付の、どちらで効力を生じるかの違いです。民法の原則は到達です |
| 未成年者と成年被後見人 | 取消しの判定の違いです。未成年者は同意の有無で決まり、成年被後見人は同意があっても取り消せます |

**このモデルが成り立たない場面**: 無効と取消しの両方の事情がある場合に、取消しを選んで主張できるかは、この記事の決め方では扱いません（この記事では無効を優先します）。取消権の期間の制限（第 126 条）は、第 19 章で扱います。追認の要件（取消しの原因となっていた状況の消滅など）、法定追認（第 125 条）、第三者の詐欺、善意の第三者への対抗、心裡留保・虚偽表示、代理、催告による解除の「軽微な不履行」の例外、履行不能のうち一部不能や、催告をしても見込みがない場合（第 542 条の各号）、債権者の責めに帰すべき事由による不履行、同時履行の抗弁、損害賠償は扱いません。日用品の購入などの例外も扱いません。被保佐人と被補助人の行為は、同意が要る行為だとして扱います。

## 17.8 練習問題

| 種類 | 問題 |
| :--- | :--- |
| 想起 | 本文を閉じて、無効の事情 2 つと、取り消すことができる事情 4 つを書いてください |
| 生成 | 不履行が軽微なら催告をしても解除できないとするガード `_terminable_unless_minor(contract: Contract, on: date, minor: bool) -> str \| None` を、テストから書いてください |
| 交互 | 第 12 章の `_check` と、この章の `GUARDS` を比べて、出来事を 1 つ足すときに変えるところの違いを説明してください |
| 図 | 成立・履行遅滞・催告済み・履行不能・履行済みを、複合状態「有効な契約」で囲んだ状態機械図を描いてください。取消しの矢印は 1 本にします |

??? note "解答（先に自分で取り組んでから、開いてください）"

    **想起**: 無効は、意思能力がない・公序良俗に反する。取り消すことができるのは、行為能力の制限・錯誤・詐欺・強迫です。`Defect` の定義と見比べてください。

    **生成**:

    ```python
    from datetime import date

    from lib.chapter17.contract import Contract, ContractEvent, Message, _terminable


    def _terminable_unless_minor(contract: Contract, on: date, minor: bool) -> str | None:
        if minor:
            return "不履行が軽微"
        return _terminable(contract, on)


    def test_軽微な不履行では解除できない() -> None:
        contract = Contract()
        contract.accept(Message(date(2026, 4, 1), date(2026, 4, 1)))
        contract.fire(ContractEvent.MISS_DUE_DATE, date(2026, 5, 1))
        contract.demand(date(2026, 5, 7), deadline=date(2026, 5, 21))
        assert _terminable_unless_minor(contract, date(2026, 5, 22), True) == "不履行が軽微"
        assert _terminable_unless_minor(contract, date(2026, 5, 22), False) is None
    ```

    **交互**: 第 12 章は、`_check` に `if event is ...` の分岐を足します。この章は、ガードの関数を書き、`GUARDS` に 1 行足します。`fire` は変わりません。

    **図**:

    <!-- diagram: manual -->
    ```plantuml
    @startuml
    state "申込み" as OFFERED
    state "有効な契約" as VALID {
      state "成立" as CONCLUDED
      state "履行遅滞" as IN_DEFAULT
      state "催告済み" as DEMANDED
      state "履行不能" as IMPOSSIBLE
      state "履行済み" as PERFORMED
      [*] --> CONCLUDED
      CONCLUDED --> PERFORMED : 履行
      CONCLUDED --> IN_DEFAULT : 履行期の経過
      IN_DEFAULT --> DEMANDED : 履行の催告
      IN_DEFAULT --> IMPOSSIBLE : 履行ができなくなる
    }
    state "取消し" as RESCINDED
    state "解除" as TERMINATED
    [*] --> OFFERED
    OFFERED --> VALID : 承諾の到達
    VALID --> RESCINDED : 取消しの意思表示
    DEMANDED --> TERMINATED : 解除の意思表示
    IMPOSSIBLE --> TERMINATED : 解除の意思表示
    @enduml
    ```

## 17.9 振り返り・まとめ

- 予想の 5 で、催告で定めた期間の最後の日を、期間の中に数えましたか。「5 月 21 日までに」は、21 日を含みます
- 予想の 7 で、追認を状態として描きましたか。状態にすると、「追認済み」からの矢印（履行・履行期の経過など）を、成立と同じだけ描くことになります

この章では、次のことをしました。

- 契約の一生を状態機械にし、出来事ごとの前提をガード関数にして、表で結び付けた
- 無効と取消しを、事情（列挙型）から導く効力にした
- 状態を変えない出来事（追認）を、性質の値の変化として扱った

次の第 18 章では、契約の **種類** を扱います。13 種類の典型契約を、有償か無償か、双務か片務か、諾成か要物か、という分類の軸で整理し、債権と保証の関連と多重度を、クラス図と ER 図で描きます。
