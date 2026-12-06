---
type: Article
title: "第 20 章: 規則の組み合わせで消費者の救済を判定する"
description: "特定商取引法のクーリング・オフ（取引の類型ごとの日数、書面の受領日を 1 日目に数える数え方、通知を発した時の効力、通信販売の返品）、消費者契約法の取消しの期間、製造物責任の期間を題材に、複数の規則を 1 つの取引に当てはめ、使える手段を報告する。"
tags: [article,business-law-programming,python]
status: draft
generated: { by: claude-code, at: 2026-12-06T00:00:00Z }
---

# 第 20 章: 規則の組み合わせで消費者の救済を判定する

## 20.1 この章の地図

第 4 部では、契約の成立から時効まで、民法の規則を 1 つずつモデルにしました。第 5 部の最初のこの章では、消費者との取引を扱います。消費者との取引には、民法の規則に **特別法の規則が重なります**。特定商取引法のクーリング・オフ、消費者契約法の取消し、製造物責任法の損害賠償です。

1 つの取引に、いくつもの規則が当てはまります。この章では、規則を 1 つずつ関数にし、取引ごとに **使える手段を並べて報告する** 関数で組み合わせます。日数の数え方と、通知の効力が生じる時は、民法（第 17・19 章）と違います。その違いを、境界値のテストで確かめます。

| 項目 | 内容 |
| :--- | :--- |
| 経営法務の題材 | クーリング・オフ（取引の類型ごとの日数、対象外の通信販売と返品）、消費者契約法の取消しと期間、景品表示法の不当表示、独占禁止法の行為の類型、製造物責任、取引の適正化の規制（取適法） |
| 新しく使う Python | 新出なし（第 7 章の列挙型の属性、第 10 章の報告、第 19 章の期間の規則を使い回す） |
| 新しく使うモデリング | 規則の組み合わせ（規則ごとの判定を、1 つの報告に並べる） |
| 完成形 | 列挙型 `TransactionType`「特定商取引の類型」、値オブジェクト `ConsumerTransaction`「消費者との取引」・`Remedy`「消費者が使える手段」、表 `CONSUMER_RULES`、`cooling_off_deadline`・`can_cool_off`・`can_return_goods`・`remedies`・`consumer_remedies` |
| ファイル | 実装: `lib/chapter20/consumer.py`／テスト: `test/chapter20/`（自分で書くときは `practice/chapter20/`） |
| 前提 | 第 17 章（到達の規則）、第 19 章（`LimitationRule`・`limitation_deadline`） |

### 用語とコードの対応

| 経営法務の言葉 | 意味 | コードの名前 |
| :--- | :--- | :--- |
| クーリング・オフ | 一定の期間、理由を問わず、申込みの撤回や契約の解除ができること | `can_cool_off` |
| 法定の書面 | 事業者が消費者に渡さなければならない、契約の内容を書いた書面 | `document_received_on` |
| 不実告知 | 重要事項について、事実と違うことを告げること | `misrepresented` |
| 追認をすることができる時 | 取消しの原因の状況が消え、誤認に気付いた時 | `known_on` |
| 製造物責任 | 製造物の欠陥で生命・身体・財産を害したときの、製造業者などの損害賠償の責任 | `ConsumerRemedy.PRODUCT_LIABILITY` |

## 20.2 予想する

架空技研は、自社の家庭用の機器を消費者に販売しています。

1. 訪問販売で、消費者が 2026 年 11 月 20 日に法定の書面を受け取りました。クーリング・オフの通知を発することができる最後の日は、何日ですか
2. その消費者が、11 月 27 日にはがきを出し、はがきは 11 月 29 日に届きました。クーリング・オフはできますか。第 17 章の契約の申込みと比べてください
3. 連鎖販売取引で 11 月 20 日に書面を受け取ったら、最後の日は何日ですか
4. 電話勧誘販売で、事業者が法定の書面を渡していませんでした。2027 年 6 月 1 日に、クーリング・オフはできますか
5. 通信販売で 11 月 20 日に商品を受け取り、11 月 27 日に返品の申し出が届きました。返品できますか。広告に「返品できません」と書いてあったら、どうですか
6. 2026 年 6 月 1 日の訪問販売（書面は同じ日に受け取った）で、事業者が性能について事実と違うことを告げていました。消費者は 6 月 3 日に気付きました。6 月 8 日の時点で使える手段は何ですか。6 月 9 日ではどうですか
7. **図を描く**: クーリング・オフができるかを判定する手順を、アクティビティ図に描いてください。取引の類型、書面の受領、通知を発した日を分岐にします

## 20.3 消費者との取引の規則

### クーリング・オフの日数

特定商取引法は、取引の類型ごとに、クーリング・オフの期間を定めています（2026 年 12 月 6 日に、都道府県の消費生活センターの案内で確かめました。条文は特定商取引法のものです）。

| 取引の類型 | 期間 | 条文 |
| :--- | :--- | :--- |
| 訪問販売 | 8 日間 | 第 9 条 |
| 電話勧誘販売 | 8 日間 | 第 24 条 |
| 連鎖販売取引 | 20 日間 | 第 40 条 |
| 特定継続的役務提供（エステ・語学教室など） | 8 日間 | 第 48 条 |
| 業務提供誘引販売取引 | 20 日間 | 第 58 条 |
| 訪問購入 | 8 日間 | 第 58 条の 14 |
| 通信販売 | なし（返品の規則がある） | 第 15 条の 3 |

### 民法と違う 2 つの点

| 点 | 民法 | クーリング・オフ |
| :--- | :--- | :--- |
| 期間の数え方 | 初日を数えない（第 19 章の時効） | 書面を受け取った日を **1 日目** に数える（「受領した日から起算して 8 日」） |
| 通知の効力 | 相手に **届いた時** に生じる（第 17 章の到達の規則） | 書面などを **発した時** に生じる（第 9 条 第 2 項など） |

- 11 月 20 日に受け取れば、20 日が 1 日目で、8 日目は 27 日です。27 日に発した通知は、届くのが 29 日でも有効です
- 法定の書面を受け取っていなければ、期間は始まりません。いつでもクーリング・オフできます。書面の記載が欠けている場合や、事業者がうそを言って妨げた場合も同じ扱いになりますが、この章のモデルでは、書面を受け取ったかどうかだけを見ます
- 通信販売には、クーリング・オフがありません。代わりに、広告に返品の特約がなければ、商品を受け取った日から 8 日間、返品できます（第 15 条の 3）。この規則には、発した時に効力を生じるという定めがないので、この章のモデルでは、通知が届いた日で判定します

### 消費者契約法の取消し

事業者の勧誘で消費者が **誤認**（不実告知・断定的判断の提供・不利益事実の不告知）や **困惑**（不退去・退去妨害など）をして契約したときは、消費者は契約を取り消せます。取消権は、追認をすることができる時から **1 年**、契約の締結の時から **5 年** で消えます（消費者契約法 第 7 条。霊感などを用いた勧誘による取消しは、期間が延ばされています）。

第 19 章の期間の規則（`LimitationRule`）と同じ形です。新しい関数を書かず、表に行を足します。消費者に一方的に不利な条項を無効にする規則（第 8〜10 条）は、この章では扱いません。

### 製造物責任

製造物（製造・加工された動産）の **欠陥** で、人の生命・身体・財産を害したとき、製造業者などは、過失がなくても損害を賠償します（製造物責任法 第 3 条）。損害賠償の請求権は、損害と賠償義務者を知った時から **3 年**（生命・身体の侵害では **5 年**）、製造物を引き渡した時から **10 年** で消えます（第 5 条）。これも、期間の規則の表の行にします。

### 説明だけにする規則

| 法律 | 規則の要点 | この章の扱い |
| :--- | :--- | :--- |
| 景品表示法 | 実際より著しく優良・有利と見せる表示（優良誤認・有利誤認）の禁止、景品の額の制限 | 説明だけ |
| 独占禁止法 | 私的独占・不当な取引制限（カルテル・入札談合）・不公正な取引方法の禁止 | 列挙型 `AntimonopolyConduct` だけ |
| 取適法（中小受託取引適正化法） | 下請法を改めた法律で、2026 年 1 月 1 日に施行。資本金の基準に、従業員の数の基準（製造委託等で 300 人、役務提供委託等で 100 人）を加えた。手形による支払いや、協議に応じない一方的な代金の決定を禁じた | 説明だけ（適用の判定は練習問題） |

取適法の内容は、2026 年 12 月 6 日に政府広報オンラインで確かめました。

判定の手順を、アクティビティ図にします。

<!-- diagram: manual -->
```plantuml
@startuml
start
if (クーリング・オフのある類型？) then (いいえ)
  :できない（通信販売は返品の規則を見る）;
  stop
endif
if (法定の書面を受け取った？) then (いいえ)
  :できる（期間が始まっていない）;
  stop
endif
:受け取った日を 1 日目に、日数の最後の日を求める;
if (通知を発した日が最後の日以前？) then (はい)
  :できる（届いた日は問わない）;
else (いいえ)
  :できない;
endif
stop
@enduml
```

## 20.4 ドメインモデル

### Red: クーリング・オフのテストを書く

`practice/chapter20/test_consumer.py` に書きます。

<!-- replay: set practice/chapter20/test_consumer.py -->
```python
from datetime import date

import pytest

from practice.chapter20.consumer import TransactionType, can_cool_off, cooling_off_deadline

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
```

<!-- replay: run -->
```text
ModuleNotFoundError
```

### Green: 取引の類型と最後の日

`practice/chapter20/consumer.py` に書きます。

<!-- replay: set practice/chapter20/consumer.py -->
```python
import sqlite3
from dataclasses import dataclass
from datetime import date, timedelta
from enum import Enum

from lib.chapter08.shareholders import DATA_DIR, load_csv
from lib.chapter19.limitation import LimitationRule, limitation_deadline


class TransactionType(Enum):
    """特定商取引の類型"""

    DOOR_TO_DOOR = ("訪問販売", 8, "第 9 条")
    TELEMARKETING = ("電話勧誘販売", 8, "第 24 条")
    MULTILEVEL = ("連鎖販売取引", 20, "第 40 条")
    CONTINUOUS_SERVICE = ("特定継続的役務提供", 8, "第 48 条")
    BUSINESS_OPPORTUNITY = ("業務提供誘引販売取引", 20, "第 58 条")
    DOOR_TO_DOOR_PURCHASE = ("訪問購入", 8, "第 58 条の 14")
    MAIL_ORDER = ("通信販売", None, "第 15 条の 3")

    def __init__(self, label: str, cooling_off_days: int | None, article: str) -> None:
        self.label = label
        self.cooling_off_days = cooling_off_days  # None はクーリング・オフがない
        self.article = article


def cooling_off_deadline(kind: TransactionType, received_on: date) -> date:
    """クーリング・オフの通知を発することができる最後の日。
    法定の書面を受け取った日を 1 日目と数える。"""
    if kind.cooling_off_days is None:
        raise ValueError(f"{kind.label}にはクーリング・オフがない")
    return received_on + timedelta(days=kind.cooling_off_days - 1)


def can_cool_off(
    kind: TransactionType, received_on: date | None, sent_on: date
) -> bool:
    """sent_on に通知を発して、クーリング・オフできるか（届いた日は問わない）。
    法定の書面を受け取っていなければ、期間は始まっていない。"""
    if kind.cooling_off_days is None:
        return False
    if received_on is None:
        return True
    return sent_on <= cooling_off_deadline(kind, received_on)
```

<!-- replay: run -->
```text
6 passed
```

- **日数は、類型の属性**: `TransactionType` の値は、名前・日数・条文の組です（第 18 章の典型契約と同じ形）。クーリング・オフのない通信販売は、日数を `None` にします。類型を足すときは、行を 1 つ足すだけです
- **1 日目に数える**: `cooling_off_deadline` は、受け取った日に「日数 − 1」日を足します。8 日間なら 7 日を足します。第 19 章の `expiry_date` は初日の翌日から数えるので、同じ「8」でも 1 日ずれます。数え方は、法律ごとに確かめて、関数を分けます
- **発した日で判定する**: `can_cool_off` が受け取る日付は、通知を **発した日**（`sent_on`）です。届いた日は引数にありません。第 17 章の `Message.effective_on` は届いた日を返しました。引数の名前で、どちらの規則かが分かるようにします
- **書面がなければ、期間が始まらない**: `received_on` が `None` なら、いつでも `True` です。最後の日を求めると、`None` に日数を足すことになるので、先に分けます

### Red: 規則の組み合わせのテストを書く

`import` の行を書き換えて、テストを足します。

<!-- replay: imports practice/chapter20/test_consumer.py -->
```python
from datetime import date

import pytest

from lib.chapter19.limitation import limitation_deadline
from practice.chapter20.consumer import (
    CONSUMER_RULES,
    ConsumerRemedy,
    ConsumerTransaction,
    TransactionType,
    can_cool_off,
    cooling_off_deadline,
    remedies,
)

T = TransactionType
```

<!-- replay: add practice/chapter20/test_consumer.py -->
```python
def test_消費者契約の取消しは知った時から1年と契約から5年() -> None:
    rule = CONSUMER_RULES[ConsumerRemedy.RESCISSION]
    assert (rule.subjective_years, rule.objective_years) == (1, 5)
    deadline = limitation_deadline(rule, date(2026, 6, 1), date(2026, 9, 15))
    assert deadline == date(2027, 9, 15)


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
```

<!-- replay: run -->
```text
ImportError: cannot import name 'CONSUMER_RULES'
```

### Green: 期間の表と、使える手段の報告

末尾に足します。

<!-- replay: add practice/chapter20/consumer.py -->
```python
class ConsumerRemedy(Enum):
    """消費者の救済の期間"""

    RESCISSION = "消費者契約の取消し"
    PRODUCT_LIABILITY = "製造物責任の損害賠償"
    PRODUCT_LIABILITY_BODILY = "製造物責任の損害賠償（生命・身体の侵害）"


CONSUMER_RULES: dict[ConsumerRemedy, LimitationRule] = {
    ConsumerRemedy.RESCISSION: LimitationRule(
        "消費者契約の取消し", 1, 5, "消費者契約法 第 7 条"
    ),
    ConsumerRemedy.PRODUCT_LIABILITY: LimitationRule(
        "製造物責任", 3, 10, "製造物責任法 第 5 条"
    ),
    ConsumerRemedy.PRODUCT_LIABILITY_BODILY: LimitationRule(
        "製造物責任・生命", 5, 10, "製造物責任法 第 5 条 第 2 項"
    ),
}


@dataclass(frozen=True)
class ConsumerTransaction:
    """消費者との取引"""

    kind: TransactionType
    concluded_on: date
    document_received_on: date | None = None  # 法定の書面を受け取った日
    misrepresented: bool = False  # 重要事項について事実と違うことを告げられた
    known_on: date | None = None  # 誤認に気付いた日（追認できる時）


@dataclass(frozen=True)
class Remedy:
    """消費者が使える手段"""

    label: str
    article: str
    last_day: date | None  # None は期限がない


def remedies(transaction: ConsumerTransaction, today: date) -> list[Remedy]:
    """today の時点で、消費者が使える手段（規則ごとに判定して並べる）。"""
    found = []
    kind = transaction.kind
    received = transaction.document_received_on
    if can_cool_off(kind, received, today):
        last = None if received is None else cooling_off_deadline(kind, received)
        found.append(Remedy("クーリング・オフ", f"特定商取引法 {kind.article}", last))
    if transaction.misrepresented:
        rule = CONSUMER_RULES[ConsumerRemedy.RESCISSION]
        last = limitation_deadline(rule, transaction.concluded_on, transaction.known_on)
        if today <= last:
            found.append(Remedy(rule.label, rule.article, last))
    return found
```

<!-- replay: run -->
```text
10 passed
```

- **期間は、第 19 章の表の型に行を足す**: 消費者契約の取消しも、製造物責任も、「知った時から何年」と「ある時から何年」の組です。`LimitationRule` に値を入れるだけで、満了の日は `limitation_deadline` が求めます。製造物責任の客観的起算点は「引き渡した時」ですが、型は同じです
- **規則ごとに判定して、手段を並べる**: `remedies` は、クーリング・オフの規則と、取消しの規則を、順に当てはめます。当てはまれば `Remedy`（名前・条文・最後の日）を一覧に足します。規則どうしは、互いを知りません。第 10 章の `validate_organ_design` が違反を並べたのと同じ形で、並べるものが「違反」ではなく「使える手段」です
- **最後の日がない手段**: 書面を受け取っていなければ、クーリング・オフに最後の日はありません。`last_day` を `None` にして、「期限がない」を表します
- **今日を引数にする**: `remedies` は `today` を受け取り、その日に通知を発すると考えて判定します。第 19 章の `is_time_barred` と同じく、境界の日（最後の日とその翌日）をテストに渡せます

通信販売の返品と、独占禁止法の行為の類型は、完成形に次のように書きました。

```python
MAIL_ORDER_RETURN_DAYS = 8  # 通信販売の返品（特約がないとき）


def can_return_goods(
    received_goods_on: date, notified_on: date, return_terms: bool = False
) -> bool:
    """通信販売の商品を、notified_on に届いた通知で返品できるか。
    広告に返品の特約があれば、特約に従う（ここではできないとする）。"""
    if return_terms:
        return False
    last = received_goods_on + timedelta(days=MAIL_ORDER_RETURN_DAYS - 1)
    return notified_on <= last


class AntimonopolyConduct(Enum):
    """独占禁止法が禁じる行為の類型"""

    PRIVATE_MONOPOLIZATION = ("私的独占", "第 3 条")
    UNREASONABLE_RESTRAINT = ("不当な取引制限", "第 3 条")
    UNFAIR_TRADE_PRACTICES = ("不公正な取引方法", "第 19 条")

    def __init__(self, label: str, article: str) -> None:
        self.label = label
        self.article = article
```

完成形のテストには、ここまでの 10 件に加えて、7 つの類型の日数、通信販売の返品と特約、製造物責任の期間、通信販売で使える手段がない場合、独占禁止法の類型、表のテストがあります。章全体のテストは次のとおりです。

```bash
uv run pytest test/chapter20
```

```text
25 passed
```

## 20.5 データモデル

消費者との取引を、表 `consumer_transaction` に置きます。共通データは 4 件です。

```python
CONSUMER_SCHEMA = f"""
CREATE TABLE consumer_transaction (  -- 消費者との取引
    id INTEGER PRIMARY KEY,
    kind TEXT NOT NULL
        CHECK (kind IN ({", ".join(f"'{t.label}'" for t in TransactionType)})),
    concluded_on TEXT NOT NULL,
    document_received_on TEXT,
    misrepresented INTEGER NOT NULL CHECK (misrepresented IN (0, 1)),
    known_on TEXT
);
"""


def connect_consumer() -> sqlite3.Connection:
    """消費者との取引の表を持つデータベースを作る。"""
    connection = sqlite3.connect(":memory:")
    connection.executescript(CONSUMER_SCHEMA)
    return connection


def load_consumer_sample(connection: sqlite3.Connection) -> None:
    """共通データ（消費者との取引）を入れる。"""
    path = DATA_DIR / "consumer_transaction.csv"
    load_csv(connection, "consumer_transaction", path)


def _day(text: str | None) -> date | None:
    return None if text is None else date.fromisoformat(text)


def consumer_remedies(
    connection: sqlite3.Connection, today: date
) -> list[tuple[int, str]]:
    """表の取引ごとに、today の時点で使える手段の名前を並べる。"""
    by_label = {kind.label: kind for kind in TransactionType}
    found: list[tuple[int, str]] = []
    for row in connection.execute("SELECT * FROM consumer_transaction ORDER BY id"):
        tx_id, kind, concluded, received, misrepresented, known = row
        transaction = ConsumerTransaction(
            by_label[kind],
            date.fromisoformat(concluded),
            _day(received),
            bool(misrepresented),
            _day(known),
        )
        found.extend((tx_id, r.label) for r in remedies(transaction, today))
    return found
```

- **類型は、列挙型から CHECK を作る**: 第 18 章の契約の種類と同じく、`TransactionType` の名前の一覧から `CHECK (kind IN (...))` を作ります。日数は表に持たせません。日数は法律が決める規則で、取引ごとの事実ではないからです
- **書面を受け取っていないことは NULL**: `document_received_on` を NULL にできる列にし、NULL を「受け取っていない」と読みます。空の文字列や遠い未来の日付で表すと、期間の計算に紛れ込みます
- **判定は、行をドメインモデルに戻してから**: `consumer_remedies` は、行を `ConsumerTransaction` に組み立て、`remedies` に渡します。クーリング・オフの日数や、取消しの期間を SQL に書くと、同じ規則が 2 か所にできます（第 19 章と同じ方針）

## 20.6 予想の答え合わせ

次の内容を `practice/chapter20/answer.py` に保存して、`uv run python -m practice.chapter20.answer` で実行します。

```python
from datetime import date

from lib.chapter20.consumer import (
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
received = date(2026, 11, 20)
print(cooling_off_deadline(T.DOOR_TO_DOOR, received))
print(can_cool_off(T.DOOR_TO_DOOR, received, date(2026, 11, 27)))
print(cooling_off_deadline(T.MULTILEVEL, received))
print(can_cool_off(T.TELEMARKETING, None, date(2027, 6, 1)))
print(can_return_goods(received, date(2026, 11, 27)))
print(can_return_goods(received, date(2026, 11, 27), True))
tx = ConsumerTransaction(
    T.DOOR_TO_DOOR, date(2026, 6, 1), date(2026, 6, 1), True, date(2026, 6, 3)
)
for today in [date(2026, 6, 8), date(2026, 6, 9)]:
    print(today, [(r.label, r.last_day) for r in remedies(tx, today)])
connection = connect_consumer()
load_consumer_sample(connection)
print(consumer_remedies(connection, date(2026, 12, 1)))
```

```text
2026-11-27
True
2026-12-09
True
True
False
2026-06-08 [('クーリング・オフ', datetime.date(2026, 6, 8)), ('消費者契約の取消し', datetime.date(2027, 6, 3))]
2026-06-09 [('消費者契約の取消し', datetime.date(2027, 6, 3))]
[(2, 'クーリング・オフ'), (4, '消費者契約の取消し')]
```

- 1 つ目の問い: 11 月 27 日です。受け取った 20 日が 1 日目です。初日を数えない民法の数え方なら 28 日になり、1 日ずれます
- 2 つ目の問い: できます。最後の日の 27 日に **発して** いれば、届いた日は問いません。第 17 章の契約の申込みは、届いた時に効力を生じました
- 3 つ目の問い: 12 月 9 日です。20 日間なので、19 日を足します
- 4 つ目の問い: できます。書面を受け取っていないので、期間が始まっていません
- 5 つ目の問い: 特約がなければ、8 日目の 27 日に届いた申し出で返品できます。特約があれば、特約に従います
- 6 つ目の問い: 6 月 8 日はクーリング・オフ（最後の日は 6 月 8 日）と、消費者契約の取消し（2027 年 6 月 3 日まで）の両方です。6 月 9 日は、取消しだけが残ります
- 最後の行は共通データです。2026 年 12 月 1 日の時点で、取引 1 はクーリング・オフの期間（11 月 27 日まで）を過ぎ、取引 2 は書面がないのでクーリング・オフでき、取引 3（通信販売）は使える手段がなく、取引 4 は取消しだけが残ります

クラス図は、実装から生成したものです。

<!-- diagram: ch20-consumer -->
```plantuml
@startuml
title 消費者との取引と使える手段（第 20 章）
hide empty members
class "ConsumerTransaction「消費者との取引」" as ConsumerTransaction {
  + concluded_on: date
  + document_received_on: date | None
  + misrepresented: bool
  + known_on: date | None
}
enum "TransactionType「特定商取引の類型」" as TransactionType {
  DOOR_TO_DOOR「訪問販売」
  TELEMARKETING「電話勧誘販売」
  MULTILEVEL「連鎖販売取引」
  CONTINUOUS_SERVICE「特定継続的役務提供」
  BUSINESS_OPPORTUNITY「業務提供誘引販売取引」
  DOOR_TO_DOOR_PURCHASE「訪問購入」
  MAIL_ORDER「通信販売」
}
class "Remedy「消費者が使える手段」" as Remedy {
  + label: str
  + article: str
  + last_day: date | None
}
ConsumerTransaction --> "1" TransactionType : kind
@enduml
```

見比べる観点です。

- **日数は取引ではなく類型にある**: `ConsumerTransaction` は、受け取った日や気付いた日（事実）を持ち、日数（規則）は `TransactionType` が持ちます。手で描いた図で、取引に「クーリング・オフの期限」の属性を置いていたら、それは導出できる値です。第 14 章の分配可能額と同じく、持たせません
- **手段は、取引から求める値**: `Remedy` は、取引と今日の日付から `remedies` が作る値オブジェクトで、取引と関連を結びません。今日が変われば、手段も変わるからです

## 20.7 規則で言うと

1. **1 つの取引に重なる規則は、規則ごとに関数にし、報告の関数で並べる。** 規則どうしを、if 文の入れ子で絡ませない
2. **期間の数え方と、通知の効力が生じる時は、法律ごとに確かめる。** 引数の名前（`received_on`・`sent_on`）に、どの日を渡すのかを書く
3. **同じ形の規則は、表の行として足す。** 年数の組なら第 19 章の `LimitationRule`、日数なら列挙型の属性にする

| 混同しやすい点 | モデルの違い |
| :--- | :--- |
| クーリング・オフと消費者契約法の取消し | 理由が要るかの違いです。クーリング・オフは類型と日付だけで判定し、取消しは誤認や困惑の事情（`misrepresented`）が要ります。期間も、日数と年数の組で違います |
| クーリング・オフと通信販売の返品 | 規則の違いです。返品は、商品を受け取った日から数え、特約で除けます。この章のモデルでは、通知が届いた日で判定します |
| 民法の到達と、クーリング・オフの発信 | 引数の違いです。第 17 章は届いた日、この章は発した日を受け取ります |
| 初日を数えない期間と、1 日目に数える期間 | 関数の違いです。第 19 章の `expiry_date` と、この章の `cooling_off_deadline` は、同じ日付と日数で 1 日ずれます |

**このモデルが成り立たない場面**: 書面の記載の不備、事業者の不実告知や威迫でクーリング・オフが妨げられた場合（改めて書面を受け取った日から数える）、営業のための契約などの適用の除外、消耗品を使った場合の除外、クレジット契約の解除、クーリング・オフの後の清算（費用の負担）は扱いません。消費者契約法は、不実告知の取消しだけを扱い、困惑・過量契約・霊感などの取消しの期間、不当条項の無効、適格消費者団体の差止請求は扱いません。製造物責任は、期間だけを扱い、欠陥の判断、責任を負う者、免責の事由（開発危険の抗弁など）、損害が時間をおいて生じる場合の起算点（第 5 条 第 3 項）は扱いません。

## 20.8 練習問題

| 種類 | 問題 |
| :--- | :--- |
| 想起 | 本文を閉じて、取引の類型ごとのクーリング・オフの日数の表（7 行）を書いてください |
| 生成 | 製造物責任の損害賠償の手段を、`remedies` に足してください。`ConsumerTransaction` に、損害と賠償義務者を知った日（`damage_known_on: date \| None = None`）と、生命・身体の侵害か（`bodily_injury: bool = False`）を足し、製造物の引渡しの日は `concluded_on` とします。テストから書きます |
| 交互 | 取適法の適用の判定を、資本金の基準と従業員の数の基準の 2 つの規則を組み合わせる形で、どう書くかを説明してください。第 10 章の機関設計の判定と比べます |
| 図 | 消費者との取引（`consumer_transaction`）と、第 18 章の取引先・契約の表を、1 つの ER 図に描いてください。消費者との取引を契約の表に入れない理由を、多重度で説明します |

??? note "解答（先に自分で取り組んでから、開いてください）"

    **想起**: 20.3 の表と見比べてください。20 日間は、連鎖販売取引と業務提供誘引販売取引の 2 つです。

    **生成**: `remedies` の末尾に、次の判定を足します。

    ```text
    damage_known_on が None でなければ（知っていなければ、引渡しから 10 年だけを数える）:
        生命・身体の侵害なら CONSUMER_RULES[PRODUCT_LIABILITY_BODILY]、そうでなければ PRODUCT_LIABILITY
        limitation_deadline(rule, concluded_on, damage_known_on) を最後の日にする
        today がその日以前なら、Remedy(rule.label, rule.article, 最後の日) を足す
    ```

    テストは、知った日から 3 年の満了の日とその翌日、生命・身体の侵害で 5 年になること、引渡しから 10 年が先に来ることを確かめます。

    **交互**: 資本金の基準と従業員の数の基準を、それぞれ真偽を返す関数にし、どちらかに当てはまれば適用とします。第 10 章では、公開会社か・大会社かの 2 つの軸を、決定表で組み合わせました。取適法では、委託の種類（製造委託等か役務提供委託等か）で基準の数が変わるので、委託の種類を列挙型にし、基準の数をその属性にします。基準の数は、一次情報（公正取引委員会の案内）で確かめてから書きます。

    **図**:

    <!-- diagram: manual -->
    ```plantuml
    @startuml
    hide circle
    entity "counterparty「取引先」" as counterparty {
      * id : INTEGER <<PK>>
      --
      * code : TEXT
    }
    entity "contract「契約」" as contract {
      * id : INTEGER <<PK>>
      --
      * counterparty_id : INTEGER <<FK>>
    }
    entity "consumer_transaction「消費者との取引」" as consumer_transaction {
      * id : INTEGER <<PK>>
      --
      * kind : TEXT
      document_received_on : TEXT
    }
    counterparty ||--o{ contract : counterparty_id
    @enduml
    ```

    取引先との契約は、取引先 1 社に契約が 0 件以上です。消費者は個人で、この連載では個人を思わせる項目を持たせないので、消費者の表を作らず、取引の表だけを置きました。消費者との取引には、クーリング・オフの書面や誤認の事情など、事業者どうしの契約にない列が要ります。同じ表に入れると、事業者どうしの契約の行で、それらの列が常に NULL になります。

## 20.9 振り返り・まとめ

- 予想の 1 で、28 日にしましたか。第 19 章の数え方（初日を数えない）を当てはめると 1 日ずれます。クーリング・オフは、受け取った日が 1 日目です
- 予想の 2 で、届いた 29 日で判定しましたか。クーリング・オフは、発した時に効力を生じます

この章では、次のことをしました。

- 取引の類型を、日数と条文を属性に持つ列挙型にし、最後の日と、通知を発した日での判定を書いた
- 消費者契約法と製造物責任法の期間を、第 19 章の期間の規則の表の型で書いた
- 規則ごとの判定を、使える手段の報告に並べ、共通データの取引に当てはめた

次の第 21 章では、創業者の家族の家系図を、自分を参照する木として描き、法定相続分と遺留分を分数で計算します。倒産の手続きを 2 つの軸で分類します。
