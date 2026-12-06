---
type: Article
title: "第 18 章: 分類の軸と関連の多重度で典型契約と保証を整理する"
description: "13 種類の典型契約を有償・無償、双務・片務、諾成・要物の 3 つの軸で分け、請負と委任、相殺の要件、保証と連帯保証、個人根保証の極度額を題材に、属性を持つ列挙型と、債権と保証の関連の多重度をクラス図と ER 図で描く。"
tags: [article,business-law-programming,python]
status: draft
generated: { by: claude-code, at: 2026-12-06T00:00:00Z }
---

# 第 18 章: 分類の軸と関連の多重度で典型契約と保証を整理する

## 18.1 この章の地図

第 17 章では、1 つの契約の一生を追いました。この章では、契約の **種類** と、契約から生まれる **債権** と、債権を支える **保証** を扱います。

民法には、名前の付いた 13 種類の契約（典型契約）があります。13 種類を覚えるより、**分類の軸**（対価があるか、両方が債務を負うか、合意だけで成立するか）で並べると、性質の違いが見えます。軸は、列挙型の値の **属性** にします。

後半は、債権と保証の関連です。1 つの債権に、保証はいくつ付けられるか。保証は、どの債権を支えるか。この **多重度** を、クラス図と ER 図の両方で描きます。

| 項目 | 内容 |
| :--- | :--- |
| 経営法務の題材 | 典型契約 13 種類（有償と無償・双務と片務・諾成と要物）、請負と委任、相殺の要件、保証（書面、催告の抗弁・検索の抗弁）と連帯保証、個人根保証の極度額、事業のための貸金の個人保証と公正証書 |
| 新しく使う Python | 新出なし（第 7 章の `lambda` と型引数つきの関数、第 9 章の値が組の列挙型を、分類の軸に使う）。f 文字列でスキーマの `CHECK` を列挙型から作る |
| 新しく使うモデリング | 分類の軸（列挙型の属性）、関連の多重度（クラス図の `1` と ER 図の `\|\|--o{`） |
| 完成形 | 列挙型 `ContractType`「典型契約」・`GuaranteeKind`「保証の種類」、値オブジェクト `Claim`「金銭の債権」・`Guarantee`「保証」、`by_axis`・`can_set_off`・`guarantee_violations`・`guarantor_liability`、表 `counterparty`・`contract`・`claim`・`guarantee` |
| ファイル | 実装: `lib/chapter18/contract_types.py`／テスト: `test/chapter18/`（自分で書くときは `practice/chapter18/`） |
| 前提 | 第 7 章（`lambda`）、第 9 章（値が組の列挙型）、第 10 章（違反の一覧） |

### 用語とコードの対応

| 経営法務の言葉 | 意味 | コードの名前 |
| :--- | :--- | :--- |
| 典型契約 | 民法に名前と規定がある 13 種類の契約 | `ContractType` |
| 有償・無償 | 互いに対価を払うか | `Onerosity`、`ContractType.onerosity` |
| 双務・片務 | 両方の当事者が債務を負うか | `ContractType.bilateral` |
| 諾成・要物 | 合意だけで成立するか、物の引渡しも要るか | `ContractType.consensual` |
| 自働債権・受働債権 | 相殺する側の債権・相殺される側の債権 | `can_set_off(active, passive, on)` |
| 主たる債務 | 保証が支える、債務者自身の債務 | `Guarantee.principal` |
| 根保証 | 一定の範囲に属する不特定の債務の保証 | `Guarantee.revolving` |
| 極度額 | 根保証で保証人が負う額の上限 | `Guarantee.max_amount` |

## 18.2 予想する

1. 贈与・売買・消費貸借・委任を、有償か無償か、双務か片務か、諾成か要物かで分けてください（報酬や利息の特約がない形で考えます）
2. 請負と委任で、仕事が完成しなかったときの責任の違いを、一言で書いてください
3. 架空技研は C2 に 100 万円の債権（6 月 1 日が弁済期）を持ち、C2 は架空技研に 80 万円の債権（12 月 1 日が弁済期）を持ちます。6 月 1 日に、架空技研から相殺できますか。C2 からはどうですか
4. 個人が、極度額を定めずに根保証をしました。効力はありますか。極度額 500 万円を定め、主たる債務の残高が 800 万円なら、保証人はいくら負いますか
5. 個人が、事業のための借入れを保証します。保証契約の 2 か月前に作った公正証書があります。保証は効力を生じますか
6. **図を描く**: 債権・保証・保証の種類のクラス図を描いてください。債権と保証の間の多重度（両端）を書きます

## 18.3 契約の種類と保証

### 典型契約の 3 つの軸

民法の典型契約は、贈与（第 549 条）から和解（第 695 条）までの 13 種類です（この章の民法の条文は、2026 年 12 月 6 日に条文のページで確かめました。典型契約の各条と第 453・465 条の 9・587 条の 2 は、原文と照らせていません）。3 つの軸で分けます。

| 軸 | 一方 | もう一方 |
| :--- | :--- | :--- |
| 対価 | 有償（互いに対価を払う） | 無償（一方だけが給付する） |
| 債務 | 双務（両方が債務を負う） | 片務（一方だけが債務を負う） |
| 成立 | 諾成（合意だけで成立する） | 要物（物の引渡しも要る） |

- この記事では、**報酬・利息の特約がない形** で分類します。委任・寄託・消費貸借は、特約がなければ無償で、特約があれば有償になります
- 消費貸借は、物を受け取ることで成立する要物契約です。ただし、書面でする消費貸借は、合意だけで成立します（第 587 条の 2）
- 学説で分類が分かれる契約（使用貸借・組合・終身定期金など）は、この記事の分類（「この記事の定義」）として扱います

### 請負と委任

| 契約 | 責任を負う対象 | 条文 |
| :--- | :--- | :--- |
| 請負 | 仕事の完成（結果）。報酬は、仕事の結果に対して払う | 第 632 条 |
| 委任 | 委任事務の処理（過程）。善良な管理者の注意をもって処理する | 第 643 条、第 644 条 |

### 相殺

2 人が互いに同種の債務を負い、双方の債務が弁済期にあるときは、対当額で相殺できます（第 505 条 第 1 項）。

- 相殺する側の債権（**自働債権**）は、弁済期になければなりません。相殺される側の債権（**受働債権**）は、弁済期の前でも、その債務者が期限の利益を放棄すれば相殺できるので、この記事のモデルは弁済期を問いません
- 悪意による不法行為に基づく損害賠償の債務と、人の生命又は身体の侵害による損害賠償の債務は、債務者から相殺できません（第 509 条）

### 保証と連帯保証

保証人は、主たる債務者が債務を履行しないときに、その履行をする責任を負います。保証契約は、**書面** でしなければ効力を生じません。電磁的記録でも構いません（第 446 条）。

| 種類 | 催告の抗弁 | 検索の抗弁 | 条文 |
| :--- | :--- | :--- | :--- |
| 保証 | ある（まず主たる債務者に催告せよ、と言える） | ある（まず主たる債務者の財産に執行せよ、と言える） | 第 452 条、第 453 条 |
| 連帯保証 | ない | ない | 第 454 条 |

保証は、主たる債務に従います（**附従性**）。主たる債務が弁済で減れば、保証人が負う額も減り、なくなれば、保証もなくなります。

個人の保証人には、さらに 2 つの規則があります。

| 規則 | 内容 | 条文 |
| :--- | :--- | :--- |
| 個人根保証の極度額 | 個人の根保証は、極度額を定めなければ効力を生じない。保証人は極度額を限度に責任を負う | 第 465 条の 2 |
| 事業のための貸金の保証 | 個人が、事業のための貸金等の債務を保証するときは、契約の締結の日前 1 か月以内に作った公正証書で、保証する意思を表示しなければ効力を生じない | 第 465 条の 6 |

公正証書が要らない場合（主たる債務者の取締役が保証するなど。第 465 条の 9）は、この記事では扱いません。「1 か月以内」は、この記事では、締結の日の前の月の同じ日（その日がなければ月末）から、締結の日までとします。

## 18.4 ドメインモデル

### Red: 分類の軸のテストを書く

`practice/chapter18/test_contract_types.py` に書きます。

<!-- replay: set practice/chapter18/test_contract_types.py -->
```python
from practice.chapter18.contract_types import ContractType, Onerosity, by_axis

T = ContractType


def test_典型契約は13種類() -> None:
    assert len(ContractType) == 13
    assert T.WORK.label == "請負"


def test_有償と無償で分ける() -> None:
    groups = by_axis(lambda t: t.onerosity)
    assert groups[Onerosity.GRATUITOUS] == [
        T.GIFT,
        T.LOAN_FOR_CONSUMPTION,
        T.LOAN_FOR_USE,
        T.MANDATE,
        T.DEPOSIT,
        T.LIFE_ANNUITY,
    ]
    assert len(groups[Onerosity.ONEROUS]) == 7


def test_要物契約は消費貸借だけ() -> None:
    assert by_axis(lambda t: t.consensual)[False] == [T.LOAN_FOR_CONSUMPTION]


def test_双務契約はすべて有償() -> None:
    bilateral = by_axis(lambda t: t.bilateral)[True]
    assert bilateral == by_axis(lambda t: t.onerosity)[Onerosity.ONEROUS]
    assert T.GIFT.bilateral is False
```

<!-- replay: run -->
```text
ModuleNotFoundError
```

### Green: 属性を持つ列挙型と、軸で分ける関数

<!-- replay: set practice/chapter18/contract_types.py -->
```python
import sqlite3
from calendar import monthrange
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from enum import Enum

from lib.chapter08.shareholders import DATA_DIR, load_csv
from lib.chapter10.organ_design import Violation


class Onerosity(Enum):
    """対価の有無"""

    ONEROUS = "有償"
    GRATUITOUS = "無償"


class ContractType(Enum):
    """典型契約（特約のない形で分類する）"""

    GIFT = ("贈与", Onerosity.GRATUITOUS, False, True)
    SALE = ("売買", Onerosity.ONEROUS, True, True)
    EXCHANGE = ("交換", Onerosity.ONEROUS, True, True)
    LOAN_FOR_CONSUMPTION = ("消費貸借", Onerosity.GRATUITOUS, False, False)
    LOAN_FOR_USE = ("使用貸借", Onerosity.GRATUITOUS, False, True)
    LEASE = ("賃貸借", Onerosity.ONEROUS, True, True)
    EMPLOYMENT = ("雇用", Onerosity.ONEROUS, True, True)
    WORK = ("請負", Onerosity.ONEROUS, True, True)
    MANDATE = ("委任", Onerosity.GRATUITOUS, False, True)
    DEPOSIT = ("寄託", Onerosity.GRATUITOUS, False, True)
    PARTNERSHIP = ("組合", Onerosity.ONEROUS, True, True)
    LIFE_ANNUITY = ("終身定期金", Onerosity.GRATUITOUS, False, True)
    SETTLEMENT = ("和解", Onerosity.ONEROUS, True, True)

    def __init__(
        self, label: str, onerosity: Onerosity, bilateral: bool, consensual: bool
    ) -> None:
        self.label = label
        self.onerosity = onerosity
        self.bilateral = bilateral  # 双務（両方が債務を負う）か片務か
        self.consensual = consensual  # 諾成（合意だけで成立する）か要物か


def by_axis[V](axis: Callable[[ContractType], V]) -> dict[V, list[ContractType]]:
    """分類の軸の値ごとに、典型契約を定義の順に分ける。"""
    groups: dict[V, list[ContractType]] = {}
    for contract_type in ContractType:
        groups.setdefault(axis(contract_type), []).append(contract_type)
    return groups
```

<!-- replay: run -->
```text
4 passed
```

- **軸は、列挙型の値の属性**: `ContractType.SALE.onerosity` は `Onerosity.ONEROUS` です。13 の値の定義を 1 行ずつ読めば、表と同じ情報があります。`__init__` は、値の組を属性に分けます（第 9 章と同じ形）
- **2 値の軸は `bool`、名前を付けたい軸は列挙型**: 双務と諾成は、はい・いいえの 2 値なので `bool` にしました。対価の軸は、有償・無償という名前で表に出したいので、列挙型にしました
- **`by_axis` は、どの軸でも分けられる**: 軸を、典型契約を受け取って値を返す関数（`lambda t: t.onerosity`）として渡します。軸ごとに関数を書きません。`[V]` は、軸の値の型（`Onerosity` や `bool`）です。返す辞書の型が、軸に合わせて決まります
- **テストが、分類の事実を確かめる**: 「双務契約はすべて有償」「要物契約は消費貸借だけ」は、13 の定義から導かれる性質です。定義の 1 か所を書き誤ると、どちらかのテストが落ちます

### Red: 保証のテストを書く

`import` の行を書き換えて、テストを足します。

<!-- replay: imports practice/chapter18/test_contract_types.py -->
```python
from dataclasses import replace
from datetime import date

from lib.chapter10.organ_design import Violation
from practice.chapter18.contract_types import (
    Claim,
    ContractType,
    Guarantee,
    GuaranteeKind,
    Onerosity,
    by_axis,
    guarantee_violations,
    guarantor_liability,
)

T = ContractType
DAY = date(2026, 6, 1)
JOINT = GuaranteeKind.JOINT
LOAN = Claim("銀行", "架空技研", 800, DAY)
```

<!-- replay: add practice/chapter18/test_contract_types.py -->
```python
def test_連帯保証には抗弁がない() -> None:
    assert GuaranteeKind.ORDINARY.has_defenses is True
    assert JOINT.has_defenses is False
    assert JOINT.label == "連帯保証"


def test_書面でない保証は効力を生じない() -> None:
    oral = Guarantee(GuaranteeKind.ORDINARY, LOAN, DAY, in_writing=False)
    assert guarantee_violations(oral) == [
        Violation("第 446 条 第 2 項", "書面でしていない")
    ]
    assert guarantee_violations(Guarantee(GuaranteeKind.ORDINARY, LOAN, DAY)) == []


def test_個人根保証は極度額がなければ効力を生じない() -> None:
    no_cap = Guarantee(JOINT, LOAN, DAY, individual=True, revolving=True)
    assert [v.article for v in guarantee_violations(no_cap)] == [
        "第 465 条の 2 第 2 項"
    ]
    capped = Guarantee(JOINT, LOAN, DAY, individual=True, revolving=True, max_amount=1)
    assert guarantee_violations(capped) == []
    company = Guarantee(JOINT, LOAN, DAY, revolving=True)
    assert guarantee_violations(company) == []


def test_保証人は主たる債務の残高と極度額の小さいほうを負う() -> None:
    capped = Guarantee(
        JOINT, LOAN, DAY, individual=True, revolving=True, max_amount=500
    )
    assert guarantor_liability(capped) == 500
    small = replace(capped, principal=replace(LOAN, amount=300))
    assert guarantor_liability(small) == 300
    assert guarantor_liability(Guarantee(JOINT, LOAN, DAY)) == 800
    repaid = Guarantee(JOINT, replace(LOAN, amount=0), DAY)
    assert guarantor_liability(repaid) == 0
```

<!-- replay: run -->
```text
ImportError: cannot import name 'Claim'
```

### Green: 債権と保証

末尾に足します。

<!-- replay: add practice/chapter18/contract_types.py -->
```python
class ClaimOrigin(Enum):
    """債権が生じた原因"""

    CONTRACT = "契約"
    MALICIOUS_TORT = "悪意による不法行為"
    BODILY_INJURY = "人の生命又は身体の侵害"


@dataclass(frozen=True)
class Claim:
    """金銭の債権"""

    creditor: str
    debtor: str
    amount: int
    due_on: date
    origin: ClaimOrigin = ClaimOrigin.CONTRACT


class GuaranteeKind(Enum):
    """保証の種類"""

    ORDINARY = ("保証", True)
    JOINT = ("連帯保証", False)

    def __init__(self, label: str, has_defenses: bool) -> None:
        self.label = label
        self.has_defenses = has_defenses  # 催告の抗弁・検索の抗弁があるか


@dataclass(frozen=True)
class Guarantee:
    """保証"""

    kind: GuaranteeKind
    principal: Claim  # 主たる債務（債権者から見た債権）
    concluded_on: date
    in_writing: bool = True
    individual: bool = False  # 保証人が個人か
    revolving: bool = False  # 根保証（一定の範囲の不特定の債務の保証）か
    max_amount: int | None = None  # 極度額
    business_loan: bool = False  # 事業のための貸金等の債務を含むか
    notarized_on: date | None = None  # 保証意思を表示した公正証書の作成日


def _month_before(day: date) -> date:
    """前の月の同じ日（その日がなければ月末）。"""
    year, month = (day.year, day.month - 1) if day.month > 1 else (day.year - 1, 12)
    return date(year, month, min(day.day, monthrange(year, month)[1]))


def guarantee_violations(guarantee: Guarantee) -> list[Violation]:
    """保証が効力を生じない理由の一覧。"""
    found = []
    if not guarantee.in_writing:
        found.append(Violation("第 446 条 第 2 項", "書面でしていない"))
    if not guarantee.individual:
        return found
    if guarantee.revolving and guarantee.max_amount is None:
        found.append(Violation("第 465 条の 2 第 2 項", "極度額を定めていない"))
    if guarantee.business_loan:
        made = guarantee.notarized_on
        earliest = _month_before(guarantee.concluded_on)
        if made is None or not earliest <= made <= guarantee.concluded_on:
            found.append(Violation("第 465 条の 6", "1 か月以内の公正証書がない"))
    return found


def guarantor_liability(guarantee: Guarantee) -> int:
    """保証人が負う額。主たる債務の残高を超えず、極度額も超えない。"""
    balance = guarantee.principal.amount
    if guarantee.max_amount is None:
        return balance
    return min(balance, guarantee.max_amount)
```

<!-- replay: run -->
```text
8 passed
```

- **保証は、主たる債務を 1 つ持つ**: `Guarantee.principal` は `Claim` です。保証から債権への関連の多重度は `1` です。保証は、支える債権なしには存在しません
- **附従性は、残高から計算する**: `guarantor_liability` は、主たる債務の残高（`principal.amount`）を読みます。残高が 0 なら、保証人が負う額も 0 です。保証の側に「負う額」を値として持たせないので、債権の弁済と食い違いません
- **連帯保証は、抗弁を持たない種類**: 保証と連帯保証の違いは、`has_defenses` の 1 つの属性です。債権との多重度は同じです
- **違反の一覧は、第 10 章と同じ形**: 書面・極度額・公正証書の規則を順に確かめ、違反を `Violation` の一覧で返します。法人の保証人なら、個人の規則（極度額・公正証書）は確かめません

完成形のテストには、ここまでの 8 件に加えて、請負と委任の責任の対象、相殺の要件（互いの債権か、自働債権の弁済期、受働債権の原因の 3 通り）、事業のための貸金の公正証書の境界（9 通り）、法人の保証人、表のテストがあります。相殺の判定 `can_set_off` は、18.3 の 3 つの要件（互いの債権か、自働債権の弁済期、受働債権の原因）を順に確かめる関数です。章全体のテストは次のとおりです。

```bash
uv run pytest test/chapter18
```

```text
28 passed
```

## 18.5 データモデル

### 多重度を表にする

取引先・契約・債権・保証を、表にします。クラス図の「保証 → 債権 `1`」は、保証の表の外部キー `claim_id`（`NOT NULL`）になります。反対向きの「債権 → 保証 `0..*`」は、クラス図には描いていませんが、表では、同じ `claim_id` を持つ保証の行の数として現れます。

```python
CONTRACT_SCHEMA = f"""
CREATE TABLE counterparty (  -- 取引先
    id INTEGER PRIMARY KEY,
    code TEXT NOT NULL UNIQUE
);
CREATE TABLE contract (  -- 契約
    id INTEGER PRIMARY KEY,
    counterparty_id INTEGER NOT NULL REFERENCES counterparty (id),
    contract_type TEXT NOT NULL
        CHECK (contract_type IN ({", ".join(f"'{t.label}'" for t in ContractType)})),
    concluded_on TEXT NOT NULL
);
CREATE TABLE claim (  -- 債権と債務
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contract (id),
    direction TEXT NOT NULL CHECK (direction IN ('債権', '債務')),
    amount INTEGER NOT NULL CHECK (amount > 0),
    due_on TEXT NOT NULL
);
CREATE TABLE guarantee (  -- 保証
    id INTEGER PRIMARY KEY,
    claim_id INTEGER NOT NULL REFERENCES claim (id),
    guarantor TEXT NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ('保証', '連帯保証')),
    individual INTEGER NOT NULL CHECK (individual IN (0, 1)),
    revolving INTEGER NOT NULL CHECK (revolving IN (0, 1)),
    max_amount INTEGER,
    CHECK (NOT (individual = 1 AND revolving = 1 AND max_amount IS NULL))
);
"""
CONTRACT_TABLES = ("counterparty", "contract", "claim", "guarantee")
```

- **`CHECK` を列挙型から作る**: 契約の種類の `CHECK` は、`ContractType` のラベルを f 文字列で並べて作ります。13 の値を、コードと表に二重に書きません。種類を足すときは、列挙型だけを変えます
- **個人根保証の極度額を、表の制約にする**: `CHECK (NOT (individual = 1 AND revolving = 1 AND max_amount IS NULL))` は、第 465 条の 2 第 2 項を表で表したものです。極度額のない個人根保証は、表に入りません。ドメインモデルの `guarantee_violations` と、同じ規則を 2 か所に持つことになります。表の制約は「入れてはいけないデータ」を止め、ドメインモデルは「なぜだめか」を報告します

### 保証の数を数える

```python
def connect_contracts() -> sqlite3.Connection:
    """取引先・契約・債権・保証の表を持つデータベースを作る。"""
    connection = sqlite3.connect(":memory:")
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript(CONTRACT_SCHEMA)
    return connection


def load_contract_sample(connection: sqlite3.Connection) -> None:
    """共通データ（契約と債権）を入れる。"""
    for table in CONTRACT_TABLES:
        load_csv(connection, table, DATA_DIR / f"{table}.csv")


GUARANTEES_PER_CLAIM = """
SELECT claim.id, claim.direction, COUNT(guarantee.id)
FROM claim LEFT JOIN guarantee ON guarantee.claim_id = claim.id
GROUP BY claim.id
ORDER BY claim.id
"""


def guarantees_per_claim(
    connection: sqlite3.Connection,
) -> list[tuple[int, str, int]]:
    """債権・債務ごとの保証の数（保証のない債権も 0 件として並べる）。"""
    return connection.execute(GUARANTEES_PER_CLAIM).fetchall()
```

`LEFT JOIN` にするので、保証のない債権も、保証の数 0 として並びます。`JOIN` にすると、保証のない債権は結果から消えます。多重度の `0..*` の「0」を落とさないための選び方です。

## 18.6 予想の答え合わせ

次の内容を `practice/chapter18/answer.py` に保存して、`uv run python -m practice.chapter18.answer` で実行します。

```python
from dataclasses import replace
from datetime import date

from lib.chapter18.contract_types import (
    SERVICE_DUTIES,
    Claim,
    ContractType,
    Guarantee,
    GuaranteeKind,
    can_set_off,
    connect_contracts,
    guarantee_violations,
    guarantees_per_claim,
    guarantor_liability,
    load_contract_sample,
)

T = ContractType
for t in [T.GIFT, T.SALE, T.LOAN_FOR_CONSUMPTION, T.MANDATE]:
    bilateral = "双務" if t.bilateral else "片務"
    consensual = "諾成" if t.consensual else "要物"
    print(t.label, t.onerosity.value, bilateral, consensual)
print(SERVICE_DUTIES[T.WORK].value, SERVICE_DUTIES[T.MANDATE].value)
ours = Claim("架空技研", "C2", 1_000_000, date(2026, 6, 1))
theirs = Claim("C2", "架空技研", 800_000, date(2026, 12, 1))
print(
    can_set_off(ours, theirs, date(2026, 6, 1)),
    can_set_off(theirs, ours, date(2026, 6, 1)),
)
JOINT = GuaranteeKind.JOINT
loan = Claim("架空技研", "C5", 8_000_000, date(2026, 9, 30))
no_cap = Guarantee(JOINT, loan, date(2026, 6, 15), individual=True, revolving=True)
print([v.message for v in guarantee_violations(no_cap)])
print(guarantor_liability(replace(no_cap, max_amount=5_000_000)))
early = replace(no_cap, revolving=False, business_loan=True, notarized_on=date(2026, 4, 15))
print([v.message for v in guarantee_violations(early)])
connection = connect_contracts()
load_contract_sample(connection)
print(guarantees_per_claim(connection))
```

```text
贈与 無償 片務 諾成
売買 有償 双務 諾成
消費貸借 無償 片務 要物
委任 無償 片務 諾成
仕事の完成（結果） 善良な管理者の注意（過程）
True False
['極度額を定めていない']
5000000
['1 か月以内の公正証書がない']
[(1, '債権', 0), (2, '債権', 0), (3, '債務', 0), (4, '債務', 0), (5, '債務', 0), (6, '債権', 2), (7, '債務', 0), (8, '債権', 1)]
```

- 1 つ目の問い: 贈与は無償・片務・諾成、売買は有償・双務・諾成、消費貸借は無償・片務・要物、委任は無償・片務・諾成です（特約のない形）
- 2 つ目の問い: 請負は仕事の完成（結果）に、委任は委任事務の処理（過程。善良な管理者の注意をもって処理したか）に責任を負います
- 3 つ目の問い: 架空技研からは相殺できます（自働債権が弁済期にある）。C2 からは、6 月 1 日にはできません（C2 の債権の弁済期は 12 月 1 日）
- 4 つ目の問い: 極度額がなければ効力を生じません。極度額 500 万円なら、残高 800 万円のうち 500 万円を負います
- 5 つ目の問い: 生じません。公正証書は、締結の日前 1 か月以内に作らなければなりません

クラス図と ER 図は、実装とスキーマから生成したものです。

<!-- diagram: ch18-guarantee -->
```plantuml
@startuml
title 保証と債権（第 18 章）
hide empty members
class "Guarantee「保証」" as Guarantee {
  + concluded_on: date
  + in_writing: bool
  + individual: bool
  + revolving: bool
  + max_amount: int | None
  + business_loan: bool
  + notarized_on: date | None
}
enum "GuaranteeKind「保証の種類」" as GuaranteeKind {
  ORDINARY「保証」
  JOINT「連帯保証」
}
class "Claim「金銭の債権」" as Claim {
  + creditor: str
  + debtor: str
  + amount: int
  + due_on: date
}
enum "ClaimOrigin「債権が生じた原因」" as ClaimOrigin {
  CONTRACT「契約」
  MALICIOUS_TORT「悪意による不法行為」
  BODILY_INJURY「人の生命又は身体の侵害」
}
Guarantee --> "1" GuaranteeKind : kind
Guarantee --> "1" Claim : principal
Claim --> "1" ClaimOrigin : origin
@enduml
```

<!-- diagram: ch18-contract-tables -->
```plantuml
@startuml
title 取引先・契約・債権・保証の表（第 18 章）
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
  * contract_type : TEXT
  * concluded_on : TEXT
}
entity "claim「債権と債務」" as claim {
  * id : INTEGER <<PK>>
  --
  * contract_id : INTEGER <<FK>>
  * direction : TEXT
  * amount : INTEGER
  * due_on : TEXT
}
entity "guarantee「保証」" as guarantee {
  * id : INTEGER <<PK>>
  --
  * claim_id : INTEGER <<FK>>
  * guarantor : TEXT
  * kind : TEXT
  * individual : INTEGER
  * revolving : INTEGER
  max_amount : INTEGER
}
counterparty ||--o{ contract : counterparty_id
contract ||--o{ claim : contract_id
claim ||--o{ guarantee : claim_id
@enduml
```

見比べる観点です。

- **クラス図は片方向、ER 図は両方向**: クラス図では、保証が債権を指す矢印（`1`）だけがあります。債権は、自分の保証を知りません。ER 図では、外部キーの線に、両端の多重度（債権側 `||` = ちょうど 1、保証側 `o{` = 0 以上）が付きます。表は、どちら向きにも `JOIN` で辿れるからです
- **保証人は、クラスではなく文字列**: 表の `guarantor` は、保証人の記号（`P1`・`B1`）です。保証人の表を作ると、1 人が複数の債権を保証する多重度（保証人 1 対 保証 多）を描けます。練習問題で扱います
- **値の置き場所が違う**: クラス図の `GuaranteeKind` は列挙型で、ER 図の `kind` は `TEXT` の列（`CHECK` つき）です。抗弁の有無は、種類から導けるので、ドメインモデルにだけ置きます。債権も、クラスの `Claim` は債権者・債務者の名前と生じた原因（`origin`。相殺の判定に使う）を持ち、表の `claim` は契約への外部キーと向き（債権か債務か）を持ちます。表は契約の記録で、当事者は契約から引けます。原因の列は、判定を表で行うようになったら足します

## 18.7 規則で言うと

1. **分類の軸は、列挙型の値の属性にする。** 軸で分けるときは、軸を関数として渡す
2. **関連の多重度は、参照する側から書く。** 保証は債権を 1 つ参照し、債権は保証を参照しない。表では、参照する側に外部キーを置く
3. **導ける値は持たない。** 保証人の負う額は、主たる債務の残高と極度額から計算する

| 混同しやすい点 | モデルの違い |
| :--- | :--- |
| 有償と双務 | 2 つの別の軸です。典型契約の特約のない形では、双務契約はすべて有償ですが、利息付きの消費貸借のように、有償で片務の契約もあります |
| 請負と委任 | 責任の対象の値の違いです。請負は仕事の完成、委任は善良な管理者の注意です |
| 保証と連帯保証 | 種類の属性（抗弁の有無）の違いです。債権との多重度は同じです |
| 自働債権と受働債権 | 相殺の関数の引数の位置の違いです。弁済期を問うのは自働債権、原因（不法行為）を問うのは受働債権です |

**このモデルが成り立たない場面**: 分類は特約のない形で行い、学説で分かれる分類は、この記事の分類です。書面による消費貸借（諾成）、売買の予約、混合契約・非典型契約（秘密保持契約・フランチャイズ契約など）は扱いません。相殺の禁止のうち、差押えを受けた債権や、当事者の意思表示による禁止は扱いません。保証のうち、随伴性、保証人の求償、分別の利益、共同保証、物上保証（自分の財産を担保に出すが、債務は負わない）、担保物権、主たる債務者の情報提供義務、公正証書が要らない保証人（第 465 条の 9）、根保証の元本の確定は扱いません。

## 18.8 練習問題

| 種類 | 問題 |
| :--- | :--- |
| 想起 | 本文を閉じて、要物契約と、片務契約をすべて書いてください |
| 生成 | 2 つの軸を組み合わせて分ける `by_axes(first, second)` を、テストから書いてください。キーは 2 つの値の組です |
| 交互 | 第 13 章の種類株式の内容（9 つ）は `CHECK (feature IN (...))` を手で書きました。この章は列挙型から作りました。それぞれの利点を 1 つずつ挙げてください |
| 図 | 保証人の表 `guarantor`（記号と、個人か法人か）を足し、`guarantee` から外部キーで指す ER 図を描いてください。保証人と保証の多重度を書きます |

??? note "解答（先に自分で取り組んでから、開いてください）"

    **想起**: 要物契約は消費貸借です。片務契約は、贈与・消費貸借・使用貸借・委任・寄託・終身定期金です（特約のない形）。

    **生成**:

    ```python
    from collections.abc import Callable

    from lib.chapter18.contract_types import ContractType, Onerosity


    def by_axes[V, W](
        first: Callable[[ContractType], V], second: Callable[[ContractType], W]
    ) -> dict[tuple[V, W], list[ContractType]]:
        groups: dict[tuple[V, W], list[ContractType]] = {}
        for contract_type in ContractType:
            key = (first(contract_type), second(contract_type))
            groups.setdefault(key, []).append(contract_type)
        return groups


    def test_無償で要物の契約は消費貸借だけ() -> None:
        groups = by_axes(lambda t: t.onerosity, lambda t: t.consensual)
        assert groups[(Onerosity.GRATUITOUS, False)] == [
            ContractType.LOAN_FOR_CONSUMPTION
        ]
    ```

    **交互**: 手で書くと、表の定義だけを読んで値が分かります（Python を読まなくてよい）。列挙型から作ると、値をコードと表に二重に書かないので、食い違いません。

    **図**:

    <!-- diagram: manual -->
    ```plantuml
    @startuml
    hide circle
    entity "guarantor「保証人」" as guarantor {
      * id : INTEGER <<PK>>
      --
      * code : TEXT
      * individual : INTEGER
    }
    entity "guarantee「保証」" as guarantee {
      * id : INTEGER <<PK>>
      --
      * claim_id : INTEGER <<FK>>
      * guarantor_id : INTEGER <<FK>>
      * kind : TEXT
    }
    guarantor ||--o{ guarantee : guarantor_id
    @enduml
    ```

## 18.9 振り返り・まとめ

- 予想の 6 で、債権の側の多重度を `1` にしましたか。1 つの債権に保証は何個でも付けられるので、債権から見た保証は `0..*` です

この章では、次のことをしました。

- 典型契約を、列挙型の値の属性（3 つの軸）で分け、軸を関数として渡して分類した
- 保証から債権への関連を 1 つの参照にし、附従性を残高からの計算にした
- 個人根保証の極度額を、ドメインモデルの違反の一覧と、表の `CHECK` の両方で表した

次の第 19 章では、債権の **時効** を扱います。「知った時から 5 年」「行使できる時から 10 年」の 2 つの起算点、催告と承認による完成猶予と更新を、期間の計算と境界値のテストにします。
