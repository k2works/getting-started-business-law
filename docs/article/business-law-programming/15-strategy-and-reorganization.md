---
type: Article
title: "第 15 章: 方針の差し替えで事業再編の 5 つの手法を比べる"
description: "合併・会社分割・株式交換・株式移転・事業譲渡の違い（承継の方式・債権者の異議）、簡易と略式の手続き、反対株主の株式買取請求を題材に、手法ごとの方針を、関数を属性に持つ値オブジェクトとして差し替える。"
tags: [article,business-law-programming,python]
status: draft
generated: { by: claude-code, at: 2026-12-06T00:00:00Z }
---

# 第 15 章: 方針の差し替えで事業再編の 5 つの手法を比べる

## 15.1 この章の地図

会社は、ほかの会社と一緒になったり（合併）、事業の一部を切り出したり（会社分割）、親子の関係を作ったり（株式交換・株式移転）、事業を売ったり（事業譲渡）します。これらを **事業再編** と呼びます。

5 つの手法の手続きは、よく似ています。契約や計画を作り、株主総会の特別決議で承認し、反対する株主には株式の買い取りを求める権利を与え、必要なら債権者に異議を述べる機会を与えます。違うのは、**何がどう移るか** と、**どの手続きが要るか** の方針です。

この章では、手続きの流れを 1 つにし、手法ごとの違いを **方針**（`ReorganizationPolicy`）にまとめます。方針には、判定の **関数** も値として持たせます。手法を変えることは、方針を差し替えることになります（ストラテジー）。

| 項目 | 内容 |
| :--- | :--- |
| 経営法務の題材 | 合併・会社分割・株式交換・株式移転・事業譲渡の違い（承継の方式・債権者の異議の要否）、簡易組織再編（受ける側と出す側の基準）、略式組織再編（特別支配会社）、反対株主の株式買取請求、労働契約の承継 |
| 新しく使う Python | 関数をデータクラスの属性に持つ（`Callable[[Reorganization], bool]`）、`pytest.mark.parametrize` |
| 新しく使うモデリング | ストラテジー（方針の差し替え）、手法ごとの方針の表（`dict`） |
| 完成形 | 列挙型 `ReorganizationKind`「事業再編の手法」・`Side`「当事者の立場」・`Succession`「承継の方式」、値オブジェクト `Reorganization`「事業再編」・`ReorganizationPolicy`「再編の方針」、`POLICIES`、`is_simplified`・`is_short_form`・`requires_shareholder_approval`・`has_appraisal_right`・`requires_creditor_protection` |
| ファイル | 実装: `lib/chapter15/reorganization.py`／テスト: `test/chapter15/`（自分で書くときは `practice/chapter15/`） |
| 前提 | 第 7 章（関数を値として渡す）、第 9 章（割合の基準 `Threshold`） |

### 用語とコードの対応

| 経営法務の言葉 | 意味 | コードの名前 |
| :--- | :--- | :--- |
| 包括承継 | 権利と義務をまとめて引き継ぐこと。個別の同意は要らない | `Succession.UNIVERSAL` |
| 個別の移転 | 財産や契約を 1 つずつ移すこと。契約の相手方の同意が要る | `Succession.INDIVIDUAL` |
| 簡易組織再編 | 規模が小さいので、株主総会の承認を省ける手続き | `is_simplified` |
| 略式組織再編 | 相手方が議決権の 10 分の 9 以上を持つので、承認を省ける手続き | `is_short_form` |
| 特別支配会社 | ある会社の総株主の議決権の 10 分の 9 以上を持つ会社 | `controller_votes` |
| 株式買取請求 | 再編に反対する株主が、公正な価格での買い取りを求めること | `has_appraisal_right` |
| 債権者の異議 | 再編に異議を述べる機会を、債権者に与える手続き | `requires_creditor_protection` |

## 15.2 予想する

架空技研の純資産額は 5 億 4,500 万円（第 14 章の 2025 年 3 月期）、総資産額は 10 億円とします。

1. 架空技研が、ほかの会社を吸収合併し、その株主に 1 億円分の株式を交付します。架空技研の株主総会の承認は要りますか。1 億 1,000 万円分ならどうですか
2. 架空技研が、事業部門を会社分割でほかの会社に移します。移す資産の帳簿価額は 2 億円です。架空技研の株主総会の承認は要りますか
3. 議決権のすべてを架空技研が持つ子会社が、架空技研に吸収合併されます。子会社の株主総会の承認は要りますか。架空技研が議決権の 60% だけを持つ子会社ならどうですか
4. 株式交換で、完全親会社になる会社が、相手の株主に現金を渡します。完全親会社の債権者は、異議を述べられますか。株式だけを渡すならどうですか
5. 合併と事業譲渡で、取引先との契約は、それぞれどう移りますか
6. **図を描く**: 事業再編（手法・立場・額）と、手法ごとの方針（承継の方式・簡易にできる立場・債権者の異議の判定）のクラス図を描いてください

図の枠の例です。

<!-- diagram: manual -->
```plantuml
@startuml
hide empty members
class "Reorganization「事業再編」" as Reorganization {
  ?
}
class "ReorganizationPolicy「再編の方針」" as ReorganizationPolicy {
  ?
}
Reorganization ..> ReorganizationPolicy : ?
@enduml
```

## 15.3 事業再編の手法と手続き

### 5 つの手法

| 手法 | 何が移るか | 承継の方式 | 債権者の異議 | 条文（2026 年 12 月 6 日に確認） |
| :--- | :--- | :--- | :--- | :--- |
| 合併 | 消える会社の全部 | 包括承継 | 両方の会社で要る | 第 789 条 第 1 項 第 1 号、第 799 条 第 1 項 第 1 号 |
| 会社分割 | 事業に関する権利義務の全部または一部 | 包括承継 | 要る（分割する会社は、債務の履行を請求できなくなる債権者） | 第 789 条 第 1 項 第 2 号、第 799 条 第 1 項 第 2 号 |
| 株式交換 | 子会社になる会社の株式の全部 | 株式の取得 | 親会社が株式以外を渡すときに、親会社で要る | 第 799 条 第 1 項 第 3 号 |
| 株式移転 | 子会社になる会社の株式の全部（親会社を新しく作る） | 株式の取得 | 原則として要らない | 第 810 条 第 1 項 |
| 事業譲渡 | 事業（財産・契約を 1 つずつ） | 個別の移転 | 会社法の手続きはない（債務の引受けに債権者の同意が要る） | 第 467 条 |

- **包括承継と個別の移転**: 合併と会社分割では、権利と義務が、契約の相手方の同意なしにまとめて移ります。事業譲渡では、売買と同じく 1 つずつ移すので、契約を移すには相手方の同意が要ります
- **債権者の異議の期間**: 異議を述べられる期間は、1 か月を下れません（第 789 条 第 2 項。第 14 章の資本金の減少と同じ）
- 株式交換・株式移転で、子会社になる会社の新株予約権付社債を親会社が引き継ぐ場合は、社債権者の異議の手続きが要ります。この章のモデルでは扱いません
- **労働契約の承継**: 会社分割では、労働契約も、法律（労働契約承継法）の手続きに従って移ります。事業譲渡では、労働者の個別の同意が要ります。この章のモデルでは扱いません

### 共通の手続き

手法によらず、手続きの流れはよく似ています。

<!-- diagram: manual -->
```plantuml
@startuml
start
:契約・計画を作る;
:書面を備え置く（事前開示）;
if (簡易か略式に当たる？) then (いいえ)
  :株主総会の特別決議で承認する;
else (はい)
endif
if (簡易に当たる？) then (いいえ)
  :反対株主が株式の買い取りを請求できる;
else (はい)
endif
if (債権者の異議の手続きが要る？) then (はい)
  :公告・催告し、1 か月以上の期間を置く;
endif
:効力が生じる;
stop
@enduml
```

- 株主総会の承認は、特別決議です（第 309 条 第 2 項 第 11 号・第 12 号。第 9 章）
- この図のひし形が、この章で判定する 3 つの問いです。手法ごとの違いは、ひし形の答え方の違いです

### 簡易組織再編

規模の小さな再編は、株主総会の承認を省けます。基準は **5 分の 1** で、「超えない」ときに簡易になります。分母と分子は、立場によって違います。

| 立場 | 割合 | 当たる手法 | 条文 |
| :--- | :--- | :--- | :--- |
| 受ける側（存続する会社・承継する会社・親会社） | 交付する対価の額 ÷ 純資産額 | 吸収合併、吸収分割、株式交換、事業の全部の譲受け | 第 796 条 第 2 項、第 468 条 第 2 項 |
| 出す側（分割する会社・譲渡する会社） | 移す資産の帳簿価額 ÷ 総資産額 | 吸収分割、事業の重要な一部の譲渡 | 第 784 条 第 2 項、第 467 条 第 1 項 第 2 号 |

- 合併で消える会社と、株式交換で子会社になる会社には、簡易がありません。会社そのものがなくなる、または株主が入れ替わるので、規模が小さいとは言えないからです
- 株式移転には、受ける側の既存の会社がないので、簡易がありません
- 受ける側の簡易では、反対する株主が一定の数を超えると、株主総会の承認が要ります（第 796 条 第 3 項）。この章のモデルでは扱いません

### 略式組織再編

相手方が、自社の総株主の議決権の **10 分の 9 以上** を持つ（**特別支配会社**）なら、自社の株主総会の承認を省けます（第 784 条 第 1 項、第 796 条 第 1 項、第 468 条 第 1 項）。承認しても結果が変わらないからです。株式移転には相手方の会社がないので、略式はありません。

### 反対株主の株式買取請求

再編に反対する株主は、会社に、自分の株式を公正な価格で買い取るよう請求できます（第 785 条 第 1 項）。ただし、簡易に当たるときは、請求できません（同項 第 2 号）。略式では、請求できます（特別支配会社そのものは除く）。

## 15.4 ドメインモデル

### pytest.mark.parametrize

同じ形のテストを、入力と期待する値を変えて何度も書くときは、`@pytest.mark.parametrize(("引数の名前", ...), [(値の組), ...])` を、テストの関数に付けます。1 つの関数が、組ごとに 1 件のテストになります。この章のテストでは、手法と立場の組ごとに、簡易にできるかを並べます。組を表のように並べると、テストが **決定表** になります（第 10 章）。

### Red: 承継の方式と簡易・略式のテストを書く

`practice/chapter15/test_reorganization.py` に書きます。

<!-- replay: set practice/chapter15/test_reorganization.py -->
```python
from fractions import Fraction

import pytest

from practice.chapter15.reorganization import (
    POLICIES,
    Reorganization,
    ReorganizationKind,
    Side,
    Succession,
    is_short_form,
    is_simplified,
)

K = ReorganizationKind
A = Side.ACQUIRING
T = Side.TRANSFERRING


def deal(
    kind: ReorganizationKind,
    side: Side,
    amount: int,
    controller_votes: Fraction = Fraction(0),
    only_shares: bool = True,
) -> Reorganization:
    """基準（純資産額・総資産額）を 1,000 にした事業再編。"""
    return Reorganization(kind, side, amount, 1000, controller_votes, only_shares)


def test_合併と会社分割は包括承継で事業譲渡は個別の移転() -> None:
    assert POLICIES[K.MERGER].succession is Succession.UNIVERSAL
    assert POLICIES[K.COMPANY_SPLIT].succession is Succession.UNIVERSAL
    assert POLICIES[K.BUSINESS_TRANSFER].succession is Succession.INDIVIDUAL
    assert POLICIES[K.SHARE_EXCHANGE].succession is Succession.SHARES
    assert POLICIES[K.SHARE_TRANSFER].succession is Succession.SHARES


def test_対価が5分の1を超えなければ受ける側は簡易() -> None:
    assert is_simplified(deal(K.MERGER, A, 200)) is True
    assert is_simplified(deal(K.MERGER, A, 201)) is False


@pytest.mark.parametrize(
    ("kind", "side", "expected"),
    [
        (K.MERGER, T, False),
        (K.COMPANY_SPLIT, A, True),
        (K.COMPANY_SPLIT, T, True),
        (K.SHARE_EXCHANGE, A, True),
        (K.SHARE_EXCHANGE, T, False),
        (K.SHARE_TRANSFER, T, False),
        (K.BUSINESS_TRANSFER, A, True),
        (K.BUSINESS_TRANSFER, T, True),
    ],
)
def test_簡易にできる立場は手法ごとに決まる(
    kind: ReorganizationKind, side: Side, expected: bool
) -> None:
    assert is_simplified(deal(kind, side, 100)) is expected


def test_相手方が議決権の10分の9以上を持てば略式() -> None:
    nine_tenths = deal(K.MERGER, T, 900, controller_votes=Fraction(9, 10))
    below = deal(K.MERGER, T, 900, controller_votes=Fraction(899, 1000))
    assert is_short_form(nine_tenths) is True
    assert is_short_form(below) is False


def test_株式移転には相手方がなく略式にならない() -> None:
    transfer = deal(K.SHARE_TRANSFER, T, 900, controller_votes=Fraction(1))
    assert is_short_form(transfer) is False


@pytest.mark.parametrize(
    "kind",
    [K.MERGER, K.COMPANY_SPLIT, K.SHARE_EXCHANGE, K.BUSINESS_TRANSFER],
)
def test_相手方のある手法は略式にできる(kind: ReorganizationKind) -> None:
    short = deal(kind, T, 900, controller_votes=Fraction(9, 10))
    assert is_short_form(short) is True
```

<!-- replay: run -->
```text
ModuleNotFoundError
```

### Green: 手法ごとの方針の表

<!-- replay: set practice/chapter15/reorganization.py -->
```python
from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum
from fractions import Fraction

from lib.chapter09.resolution import Threshold

SIMPLIFIED_LIMIT = Threshold(Fraction(1, 5), inclusive=False)
SHORT_FORM = Threshold(Fraction(9, 10), inclusive=True)


class ReorganizationKind(Enum):
    """事業再編の手法"""

    MERGER = "合併"
    COMPANY_SPLIT = "会社分割"
    SHARE_EXCHANGE = "株式交換"
    SHARE_TRANSFER = "株式移転"
    BUSINESS_TRANSFER = "事業譲渡"


class Side(Enum):
    """当事者の立場"""

    ACQUIRING = "受ける側"
    TRANSFERRING = "出す側"


class Succession(Enum):
    """承継の方式"""

    UNIVERSAL = "包括承継"
    INDIVIDUAL = "個別の移転"
    SHARES = "株式の取得"


@dataclass(frozen=True)
class Reorganization:
    """事業再編"""

    kind: ReorganizationKind
    side: Side
    amount: int  # 受ける側は交付する対価の額、出す側は移す資産の帳簿価額
    base: int  # 受ける側は純資産額、出す側は総資産額
    controller_votes: Fraction = Fraction(0)  # 相手方が持つ自社の議決権の割合
    only_shares: bool = True  # 対価が株式だけか


def always(deal: Reorganization) -> bool:
    return True


def never(deal: Reorganization) -> bool:
    return False


def acquirer_pays_other_than_shares(deal: Reorganization) -> bool:
    return deal.side is Side.ACQUIRING and not deal.only_shares


@dataclass(frozen=True)
class ReorganizationPolicy:
    """再編の方針"""

    succession: Succession
    simplifiable: frozenset[Side]
    has_counterparty: bool
    creditor_protection: Callable[[Reorganization], bool]


K = ReorganizationKind
BOTH = frozenset(Side)
POLICIES: dict[ReorganizationKind, ReorganizationPolicy] = {
    K.MERGER: ReorganizationPolicy(
        Succession.UNIVERSAL, frozenset({Side.ACQUIRING}), True, always
    ),
    K.COMPANY_SPLIT: ReorganizationPolicy(Succession.UNIVERSAL, BOTH, True, always),
    K.SHARE_EXCHANGE: ReorganizationPolicy(
        Succession.SHARES,
        frozenset({Side.ACQUIRING}),
        True,
        acquirer_pays_other_than_shares,
    ),
    K.SHARE_TRANSFER: ReorganizationPolicy(
        Succession.SHARES, frozenset(), False, never
    ),
    K.BUSINESS_TRANSFER: ReorganizationPolicy(Succession.INDIVIDUAL, BOTH, True, never),
}


def is_simplified(deal: Reorganization) -> bool:
    """簡易の手続き（株主総会の承認が要らない）に当たるか。"""
    if deal.side not in POLICIES[deal.kind].simplifiable:
        return False
    return not SIMPLIFIED_LIMIT.is_met(deal.amount, deal.base)


def is_short_form(deal: Reorganization) -> bool:
    """略式の手続き（相手方が特別支配会社）に当たるか。"""
    if not POLICIES[deal.kind].has_counterparty:
        return False
    votes = deal.controller_votes
    return SHORT_FORM.is_met(votes.numerator, votes.denominator)
```

<!-- replay: run -->
```text
16 passed
```

- **事業再編は、1 社の立場から見た値**: 合併の受ける側と出す側は、同じ合併でも別の `Reorganization` です。手続きは、会社ごと（株主総会・債権者ごと）に要るからです。額と基準も、立場によって意味が変わります（受ける側は対価と純資産額、出す側は資産と総資産額）
- **方針は、手法ごとの値の組**: `ReorganizationPolicy` は、承継の方式・簡易にできる立場の集合・相手方がいるか・債権者の異議の判定、の 4 つを持ちます。`POLICIES` は、手法から方針を引く表です
- **判定の関数を、属性に持つ**: 債権者の異議の要否は、手法によって「いつも要る」「要らない」「親会社が株式以外を渡すときだけ要る」と、判定の形が違います。値（`True`・`False`）では足りないので、`Callable[[Reorganization], bool]` の関数を持たせます。第 7 章の仕様と同じく、関数を値として扱います
- **`always` と `never`**: 引数を使わない関数ですが、ほかの判定と同じ形（事業再編を受け取って真偽を返す）にそろえるために、引数を受け取ります
- **割合の基準は、第 9 章の `Threshold`**: 簡易は「5 分の 1 を超えない」なので、「を超える」の基準を満たさないときです。略式は「10 分の 9 以上」です

### Red: 承認・買取請求・債権者の異議のテストを書く

`import` の行を書き換えて、テストを足します。

<!-- replay: imports practice/chapter15/test_reorganization.py -->
```python
from fractions import Fraction

import pytest

from practice.chapter15.reorganization import (
    POLICIES,
    Reorganization,
    ReorganizationKind,
    Side,
    Succession,
    has_appraisal_right,
    is_short_form,
    is_simplified,
    requires_creditor_protection,
    requires_shareholder_approval,
)

K = ReorganizationKind
A = Side.ACQUIRING
T = Side.TRANSFERRING
```

<!-- replay: add practice/chapter15/test_reorganization.py -->
```python
def test_簡易か略式なら株主総会の承認が要らない() -> None:
    assert requires_shareholder_approval(deal(K.MERGER, A, 201)) is True
    assert requires_shareholder_approval(deal(K.MERGER, A, 200)) is False
    short = deal(K.MERGER, T, 900, controller_votes=Fraction(9, 10))
    assert requires_shareholder_approval(short) is False


def test_簡易なら反対株主の買取請求権はない() -> None:
    assert has_appraisal_right(deal(K.COMPANY_SPLIT, T, 200)) is False
    short = deal(K.MERGER, T, 900, controller_votes=Fraction(9, 10))
    assert has_appraisal_right(short) is True


@pytest.mark.parametrize(
    ("kind", "side", "only_shares", "expected"),
    [
        (K.MERGER, A, True, True),
        (K.MERGER, T, True, True),
        (K.COMPANY_SPLIT, T, True, True),
        (K.SHARE_EXCHANGE, A, True, False),
        (K.SHARE_EXCHANGE, A, False, True),
        (K.SHARE_EXCHANGE, T, False, False),
        (K.SHARE_TRANSFER, T, True, False),
        (K.BUSINESS_TRANSFER, T, False, False),
    ],
)
def test_債権者の異議の手続きの要否は方針の関数で決まる(
    kind: ReorganizationKind, side: Side, only_shares: bool, expected: bool
) -> None:
    target = deal(kind, side, 500, only_shares=only_shares)
    assert requires_creditor_protection(target) is expected
```

<!-- replay: run -->
```text
ImportError: cannot import name 'has_appraisal_right'
```

### Green: 方針を引いて判定する

末尾に足します。

<!-- replay: add practice/chapter15/reorganization.py -->
```python
def requires_shareholder_approval(deal: Reorganization) -> bool:
    """株主総会の特別決議による承認が要るか。"""
    return not (is_simplified(deal) or is_short_form(deal))


def has_appraisal_right(deal: Reorganization) -> bool:
    """反対株主に株式買取請求権があるか。"""
    return not is_simplified(deal)


def requires_creditor_protection(deal: Reorganization) -> bool:
    """債権者の異議の手続きが要るか。"""
    return POLICIES[deal.kind].creditor_protection(deal)
```

<!-- replay: run -->
```text
26 passed
```

- **手法による分岐を書かない**: 3 つの関数のどれにも、`if deal.kind is K.MERGER` のような分岐がありません。手法の違いは、すべて `POLICIES` の方針にあります。6 つ目の手法（株式交付など）を足すときは、方針を 1 行足せば、判定の関数は変わりません
- **`POLICIES[deal.kind].creditor_protection(deal)`**: 表から方針を引き、方針が持つ関数を、事業再編を渡して呼びます。どの関数が呼ばれるかは、実行するまで決まりません。これが「方針の差し替え」です

これで、完成形のテストがそろいました。章全体のテストは次のとおりです。

```bash
uv run pytest test/chapter15
```

```text
26 passed
```

## 15.5 データモデル

この章では、表を足しません。手法ごとの方針は、会社ごとに変わらず、法律が決めるものです。会社のデータではなく、**規則** なので、コードに置きます。

方針を表に入れると、`creditor_protection` のような判定の関数を、表の値で表せません。「親会社が株式以外を渡すときだけ」を列で表そうとすると、列が判定の数だけ増え、判定の組み立てを SQL とコードの 2 か所に書くことになります。第 13 章の 9 つの内容を `CHECK` で限ったのと同じく、**法律が決める少数の値と規則は、コードに置く** のが、この連載の方針です。

再編の結果、会社どうしの親子の関係が変わります。その関係は、次の第 16 章で表にします。

## 15.6 予想の答え合わせ

次の内容を `practice/chapter15/answer.py` に保存して、`uv run python -m practice.chapter15.answer` で実行します。

```python
from fractions import Fraction

from lib.chapter15.reorganization import (
    POLICIES,
    Reorganization,
    ReorganizationKind,
    Side,
    requires_creditor_protection,
    requires_shareholder_approval,
)

K = ReorganizationKind
NET_ASSETS = 545_000_000
TOTAL_ASSETS = 1_000_000_000
for amount in [100_000_000, 110_000_000]:
    merger = Reorganization(K.MERGER, Side.ACQUIRING, amount, NET_ASSETS)
    print(requires_shareholder_approval(merger))
split = Reorganization(K.COMPANY_SPLIT, Side.TRANSFERRING, 200_000_000, TOTAL_ASSETS)
print(requires_shareholder_approval(split))
for votes in [Fraction(1), Fraction(6, 10)]:
    absorbed = Reorganization(K.MERGER, Side.TRANSFERRING, 1, 1, votes)
    print(requires_shareholder_approval(absorbed))
for only_shares in [False, True]:
    exchange = Reorganization(K.SHARE_EXCHANGE, Side.ACQUIRING, 1, 1, only_shares=only_shares)
    print(requires_creditor_protection(exchange))
print(POLICIES[K.MERGER].succession.value, POLICIES[K.BUSINESS_TRANSFER].succession.value)
```

```text
False
True
False
False
True
True
False
包括承継 個別の移転
```

- 1 つ目の問い: 1 億円は純資産額の約 18.3% で、5 分の 1 を超えないので簡易です。承認は要りません。1 億 1,000 万円は約 20.2% で、承認が要ります
- 2 つ目の問い: 2 億円は総資産額のちょうど 5 分の 1 で、「超えない」ので簡易です。承認は要りません。純資産額（5 億 4,500 万円）で割ると 5 分の 1 を超えますが、出す側の分母は総資産額です
- 3 つ目の問い: 議決権のすべてを持つなら、架空技研は特別支配会社なので略式です。子会社の承認は要りません。60% では 10 分の 9 に届かないので、承認が要ります。特別決議（3 分の 2 以上）にも届かないので、ほかの株主の賛成も要ります
- 4 つ目の問い: 現金を渡すなら、親会社の債権者は異議を述べられます。会社の財産が外に出るからです。株式だけなら、要りません
- 5 つ目の問い: 合併は包括承継なので、契約は相手方の同意なしに移ります。事業譲渡は個別の移転なので、相手方の同意が要ります

クラス図は、完成した実装から生成したものです。

<!-- diagram: ch15-reorganization -->
```plantuml
@startuml
title 事業再編の方針（第 15 章）
hide empty members
class "Reorganization「事業再編」" as Reorganization {
  + amount: int
  + base: int
  + controller_votes: Fraction
  + only_shares: bool
}
enum "ReorganizationKind「事業再編の手法」" as ReorganizationKind {
  MERGER「合併」
  COMPANY_SPLIT「会社分割」
  SHARE_EXCHANGE「株式交換」
  SHARE_TRANSFER「株式移転」
  BUSINESS_TRANSFER「事業譲渡」
}
enum "Side「当事者の立場」" as Side {
  ACQUIRING「受ける側」
  TRANSFERRING「出す側」
}
class "ReorganizationPolicy「再編の方針」" as ReorganizationPolicy {
  + has_counterparty: bool
  + creditor_protection: Callable[[Reorganization], bool]
}
enum "Succession「承継の方式」" as Succession {
  UNIVERSAL「包括承継」
  INDIVIDUAL「個別の移転」
  SHARES「株式の取得」
}
Reorganization --> "1" ReorganizationKind : kind
Reorganization --> "1" Side : side
ReorganizationPolicy --> "1" Succession : succession
ReorganizationPolicy --> "*" Side : simplifiable
@enduml
```

見比べる観点です。

- **事業再編から方針への関連が、図にない**: `Reorganization` は方針を属性に持たず、手法（`kind`）を持つだけです。方針は、`POLICIES` の表を通して引きます。手で描いた図で、事業再編が方針を持つ関連を描いたなら、それも 1 つの設計です（練習問題）
- **方針の `creditor_protection` の型に、事業再編が出てくる**: `Callable[[Reorganization], bool]` は、「事業再編を受け取って真偽を返す関数」です。方針は、事業再編を **使う** 側です
- **簡易にできる立場は、立場の集合**: `simplifiable` から `Side` への `*` の関連です。空の集合（株式移転）も、2 つの立場（会社分割・事業譲渡）も、同じ形で表せます

## 15.7 規則で言うと

1. **手順が共通で、判断だけが違うときは、判断を方針にまとめる。** 手順のコードに、手法による分岐を書かない
2. **値で表せない判断は、関数を方針の属性にする。** 関数の型（引数と戻り値）をそろえる
3. **方針は、種類から引く表に置く。** 種類を足すときは、表に 1 行足す

| 混同しやすい点 | モデルの違い |
| :--- | :--- |
| 会社分割と事業譲渡 | 承継の方式の違いです。会社分割は包括承継（同意が要らない）、事業譲渡は個別の移転（同意が要る）。債権者の異議の手続きも、会社分割にはあり、事業譲渡にはありません |
| 株式交換と株式移転 | 親会社が既存の会社か、新しく作る会社かの違いです。株式移転には相手方がないので、簡易も略式もありません |
| 簡易と略式 | 判定の元が違います。簡易は額の割合（規模）、略式は相手方の議決権の割合（支配）です。基準も、5 分の 1 を「超えない」と、10 分の 9「以上」で違います |
| 受ける側の簡易と出す側の簡易 | 割合の分母が違います。受ける側は純資産額、出す側は総資産額です |
| 簡易と株式買取請求 | 簡易なら、買取請求ができません。略式では、できます |

**このモデルが成り立たない場面**: 新設合併・新設分割（新しい会社を作る合併・分割）の細かな違い、合併の対価が譲渡制限株式の場合などの簡易・略式の例外（第 796 条 第 1 項 ただし書、第 2 項 ただし書）、受ける側の簡易で反対株主が多い場合の承認（第 796 条 第 3 項）、子会社の株式の譲渡（第 467 条 第 1 項 第 2 号の 2）は扱いません。三角合併（親会社の株式を対価にする合併）、株式交付、労働契約の承継、差止請求、無効の訴えも扱いません。会社分割で、分割する会社の債権者のうち、債務の履行を請求できる債権者は異議を述べられませんが、このモデルでは、会社分割をいつも「要る」としています。

## 15.8 練習問題

| 種類 | 問題 |
| :--- | :--- |
| 想起 | 本文を閉じて、5 つの手法の承継の方式と、債権者の異議の要否を表に書いてください |
| 生成 | 株式交付（ある会社が、他の会社を子会社にするために、その株式を譲り受け、自社の株式を交付する手法）を、方針の表に足すとします。承継の方式を「株式の取得」、簡易にできる立場を受ける側、債権者の異議の判定を株式交換と同じにして、テストから足してください（列挙型の値の追加を含みます） |
| 交互 | 第 12 章の設立の手続きは、方法（発起設立・募集設立）が遷移の表を持ちました。この章の方針と、どこが同じで、どこが違いますか |
| 図 | `Reorganization` が `ReorganizationPolicy` を属性として持つ設計のクラス図を描き、この章の設計と比べて、利点と欠点を 1 つずつ挙げてください |

??? note "解答（先に自分で取り組んでから、開いてください）"

    **想起**: 15.3 節の表と見比べてください。

    **生成**: 列挙型に値を足し、`POLICIES` に 1 行足します。判定の関数は変わりません。テストは、`lib/` を変えずに確かめられる形で書くと、次のようになります。

    ```python
    from lib.chapter15.reorganization import (
        POLICIES,
        ReorganizationKind,
        ReorganizationPolicy,
        Side,
        Succession,
    )

    exchange = POLICIES[ReorganizationKind.SHARE_EXCHANGE]
    SHARE_DELIVERY = ReorganizationPolicy(
        Succession.SHARES,
        frozenset({Side.ACQUIRING}),
        True,
        exchange.creditor_protection,
    )


    def test_株式交付の方針は株式交換と同じ判定を使う() -> None:
        assert SHARE_DELIVERY.creditor_protection is exchange.creditor_protection
        assert SHARE_DELIVERY.simplifiable == exchange.simplifiable
    ```

    **交互**: 同じところは、種類（方法・手法）が、振る舞いの違いを値として持つことです。違うところは、設立の方法は遷移の表（データ）を持ち、この章の方針は判定の関数（振る舞い）も持つことです。

    **図**:

    <!-- diagram: manual -->
    ```plantuml
    @startuml
    hide empty members
    class "Reorganization「事業再編」" as Reorganization {
      + amount: int
      + base: int
    }
    class "ReorganizationPolicy「再編の方針」" as ReorganizationPolicy {
      + creditor_protection: Callable[[Reorganization], bool]
    }
    Reorganization --> "1" ReorganizationPolicy : policy
    @enduml
    ```

    利点は、方針を差し替えた事業再編を、表を通さずに作れることです（テストで、架空の方針を渡せます）。欠点は、手法（`kind`）と方針が食い違う値（合併なのに事業譲渡の方針）を作れてしまうことです。

## 15.9 振り返り・まとめ

- 予想の 2 で、分母を純資産額にしませんでしたか。立場で分母が変わることを、事業再編の値が「1 社の立場」を持つことで表しました
- 予想の 3 は、同じ合併でも、相手方が議決権をどれだけ持つかで答えが変わりました。手法ではなく、事業再編の値の属性で決まる判定です

この章では、次のことをしました。

- 5 つの手法の違いを、承継の方式・簡易にできる立場・債権者の異議の判定を持つ方針にまとめた
- 判定の関数を方針の属性にし、手法による分岐を持たない 3 つの判定を書いた
- 簡易（5 分の 1 を超えない）と略式（10 分の 9 以上）を、第 9 章の割合の基準で判定した

次の第 16 章では、再編の結果として生まれる **親会社と子会社** を扱います。会社が会社を持つ関係は、同じクラス（表）が自分を指す **自己参照** の関連になり、子会社の子会社をたどる **再帰** の問い合わせが要ります。第 3 部の到達チェックもあります。
