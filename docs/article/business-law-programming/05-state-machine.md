---
type: Article
title: "第 5 章: 状態機械で出願の手続きを表す"
description: "特許出願の手続き（審査請求・拒絶理由の通知・補正・査定・不服審判・登録・消滅）を題材に、状態と出来事の遷移表を辞書で作り、起こりえない手続きを拒む状態機械にする。実用新案の無審査登録と比べる。"
tags: [article,business-law-programming,python]
status: draft
generated: { by: claude-code, at: 2026-12-05T00:00:00Z }
---

# 第 5 章: 状態機械で出願の手続きを表す

## 5.1 この章の地図

第 1 章のモデルは、出願しただけの発明と、登録された特許権を区別できませんでした。この章では、出願が **どの段階にあるか**（状態）と、**何が起きると次の段階に進むか**（出来事）を、**状態機械** にします。

状態機械は、「今の状態で、この出来事が起きたら、次はこの状態」という **遷移表** で表します。表にない組み合わせ（審査請求の前に特許料を納める、など）は、起こりえない手続きとして拒みます。

| 項目 | 内容 |
| :--- | :--- |
| 経営法務の題材 | 特許出願の手続き（出願・審査請求・拒絶理由の通知・意見書と補正・特許査定と拒絶査定・拒絶査定不服審判・特許料の納付と登録・存続期間の満了）、審査請求の期限、実用新案の無審査登録 |
| 新しく使う Python | 辞書の中に辞書を入れた表（遷移表）、`dict.get` の連鎖、`field(default_factory=list)` |
| 新しく使うモデリング | 状態機械、遷移表、状態機械図 |
| 完成形 | 列挙型 `ApplicationState`「出願の状態」と `Event`「出来事」、遷移表 `PATENT_TRANSITIONS` と `UTILITY_MODEL_TRANSITIONS`、`transition`、`StateMachine`「出願の手続き」 |
| ファイル | 実装: `lib/chapter05/application.py`／テスト: `test/chapter05/test_application.py`（自分で書くときは `practice/chapter05/`） |
| 前提 | 第 2 章（`expiry_date`）、第 3 章（`Enum`、辞書） |

### 用語とコードの対応

| 経営法務の言葉 | 意味 | コードの名前 |
| :--- | :--- | :--- |
| 出願審査の請求 | 実体審査を始めてもらう請求。しないと審査されない | `Event.REQUEST_EXAMINATION` |
| 拒絶理由の通知 | 審査官が、拒絶の理由（第 4 章）を見つけたときに出す通知 | `Event.NOTIFY_REASON` |
| 意見書・補正 | 通知に対して、反論を書いたり、出願の内容を直したりすること | `Event.AMEND` |
| 特許査定・拒絶査定 | 審査の結論。特許するか、拒絶するか | `ApplicationState.ALLOWED`、`REFUSED` |
| 拒絶査定不服審判 | 拒絶査定に不服があるときに、特許庁に見直しを求める審判 | `Event.APPEAL`、`ApplicationState.APPEALED` |
| 設定登録 | 特許料を納めると、特許権が登録される | `Event.PAY_FEE`、`ApplicationState.REGISTERED` |
| 取下げの擬制 | 期限までに審査請求をしないと、出願を取り下げたものとみなされる | `ApplicationState.WITHDRAWN` |

## 5.2 予想する

1. 畳める傘の特許出願（2024 年 2 月 29 日）の、出願審査の請求ができる最後の日はいつですか。請求の期限は「出願の日から 3 年以内」です
2. 畳める傘の出願は、審査請求 → 拒絶理由の通知 → 意見書・補正 → 特許査定 → 特許料の納付、と進みました。最後の状態は何ですか。通ってきた状態を、順に並べてください
3. 別の出願が、拒絶査定を受けた後、不服審判を請求しないまま期間が過ぎました。状態はどうなりますか
4. 傘の骨の留め具（実用新案）の出願で、出願審査の請求をしようとしました。どうなりますか
5. **図を描く**: 特許出願の手続きを、状態機械図で描いてください。状態を角の丸い箱に、出来事を矢印の名前にします。始まり（黒丸）から「出願中」へ矢印を引き、終わりの状態（それ以上どこにも進まない状態）がどれかを考えます

図の枠の例です。

<!-- diagram: manual -->
```plantuml
@startuml
state "出願中" as A
state "?" as B
state "?" as C
[*] --> A
A --> B : ?（出来事）
A --> C : ?（出来事）
@enduml
```

## 5.3 出願から消滅までの手続き

### 特許出願の流れ

特許出願は、次のように進みます（2026 年 12 月 5 日に、特許庁「特許・実用新案とは」と特許法の条文で確かめました）。

1. **出願**: 特許庁に書類を出す。方式（書類の形式）の審査を受ける
2. **出願公開**: 出願の日から 1 年 6 か月たつと、内容が公開される（特許法 第 64 条）
3. **出願審査の請求**: 出願の日から 3 年以内に請求する（第 48 条の 3 第 1 項）。請求しないと、出願を取り下げたものとみなされる（同条 第 4 項）
4. **審査**: 審査官が要件（第 4 章）を調べる。拒絶の理由があれば **拒絶理由の通知** を出し、出願人は **意見書** や **補正** で答える。答えを受けて、もう一度審査する
5. **査定**: 拒絶の理由がなければ **特許査定**、解消しなければ **拒絶査定**
6. **拒絶査定不服審判**: 拒絶査定に不服があれば、査定の謄本が届いてから 3 か月以内に審判を請求できる（第 121 条）。請求しなければ、拒絶が確定する
7. **特許料の納付と設定登録**: 特許査定の謄本が届いてから 30 日以内に、最初の 3 年分の特許料を納めると、登録される（第 108 条・第 66 条）
8. **消滅**: 存続期間（第 2 章）が満了すると、権利は消える

出願公開は、審査の段階と関係なく、時期が来れば起こります。そのため、この章では「状態」ではなく、時期で決まる出来事として扱い、モデルには入れません。

### 状態と出来事

この流れを、**状態**（出願が今どの段階にあるか）と **出来事**（段階を進めるきっかけ）に分けます。

| 状態 | 出来事 | 次の状態 |
| :--- | :--- | :--- |
| 出願中 | 審査請求 | 審査中 |
| 出願中 | 期間の経過 | 取下げ |
| 審査中 | 拒絶理由の通知 | 拒絶理由の通知 |
| 審査中 | 特許すべき旨の査定・審決 | 特許査定 |
| 拒絶理由の通知 | 意見書・補正 | 審査中 |
| 拒絶理由の通知 | 拒絶すべき旨の査定・審決 | 拒絶査定 |
| 拒絶査定 | 拒絶査定不服審判の請求 | 審判中 |
| 拒絶査定 | 期間の経過 | 拒絶の確定 |
| 審判中 | 特許すべき旨の査定・審決 | 特許査定 |
| 審判中 | 拒絶すべき旨の査定・審決 | 拒絶の確定 |
| 特許査定 | 特許料の納付 | 登録 |
| 登録 | 期間の経過 | 消滅 |

この表が、**遷移表** です。2 つのことに気づきます。

- **同じ出来事でも、状態によって行き先が違う**: 「期間の経過」は、出願中なら取下げ、拒絶査定なら拒絶の確定、登録なら消滅です。出来事だけを見ても、次の状態は決まりません
- **表にない組み合わせは、起こりえない**: 出願中に特許料を納めることはできません。表にない組み合わせを拒めば、手続きの順番の誤りを、プログラムが止めてくれます

どの行の「状態」にも出てこない状態（取下げ・拒絶の確定・消滅）は、**終わりの状態** です。

### 実用新案の手続き

実用新案は、実体審査をしません（第 3 章）。出願すると、方式と基礎的要件の審査だけで登録されます。審査請求という出来事が、そもそもありません。

| 状態 | 出来事 | 次の状態 |
| :--- | :--- | :--- |
| 出願中 | 登録 | 登録 |
| 登録 | 期間の経過 | 消滅 |

権利を行使する時に使う「実用新案技術評価書」の請求は、誰でもいつでもでき、状態を変えないので、表に入れません。同じ状態と出来事の列挙型を使い、遷移表だけを替えれば、別の手続きを表せます。

## 5.4 ドメインモデル

### コードの読み方（この章で増えるもの）

| 書き方 | 意味 |
| :--- | :--- |
| `dict[ApplicationState, dict[Event, ApplicationState]]` | 「状態 → （出来事 → 次の状態）」の、辞書の中に辞書がある表 |
| `S = ApplicationState` | 長い名前に、短い別名を付ける（表を読みやすくするため） |
| `table.get(state, {}).get(event)` | 状態の行がなければ空の辞書、出来事の列がなければ `None` |
| `field(default_factory=list)` | インスタンスごとに、新しい空のリストを既定値にする |
| `self.history.append(x)` | リストの末尾に足す |
| `for event in (A, B, C):` | 組の値を、順に 1 つずつ取り出して繰り返す |

### Red: 遷移のテストを書く

`practice/chapter05/test_application.py` を作ります。

<!-- replay: set practice/chapter05/test_application.py -->
```python
from datetime import date

import pytest

from practice.chapter05.application import (
    PATENT_TRANSITIONS,
    ApplicationState,
    Event,
    transition,
)

S = ApplicationState
E = Event


def test_審査請求をすると審査に進む() -> None:
    assert transition(PATENT_TRANSITIONS, S.FILED, E.REQUEST_EXAMINATION) is S.EXAMINING


def test_審査請求の前に特許料は納められない() -> None:
    with pytest.raises(ValueError, match="出願中で特許料の納付は起こらない"):
        transition(PATENT_TRANSITIONS, S.FILED, E.PAY_FEE)
```

<!-- replay: run -->
```text
ModuleNotFoundError: No module named 'practice.chapter05.application'
```

### Green: 遷移表

状態と出来事の列挙型を作り、5.3 の遷移表を、そのまま辞書にします。`transition` は、表を引いて、なければエラーにします。

<!-- replay: set practice/chapter05/application.py -->
```python
from enum import Enum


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
```

<!-- replay: run -->
```text
2 passed
```

遷移表の 1 行が、5.3 の表の同じ状態の行をまとめたものです。`transition` は、遷移表を引数で受け取ります。後で、実用新案の遷移表を渡せるようにするためです。

### 期間の経過と、審査請求の期限

「期間の経過」が状態によって行き先を変えることと、審査請求の期限をテストにします。`import` に `examination_request_deadline` を足します。

<!-- replay: imports practice/chapter05/test_application.py -->
```python
from datetime import date

import pytest

from practice.chapter05.application import (
    PATENT_TRANSITIONS,
    ApplicationState,
    Event,
    examination_request_deadline,
    transition,
)
```

<!-- replay: add practice/chapter05/test_application.py -->
```python
def test_審査請求をせずに期間が過ぎると取り下げたものとみなされる() -> None:
    assert transition(PATENT_TRANSITIONS, S.FILED, E.LAPSE) is S.WITHDRAWN


def test_同じ期間の経過でも状態によって行き先が違う() -> None:
    assert transition(PATENT_TRANSITIONS, S.REFUSED, E.LAPSE) is S.REJECTED
    assert transition(PATENT_TRANSITIONS, S.REGISTERED, E.LAPSE) is S.EXPIRED


def test_審査請求の最後の日は出願の3年後の同じ日() -> None:
    assert examination_request_deadline(date(2025, 4, 1)) == date(2028, 4, 1)
```

<!-- replay: run -->
```text
ImportError: cannot import name 'examination_request_deadline'
```

期限は、第 2 章の `expiry_date` で求めます。実装の `import` を書き換えて、末尾に足します。

<!-- replay: imports practice/chapter05/application.py -->
```python
from datetime import date
from enum import Enum

from lib.chapter02.term import expiry_date
```

<!-- replay: add practice/chapter05/application.py -->
```python
# 出願審査の請求ができる期間（出願の日から）
EXAMINATION_REQUEST_YEARS = 3


def examination_request_deadline(filed_on: date) -> date:
    """出願審査の請求ができる最後の日。"""
    return expiry_date(filed_on, EXAMINATION_REQUEST_YEARS)
```

<!-- replay: run -->
```text
5 passed
```

遷移のテスト 2 つは、実装を変えずに通りました。遷移表に、すでに書いてあるからです。状態機械では、規則のほとんどが表にあり、関数は表を引くだけです。

### Red: 手続きを進める状態機械

最後に、1 つの出願の手続きを順に進め、通ってきた状態を記録する `StateMachine` を作ります。`import` を書き換えて、テストを足します。

<!-- replay: imports practice/chapter05/test_application.py -->
```python
from datetime import date

import pytest

from practice.chapter05.application import (
    PATENT_TRANSITIONS,
    UTILITY_MODEL_TRANSITIONS,
    ApplicationState,
    Event,
    StateMachine,
    examination_request_deadline,
    transition,
)
```

<!-- replay: add practice/chapter05/test_application.py -->
```python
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
```

<!-- replay: run -->
```text
ImportError: cannot import name 'UTILITY_MODEL_TRANSITIONS'
```

### Green: 完成した実装

`application.py` を、次の内容に書き換えます。

<!-- replay: set practice/chapter05/application.py -->
```python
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
```

<!-- replay: run -->
```text
9 passed
```

読みどころは、次の 4 つです。

- **先に次の状態を求め、それから書き換える**: `fire` は、`transition` が成功してから、履歴と状態を書き換えます。起こりえない出来事で `transition` がエラーになれば、状態も履歴も変わりません。途中まで書き換えて止まると、状態が壊れるからです
- **状態機械は変わるもの**: `StateMachine` は `frozen` にしていません。1 つの出願の状態は、手続きが進むと変わるからです。同じ出願を追いかけ続ける、という考え方は、第 6 章のエンティティにつながります
- **終わりの状態は、表から分かる**: 遷移表の行にない状態は、どの出来事でも先へ進めません。`is_final` は、そのことを調べるだけです
- **既定値に、空のリストを直接書かない**: `history: list = []` と書くと、すべてのインスタンスが 1 つのリストを共有してしまいます。`field(default_factory=list)` は、インスタンスごとに新しいリストを作ります

完成形のテストには、ここまでの 9 件に加えて、拒絶査定から不服審判で特許になる手続きのテストがあります。

```bash
uv run pytest test/chapter05
```

```text
10 passed
```

### 予想の答え合わせ

次の状態機械図は、完成した遷移表 `PATENT_TRANSITIONS` から生成したものです。

<!-- diagram: ch05-patent-application -->
```plantuml
@startuml
title 特許出願の手続き（第 5 章）
state "FILED「出願中」" as FILED
state "EXAMINING「審査中」" as EXAMINING
state "REASON_NOTIFIED「拒絶理由の通知」" as REASON_NOTIFIED
state "ALLOWED「特許査定」" as ALLOWED
state "REFUSED「拒絶査定」" as REFUSED
state "APPEALED「審判中」" as APPEALED
state "REGISTERED「登録」" as REGISTERED
state "WITHDRAWN「取下げ」" as WITHDRAWN
state "REJECTED「拒絶の確定」" as REJECTED
state "EXPIRED「消滅」" as EXPIRED
[*] --> FILED
FILED --> EXAMINING : 審査請求
FILED --> WITHDRAWN : 期間の経過
EXAMINING --> REASON_NOTIFIED : 拒絶理由の通知
EXAMINING --> ALLOWED : 特許すべき旨の査定・審決
REASON_NOTIFIED --> EXAMINING : 意見書・補正
REASON_NOTIFIED --> REFUSED : 拒絶すべき旨の査定・審決
REFUSED --> APPEALED : 拒絶査定不服審判の請求
REFUSED --> REJECTED : 期間の経過
APPEALED --> ALLOWED : 特許すべき旨の査定・審決
APPEALED --> REJECTED : 拒絶すべき旨の査定・審決
ALLOWED --> REGISTERED : 特許料の納付
REGISTERED --> EXPIRED : 期間の経過
@enduml
```

見比べる観点です。

- **「審査中」と「拒絶理由の通知」の間に、行き来の輪があるか**: 補正すると審査に戻り、また通知が来ることがあります。手続きは一方通行ではありません
- **「期間の経過」の矢印が 3 本あるか**: 出来事の名前が同じでも、出発する状態が違えば、別の矢印です
- **終わりの状態から、出ていく矢印がないか**: 取下げ・拒絶の確定・消滅からは、どこにも進みません。この図では、終わりの印（`[*]` への矢印）を描いていませんが、出ていく矢印がないことで分かります
- **出願公開を、状態にしなかったか**: 出願公開は、審査の段階と関係なく、出願から 1 年 6 か月で起こります。状態にすると、「審査中で、かつ公開済み」のような組み合わせを、状態の数を増やして表すことになります

次に、問いの答えです。次の内容を `practice/chapter05/answer.py` に保存して、`uv run python -m practice.chapter05.answer` で実行します。

```python
from datetime import date

from lib.chapter05.application import (
    PATENT_TRANSITIONS,
    UTILITY_MODEL_TRANSITIONS,
    Event,
    StateMachine,
    examination_request_deadline,
)

print("審査請求の最後の日", examination_request_deadline(date(2024, 2, 29)))
umbrella = StateMachine(PATENT_TRANSITIONS)
for event in (Event.REQUEST_EXAMINATION, Event.NOTIFY_REASON, Event.AMEND, Event.GRANT, Event.PAY_FEE):
    umbrella.fire(event)
print("畳める傘", umbrella.state.value, [s.value for s in umbrella.history])
other = StateMachine(PATENT_TRANSITIONS)
for event in (Event.REQUEST_EXAMINATION, Event.NOTIFY_REASON, Event.REFUSE, Event.LAPSE):
    other.fire(event)
print("別の出願", other.state.value, other.is_final())
clip = StateMachine(UTILITY_MODEL_TRANSITIONS)
try:
    clip.fire(Event.REQUEST_EXAMINATION)
except ValueError as error:
    print("傘の骨の留め具", error)
```

```text
審査請求の最後の日 2027-02-28
畳める傘 登録 ['出願中', '審査中', '拒絶理由の通知', '審査中', '特許査定']
別の出願 拒絶の確定 True
傘の骨の留め具 出願中で審査請求は起こらない
```

- 1 つ目の問い: 2027 年 2 月 28 日です。出願日がうるう日で、3 年後の 2027 年には 2 月 29 日がないので、第 2 章の決まりで 2 月 28 日になります
- 2 つ目の問い: 登録です。通ってきた状態は、出願中 → 審査中 → 拒絶理由の通知 → 審査中 → 特許査定 です
- 3 つ目の問い: 拒絶の確定です。終わりの状態なので、それ以上は進みません
- 4 つ目の問い: エラーになります。実用新案の遷移表には、審査請求の出来事がありません

## 5.5 規則で言うと

1. **手続きは、状態と出来事の遷移表にする。** 表の 1 行が、条文の 1 つの手続きに当たる
2. **表にない組み合わせは、拒む。** 起こりえない順番を、プログラムが止める
3. **状態を書き換えるのは、次の状態が決まってから。** 失敗したときに、状態を壊さない
4. **時期で決まることは、状態にしない。** 出願公開のように段階と関係なく起こるものは、日付の計算で扱う

| 混同しやすい点 | 違い |
| :--- | :--- |
| 拒絶理由の通知と拒絶査定 | 通知は審査の途中で、意見書・補正で答えれば審査に戻れます。査定は審査の結論で、争うには不服審判を請求します。モデルでは、通知からは「審査中」に戻る矢印があり、拒絶査定からはありません |
| 特許と実用新案の手続き | 実用新案には、審査請求も拒絶理由の通知もありません。モデルでは、同じ状態と出来事の列挙型を使い、遷移表だけを替えます |
| 取下げの擬制と拒絶の確定 | どちらも終わりの状態ですが、原因が違います。取下げは審査請求をしなかったこと、拒絶の確定は拒絶査定を争わなかったか、審判でも拒絶されたことです |
| 出願公開と設定登録 | 出願公開は、出願の内容を公にするだけで、権利は生まれません。権利は、特許料を納めて設定登録された時に生まれます |

**このモデルが成り立たない場面**: 手続きの期限は、末日が休日なら翌日に延びます（特許法 第 3 条 第 2 項）。審判の結論（審決）に不服があれば、裁判所に審決取消訴訟を起こせます（このモデルでは、審判の拒絶で終わりにしています）。分割出願・変更出願、補正の期限、特許料を納めなかったときの出願の却下、登録の後の特許料の不納による消滅、無効審判（第 3 章）による無効は扱いません。実用新案の登録には登録料の納付が要りますが、出来事を 1 つにまとめています。

## 5.6 練習問題

| 種類 | 問題 |
| :--- | :--- |
| 想起 | 本文を閉じて、特許出願の遷移表を書き出してください。その後、`PATENT_TRANSITIONS` と見比べます |
| 生成 | 実用新案登録に基づいて特許出願をする（実用新案を特許に切り替える）ことを、実用新案の遷移表に「`Event.REQUEST_EXAMINATION` で登録から出願中へ戻る」と足すのは正しいでしょうか。正しくないなら、なぜかを、テストで示してください |
| 多様 | 次の手続きの最後の状態を、手で答えてから確かめてください。(a) 審査請求 → 特許査定 → 特許料の納付 → 期間の経過、(b) 審査請求 → 拒絶理由の通知 → 拒絶査定 → 不服審判の請求 → 特許査定 |
| 図 | 実用新案の手続きの状態機械図を描いてください |

??? note "解答（先に自分で取り組んでから、開いてください）"

    **想起**: 本文の 5.3 の表と見比べます。「期間の経過」が 3 つの状態にあること、終わりの状態が 3 つであることを確かめてください。

    **生成**: 正しくありません。実用新案登録に基づく特許出願は、同じ出願の状態が戻るのではなく、**新しい特許出願** を作る手続きです（特許法 第 46 条の 2。このとき実用新案権は放棄します）。遷移表に戻る矢印を足すと、実用新案の出願が審査請求を受け付けるように見えてしまいます。新しい出願は、新しい `StateMachine` で表します。

    ```python
    def test_実用新案から特許への切り替えは新しい出願になる() -> None:
        utility = StateMachine(UTILITY_MODEL_TRANSITIONS)
        utility.fire(Event.REGISTER)
        patent = StateMachine(PATENT_TRANSITIONS)
        assert patent.fire(Event.REQUEST_EXAMINATION) is ApplicationState.EXAMINING
        with pytest.raises(ValueError):
            utility.fire(Event.REQUEST_EXAMINATION)
    ```

    **多様**: (a) 消滅、(b) 特許査定（まだ特許料を納めていないので、登録ではありません）。

    ```python
    def test_多様の解答() -> None:
        a = StateMachine(PATENT_TRANSITIONS)
        for event in (Event.REQUEST_EXAMINATION, Event.GRANT, Event.PAY_FEE, Event.LAPSE):
            a.fire(event)
        b = StateMachine(PATENT_TRANSITIONS)
        for event in (Event.REQUEST_EXAMINATION, Event.NOTIFY_REASON, Event.REFUSE, Event.APPEAL, Event.GRANT):
            b.fire(event)
        assert a.state is ApplicationState.EXPIRED
        assert b.state is ApplicationState.ALLOWED
    ```

    **図**: 状態が 3 つの、一本道の図です。

    <!-- diagram: manual -->
    ```plantuml
    @startuml
    state "FILED「出願中」" as FILED
    state "REGISTERED「登録」" as REGISTERED
    state "EXPIRED「消滅」" as EXPIRED
    [*] --> FILED
    FILED --> REGISTERED : 登録
    REGISTERED --> EXPIRED : 期間の経過
    @enduml
    ```

## 5.7 振り返り

- 予想の 1 の答えは、一致しましたか。第 2 章のうるう日の決まりを、思い出せましたか
- 手で描いた状態機械図に、「期間の経過」の矢印を何本描きましたか
- 身の回りの手続き（荷物の配送、図書館の本の貸し出しなど）を 1 つ選び、状態と出来事の遷移表を書いてみてください。表にない組み合わせは、何を意味しますか

## 5.8 まとめ

- 特許出願の手続きを、状態（`ApplicationState`）と出来事（`Event`）の遷移表 `PATENT_TRANSITIONS` にした
- `transition` は表を引くだけで、表にない組み合わせはエラーにした。`StateMachine` は、次の状態が決まってから、状態と履歴を書き換える
- 実用新案は、同じ列挙型で、遷移表だけを替えて表した
- 遷移表から、状態機械図を生成した

第 6 章では、登録された特許権を、番号で見分ける **エンティティ** にし、実施権・共有・職務発明の規則を、特許権の **集約** の中に閉じ込めます。第 1〜6 章の到達チェックもあります。
