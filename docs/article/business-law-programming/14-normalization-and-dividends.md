---
type: Article
title: "第 14 章: 正規化と導出属性で分配可能額を求める"
description: "資本金・準備金・剰余金、剰余金の配当の制限（分配可能額と純資産額の下限）、準備金の積立て、資本金の額の減少と債権者の異議を題材に、導ける値を表に持たない正規化と、円の端数を明示して丸める Decimal を使う。"
tags: [article,business-law-programming,python]
status: draft
generated: { by: claude-code, at: 2026-12-06T00:00:00Z }
---

# 第 14 章: 正規化と導出属性で分配可能額を求める

## 14.1 この章の地図

第 13 章で集めたお金は、貸借対照表の **純資産の部** に載ります。会社は、利益を株主に配当できますが、いくらでも配ってよいわけではありません。配りすぎると、会社にお金を貸している **債権者** が困るからです。会社法は、配当できる額の上限（**分配可能額**）と、配当のたびに積み立てる額（**準備金**）を決めています。

純資産の部には、資本金・準備金・剰余金・純資産額・分配可能額と、たくさんの額が並びます。このうち、**ほかの額から計算できる額** があります。この章では、計算できる額を表の列に持たない設計（**正規化**）と、クラスの **導出属性** を学びます。お金の計算には、端数の丸めを明示できる `Decimal` を使います。

| 項目 | 内容 |
| :--- | :--- |
| 経営法務の題材 | 資本金・資本準備金・利益準備金・剰余金、分配可能額（自己株式）、純資産額 300 万円の下限、準備金の積立て（10 分の 1、資本金の 4 分の 1 まで）、資本金の額の減少と債権者の異議 |
| 新しく使う Python | `decimal.Decimal`、`quantize` と丸めの指定（`ROUND_UP`）、`dataclasses.replace` |
| 新しく使うモデリング | 導出属性、正規化（計算できる列を持たない）、正規化の前と後の ER 図 |
| 完成形 | 値オブジェクト `BalanceSheet`「純資産の部」（導出属性 `reserves`・`surplus`・`net_assets`）、`distributable_amount`・`reserve_to_set_aside`・`dividend_violations`・`pay_dividend`・`capital_reduction_violations`、表 `balance_sheet` と `balance_sheet_on` |
| ファイル | 実装: `lib/chapter14/dividends.py`／共通データ: `data/balance_sheet.csv`／テスト: `test/chapter14/`（自分で書くときは `practice/chapter14/`） |
| 前提 | 第 8 章（表）、第 10 章（違反の一覧）、第 13 章（株式） |

### 用語とコードの対応

| 経営法務の言葉 | 意味 | コードの名前 |
| :--- | :--- | :--- |
| 資本金 | 株主が払い込んだ額のうち、資本金にした額 | `capital` |
| 資本準備金 | 払い込んだ額のうち資本金にしなかった額など | `capital_reserve` |
| 利益準備金 | 利益からの配当に合わせて積み立てた額 | `retained_reserve` |
| 準備金 | 資本準備金と利益準備金の合計 | `reserves` |
| 剰余金 | その他資本剰余金とその他利益剰余金の合計（この記事の定義） | `surplus` |
| 自己株式 | 会社が持っている自社の株式 | `treasury_stock` |
| 純資産額 | 純資産の部の合計 | `net_assets` |
| 分配可能額 | 配当などで株主に渡せる額の上限 | `distributable_amount` |

## 14.2 予想する

架空技研の 2025 年 3 月期の純資産の部は、次のとおりです。

| 項目 | 額 |
| :--- | ---: |
| 資本金 | 3 億円 |
| 資本準備金 | 5,000 万円 |
| その他資本剰余金 | 2,000 万円 |
| 利益準備金 | 1,000 万円 |
| その他利益剰余金 | 1 億 8,000 万円 |
| 自己株式 | △ 1,500 万円 |

1. 純資産額と、分配可能額はいくらですか
2. 1 億円を配当するとき、積み立てる準備金はいくらですか
3. 2026 年 3 月期は、利益準備金が 2,000 万円、その他利益剰余金が 2 億 3,000 万円になりました（ほかは同じ）。8,000 万円を配当するとき、積み立てる準備金はいくらですか
4. 12,345,675 円を配当するとき、10 分の 1 は 1,234,567.5 円です。準備金に積み立てる額を、円で決めてください。Python で `12345675 * 0.1` を計算すると、何が表示されますか
5. **図を描く**: 純資産の部を、決算日ごとに 1 行持つ表の ER 図を描いてください。上の表の 6 つの額のほかに、純資産額と分配可能額の列も持たせるべきかを考えます

図の枠の例です。

<!-- diagram: manual -->
```plantuml
@startuml
hide circle
entity "?「純資産の部」" as balance_sheet {
  * company_id : INTEGER <<PK>>
  * closing_date : TEXT <<PK>>
  --
  ?
}
@enduml
```

## 14.3 配当の規則

### 純資産の部

純資産の部は、出どころで分かれます（2026 年 12 月 6 日に、会社法の条文で確かめました。以下同じ）。

- **株主が払い込んだ額**: 原則として資本金にし、2 分の 1 までは資本金にせず、資本準備金にできます（第 445 条 第 1 項〜第 3 項）
- **会社が稼いだ額**: 利益剰余金です。配当に合わせて積み立てた分が利益準備金、残りがその他利益剰余金です
- **自己株式**: 会社が自社の株式を買い取った額で、純資産から引きます

この記事では、**剰余金** を「その他資本剰余金とその他利益剰余金の合計」とします。会社法の剰余金の定義（第 446 条）は、最終事業年度の末日の後の変動も足し引きする、もっと複雑なものです。

### 分配可能額と純資産額の下限

剰余金の配当で株主に渡す額は、効力が生じる日の **分配可能額** を超えてはなりません（第 461 条 第 1 項 第 8 号）。分配可能額は、剰余金の額などから、自己株式の帳簿価額などを引いた額です（同条 第 2 項）。この記事では、

> 分配可能額 = 剰余金 − 自己株式の帳簿価額

とします。臨時計算書類、最終事業年度の末日の後の自己株式の処分、のれんなどの調整（法務省令で定める額）は扱いません。

また、**純資産額が 300 万円を下回る** 会社は、剰余金の配当ができません（第 458 条）。会社を作るのに資本金の下限はありませんが、純資産がごくわずかな会社が配当で財産を外に出すことを防ぎます。

### 準備金の積立て

剰余金の配当をするときは、配当で減る剰余金の額の **10 分の 1** を、準備金（資本準備金か利益準備金）として積み立てます（第 445 条 第 4 項）。法務省令（会社計算規則 第 22 条）で、準備金の合計が **資本金の 4 分の 1** に達するまででよいとされています。

> 積み立てる額 = 「配当の 10 分の 1」と「資本金の 4 分の 1 − 準備金」の小さいほう（0 を下回れば 0）

会社計算規則 第 22 条の本文は、この記事を書いた時点で一次情報を読めていません。大学の講義資料（同志社大学「会社法」の配布資料）で、10 分の 1 と資本金の 4 分の 1 の上限を確かめました。資本準備金と利益準備金のどちらに積むかは、配当の原資（その他資本剰余金か、その他利益剰余金か）で決まります。この記事では、その他利益剰余金から配当し、利益準備金に積むものとします。

10 分の 1 に円未満の端数が出たときの扱いを、法令の条文から読み取れませんでした。この記事では、**円未満を切り上げる** ことにします（積み立てる額が少なくならない、安全な側です）。

### 資本金の額の減少と債権者の異議

資本金の額は、株主総会の決議で減らせます（第 447 条 第 1 項）。資本金や準備金を減らすと、債権者は異議を述べられます（第 449 条 第 1 項）。会社は、異議を述べられる期間などを官報に公告し、知れている債権者に個別に催告します。この期間は **1 か月を下ることができません**（同条 第 2 項）。減らせる額は、その時の資本金の額までです（第 447 条 第 2 項。本文は読めていません）。

## 14.4 ドメインモデル

### お金は Decimal で持つ

Python の小数（`float`）は、2 進数で近い値を持つので、`0.1 * 3` が `0.30000000000000004` になります。お金の計算では、`decimal.Decimal` を使います。

- `Decimal("0.1")` は、10 進数の 0.1 をそのまま持ちます。`Decimal(0.1)` と書くと、`float` の誤差ごと持ってしまうので、小数は **文字列** から作ります
- 整数は `Decimal(300_000_000)` のように、そのまま渡せます
- 端数の丸めは、`quantize(Decimal("1"), rounding=ROUND_UP)` のように、**どこで（円）・どう丸めるか（切り上げ）** を明示します。丸めの決め方が、コードに書き残ります

### Red: 純資産の部のテストを書く

`practice/chapter14/test_dividends.py` に書きます。

<!-- replay: set practice/chapter14/test_dividends.py -->
```python
from decimal import Decimal

from practice.chapter14.dividends import BalanceSheet, distributable_amount

M = Decimal(1_000_000)
FY2025 = BalanceSheet(300 * M, 50 * M, 20 * M, 10 * M, 180 * M, 15 * M)
FY2026 = BalanceSheet(300 * M, 50 * M, 20 * M, 20 * M, 230 * M, 15 * M)


def test_準備金と剰余金と純資産額を導く() -> None:
    assert FY2025.reserves == 60 * M
    assert FY2025.surplus == 200 * M
    assert FY2025.net_assets == 545 * M


def test_分配可能額は剰余金から自己株式を引いた額() -> None:
    assert distributable_amount(FY2025) == 185 * M
    assert distributable_amount(FY2026) == 235 * M
```

<!-- replay: run -->
```text
ModuleNotFoundError
```

### Green: 6 つの額と、3 つの導出属性

<!-- replay: set practice/chapter14/dividends.py -->
```python
from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class BalanceSheet:
    """純資産の部"""

    capital: Decimal  # 資本金
    capital_reserve: Decimal  # 資本準備金
    other_capital_surplus: Decimal  # その他資本剰余金
    retained_reserve: Decimal  # 利益準備金
    other_retained_earnings: Decimal  # その他利益剰余金
    treasury_stock: Decimal = Decimal(0)  # 自己株式（帳簿価額）

    @property
    def reserves(self) -> Decimal:
        """準備金"""
        return self.capital_reserve + self.retained_reserve

    @property
    def surplus(self) -> Decimal:
        """剰余金"""
        return self.other_capital_surplus + self.other_retained_earnings

    @property
    def net_assets(self) -> Decimal:
        """純資産額"""
        return self.capital + self.reserves + self.surplus - self.treasury_stock


def distributable_amount(sheet: BalanceSheet) -> Decimal:
    """分配可能額（臨時計算書類・のれんなどの調整は扱わない）。"""
    return sheet.surplus - sheet.treasury_stock
```

<!-- replay: run -->
```text
2 passed
```

- **持つのは 6 つの額だけ**: 準備金・剰余金・純資産額は、6 つの額から計算できます。`@property` で、呼ぶたびに計算する **導出属性** にします。図では `/ reserves` のように `/` が付きます
- **持たない理由**: 純資産額を属性に持つと、利益準備金を変えたときに、純資産額も同時に変えなければなりません。変え忘れると、2 つの額が食い違います。計算できる値は、計算する場所を 1 つにします
- `M = Decimal(1_000_000)` は、テストで「百万円」を短く書くための値です

### Red: 配当のテストを書く

`import` の行を書き換えて、テストを足します。

<!-- replay: imports practice/chapter14/test_dividends.py -->
```python
from decimal import Decimal

import pytest

from lib.chapter10.organ_design import Violation
from practice.chapter14.dividends import (
    BalanceSheet,
    distributable_amount,
    dividend_violations,
    pay_dividend,
    reserve_to_set_aside,
)
```

<!-- replay: add practice/chapter14/test_dividends.py -->
```python
def test_準備金は配当の10分の1を積み立てる() -> None:
    assert reserve_to_set_aside(FY2025, 100 * M) == 10 * M


def test_準備金は資本金の4分の1に達するまで() -> None:
    assert reserve_to_set_aside(FY2026, 80 * M) == 5 * M


def test_10分の1の円未満は切り上げる() -> None:
    assert reserve_to_set_aside(FY2025, Decimal(12_345_675)) == Decimal(1_234_568)
    assert reserve_to_set_aside(FY2025, Decimal(12_345_670)) == Decimal(1_234_567)


def test_分配可能額までなら配当できる() -> None:
    assert dividend_violations(FY2025, 185 * M) == []
    assert dividend_violations(FY2025, 185 * M + 1) == [
        Violation("第 461 条 第 1 項", "分配可能額を超える")
    ]


def test_配当するとその他利益剰余金が減り利益準備金が増える() -> None:
    after = pay_dividend(FY2025, 100 * M)
    assert after.retained_reserve == 20 * M
    assert after.other_retained_earnings == 70 * M
    assert after.net_assets == FY2025.net_assets - 100 * M
```

<!-- replay: run -->
```text
ImportError: cannot import name 'dividend_violations'
```

### Green: 積立てと配当の制限

`import` の行を書き換え、末尾に足します。

<!-- replay: imports practice/chapter14/dividends.py -->
```python
from dataclasses import dataclass, replace
from decimal import ROUND_UP, Decimal

from lib.chapter10.organ_design import Violation

YEN = Decimal("1")
MIN_NET_ASSETS = Decimal("3000000")
RESERVE_RATE = Decimal("0.1")
RESERVE_CAP_DIVISOR = 4
```

<!-- replay: add practice/chapter14/dividends.py -->
```python
def reserve_to_set_aside(sheet: BalanceSheet, dividend: Decimal) -> Decimal:
    """配当のときに積み立てる準備金の額（円未満は切り上げる）。"""
    tenth = (dividend * RESERVE_RATE).quantize(YEN, rounding=ROUND_UP)
    cap = (sheet.capital / RESERVE_CAP_DIVISOR).quantize(YEN, rounding=ROUND_UP)
    room = cap - sheet.reserves
    return max(Decimal(0), min(tenth, room))


def dividend_violations(sheet: BalanceSheet, dividend: Decimal) -> list[Violation]:
    """剰余金の配当の違反。"""
    if dividend <= 0:
        raise ValueError("配当の額は 0 より大きくなければならない")
    violations = []
    if sheet.net_assets < MIN_NET_ASSETS:
        violations.append(Violation("第 458 条", "純資産額が 300 万円を下回る"))
    if dividend > distributable_amount(sheet):
        violations.append(Violation("第 461 条 第 1 項", "分配可能額を超える"))
    return violations


def pay_dividend(sheet: BalanceSheet, dividend: Decimal) -> BalanceSheet:
    """その他利益剰余金から配当し、準備金を積み立てた後の純資産の部。"""
    violations = dividend_violations(sheet, dividend)
    if violations:
        raise ValueError(violations[0].message)
    reserve = reserve_to_set_aside(sheet, dividend)
    return replace(
        sheet,
        retained_reserve=sheet.retained_reserve + reserve,
        other_retained_earnings=sheet.other_retained_earnings - dividend - reserve,
    )
```

<!-- replay: run -->
```text
7 passed
```

- **10 分の 1 は、丸めてから比べる**: `(dividend * RESERVE_RATE).quantize(YEN, rounding=ROUND_UP)` で、円未満を切り上げます。資本金の 4 分の 1 は、`Decimal` を 4 で割り、円未満を切り上げます（上限に達するには、端数の分も積む必要があるため）。`Decimal("0.25")` を掛けると、`75000000.00` のように小数点以下 2 けたの値になり、比べた結果に `.00` が残ります。資本金が 4 で割り切れないときも、積み立てる額は円単位になります
- **`max(Decimal(0), min(...))`**: 準備金がすでに資本金の 4 分の 1 以上なら、差は 0 か負になります。負の額は積み立てられないので、0 にします
- **違反は、2 つの規則をそれぞれ確かめて並べる**（第 10 章と同じ）: 純資産額の下限と、分配可能額の上限です。配当の額が 0 以下なのは、規則の違反ではなく、判定できない入力なので、例外にします
- **`dataclasses.replace`** は、値オブジェクトの一部の属性だけを変えた、新しい値を作ります。元の純資産の部は変わりません。配当の前と後の 2 つの値を、並べて比べられます

完成形のテストには、ここまでの 7 件に加えて、準備金が資本金の 4 分の 1 に達している場合、4 分の 1 が割り切れない場合、純資産額 300 万円の境界、配当の額が 0 の場合、違反する配当、資本金の額の減少のテストがあります。資本金の額の減少（`capital_reduction_violations`）は、`lib/chapter14/dividends.py` を読んでください。

## 14.5 データモデル

### 正規化の前と後

予想の 5 で、純資産額と分配可能額の列も持たせた表は、次のようになります（正規化の前）。

<!-- diagram: manual -->
```plantuml
@startuml
hide circle
entity "balance_sheet「純資産の部（正規化の前）」" as balance_sheet {
  * company_id : INTEGER <<PK>>
  * closing_date : TEXT <<PK>>
  --
  * capital : INTEGER
  * capital_reserve : INTEGER
  * other_capital_surplus : INTEGER
  * retained_reserve : INTEGER
  * other_retained_earnings : INTEGER
  * treasury_stock : INTEGER
  * reserves : INTEGER
  * net_assets : INTEGER
  * distributable_amount : INTEGER
}
@enduml
```

この表には、次の問題があります。

- **更新の食い違い**: 利益準備金の列を直したのに、準備金・純資産額の列を直し忘れると、1 つの行の中で額が合わなくなります
- **規則が 2 か所にある**: 分配可能額の計算の規則（何を引くか）が変わると、コードと、表に保存した過去の値の両方を直すことになります

主キー（会社と決算日）以外の列が、ほかの主キーでない列から決まる（**推移的な従属**）とき、その列を表から外すのが、第 3 正規形の考え方です。純資産額は、6 つの額から決まるので外します。

```python
BALANCE_SHEET_SCHEMA = """
CREATE TABLE balance_sheet (  -- 純資産の部
    company_id INTEGER NOT NULL REFERENCES company (id),
    closing_date TEXT NOT NULL,
    capital INTEGER NOT NULL CHECK (capital >= 0),
    capital_reserve INTEGER NOT NULL CHECK (capital_reserve >= 0),
    other_capital_surplus INTEGER NOT NULL,
    retained_reserve INTEGER NOT NULL CHECK (retained_reserve >= 0),
    other_retained_earnings INTEGER NOT NULL,
    treasury_stock INTEGER NOT NULL CHECK (treasury_stock >= 0),
    PRIMARY KEY (company_id, closing_date)
);
"""
```

- **額は、円の整数で持つ**: SQLite には `Decimal` の型がありません。円未満の端数が出ない額は、整数（`INTEGER`）で持ち、読み込んだ後に `Decimal` にします
- **残すのは、計算の元になる 6 つの額だけ**: 準備金・剰余金・純資産額・分配可能額は、ドメインモデルの導出属性と関数で求めます
- **符号の制約は、意味で決める**: 資本金・準備金・自己株式は 0 以上です。その他の剰余金は、損失が出ると負になりうるので、`CHECK` を付けません

`data/balance_sheet.csv` は、予想の 2 期分です。

```text
company_id,closing_date,capital,capital_reserve,other_capital_surplus,retained_reserve,other_retained_earnings,treasury_stock
1,2025-03-31,300000000,50000000,20000000,10000000,180000000,15000000
1,2026-03-31,300000000,50000000,20000000,20000000,230000000,15000000
```

### 表から読み込む

```python
def connect_balance_sheets() -> sqlite3.Connection:
    """第 8 章の表に、純資産の部の表を足したデータベースを作る。"""
    connection = sqlite3.connect(":memory:")
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript(SCHEMA + BALANCE_SHEET_SCHEMA)
    return connection


def load_balance_sheet_sample(connection: sqlite3.Connection) -> None:
    """共通データ（第 8 章の表と、純資産の部）を入れる。"""
    load_sample(connection)
    load_csv(connection, "balance_sheet", DATA_DIR / "balance_sheet.csv")


def balance_sheet_on(
    connection: sqlite3.Connection, company_id: int, closing_date: str
) -> BalanceSheet:
    """表から、ある決算日の純資産の部を読み込む。"""
    row = connection.execute(
        "SELECT capital, capital_reserve, other_capital_surplus, retained_reserve,"
        " other_retained_earnings, treasury_stock FROM balance_sheet"
        " WHERE company_id = ? AND closing_date = ?",
        (company_id, closing_date),
    ).fetchone()
    if row is None:
        raise LookupError(f"会社 {company_id} の {closing_date} の決算はない")
    return BalanceSheet(*(Decimal(value) for value in row))
```

- **`BalanceSheet(*(Decimal(value) for value in row))`**: 6 つの列を、`Decimal` に変えて、順に引数として渡します。`SELECT` の列の並びを、クラスの属性の並びにそろえています
- 2026 年 3 月期の資本金が、第 10 章の会社の分類（`company_profile`）の資本金と一致することを、`test/data/` のテストで確かめています。同じ事実を 2 つの表に持つときは、整合テストで食い違いを防ぎます（第 11 章）

章全体のテストは次のとおりです。

```bash
uv run pytest test/chapter14
```

```text
15 passed
```

## 14.6 予想の答え合わせ

次の内容を `practice/chapter14/answer.py` に保存して、`uv run python -m practice.chapter14.answer` で実行します。

```python
from decimal import Decimal

from lib.chapter14.dividends import (
    balance_sheet_on,
    connect_balance_sheets,
    distributable_amount,
    load_balance_sheet_sample,
    pay_dividend,
    reserve_to_set_aside,
)

connection = connect_balance_sheets()
load_balance_sheet_sample(connection)
fy2025 = balance_sheet_on(connection, 1, "2025-03-31")
fy2026 = balance_sheet_on(connection, 1, "2026-03-31")
print(fy2025.net_assets, distributable_amount(fy2025))
print(reserve_to_set_aside(fy2025, Decimal(100_000_000)))
print(reserve_to_set_aside(fy2026, Decimal(80_000_000)))
print(reserve_to_set_aside(fy2025, Decimal(12_345_675)), 12345675 * 0.1)
after = pay_dividend(fy2025, Decimal(100_000_000))
print(after.retained_reserve, after.other_retained_earnings, distributable_amount(after))
```

```text
545000000 185000000
10000000
5000000
1234568 1234567.5
20000000 70000000 75000000
```

- 1 つ目の問い: 純資産額は 5 億 4,500 万円、分配可能額は 1 億 8,500 万円（剰余金 2 億円 − 自己株式 1,500 万円）です
- 2 つ目の問い: 1,000 万円です。10 分の 1（1,000 万円）が、資本金の 4 分の 1（7,500 万円）までの残り（1,500 万円）より小さいからです
- 3 つ目の問い: 500 万円です。10 分の 1（800 万円）より、資本金の 4 分の 1 までの残り（7,500 万円 − 7,000 万円）が小さいからです
- 4 つ目の問い: この記事では 1,234,568 円です（円未満を切り上げる）。`float` の計算でも `1234567.5` と表示されますが、`0.1 * 3` のように、表示と中身が違うことがあります。丸め方は、`Decimal` で明示します
- 配当の後は、利益準備金が 2,000 万円に増え、その他利益剰余金が 7,000 万円（1 億 8,000 万円 − 配当 1 億円 − 積立て 1,000 万円）に減ります。分配可能額は、7,500 万円に減ります

クラス図と ER 図は、完成した実装とスキーマから生成したものです。

<!-- diagram: ch14-balance-sheet -->
```plantuml
@startuml
title 純資産の部（第 14 章）
hide empty members
class "BalanceSheet「純資産の部」" as BalanceSheet {
  + capital: Decimal
  + capital_reserve: Decimal
  + other_capital_surplus: Decimal
  + retained_reserve: Decimal
  + other_retained_earnings: Decimal
  + treasury_stock: Decimal
  + / reserves: Decimal
  + / surplus: Decimal
  + / net_assets: Decimal
}
@enduml
```

<!-- diagram: ch14-balance-sheet-table -->
```plantuml
@startuml
title 純資産の部の表（第 14 章）
hide circle
entity "company「株式会社」" as company {
  * id : INTEGER <<PK>>
  --
  * name : TEXT
  * issued_shares : INTEGER
  * share_unit : INTEGER
}
entity "balance_sheet「純資産の部」" as balance_sheet {
  * company_id : INTEGER <<PK>> <<FK>>
  * closing_date : TEXT <<PK>>
  --
  * capital : INTEGER
  * capital_reserve : INTEGER
  * other_capital_surplus : INTEGER
  * retained_reserve : INTEGER
  * other_retained_earnings : INTEGER
  * treasury_stock : INTEGER
}
company ||--o{ balance_sheet : company_id
@enduml
```

見比べる観点です。

- **クラス図の `/` の 3 つは、ER 図にない**: 導出属性は、クラスには計算として現れ、表には現れません。正規化の前の表と見比べると、外した列がちょうど導出属性です
- **分配可能額は、クラスの属性でもない**: 関数 `distributable_amount` にしました。何を引くかの規則は、会社法と法務省令で決まり、純資産の部そのものの性質ではないからです。規則を変えるときに、値オブジェクトを変えずに済みます
- **主キーは、会社と決算日の組**: 同じ会社の、決算日ごとの行です。第 11 章の就任のような有効期間ではなく、時点（決算日）の行です

## 14.7 規則で言うと

1. **ほかの列から計算できる値は、表に持たない。** 表には元になる値を持ち、計算はドメインモデルの 1 か所で行う
2. **お金は `Decimal` で持ち、丸めは位置と方法を明示する。** 小数は文字列から作る
3. **法令の計算式は、関数にして条文の番号を残す。** 単純化した部分（扱わない調整）を、関数の docstring に書く

| 混同しやすい点 | モデルの違い |
| :--- | :--- |
| 資本金と資本準備金 | どちらも株主が払い込んだ額ですが、資本準備金は払い込んだ額の 2 分の 1 まで、資本金にしないで積める額です。資本金の減少と準備金の減少では、債権者の異議の例外（準備金だけを、欠損の範囲で減らす場合）が違います |
| 準備金と剰余金 | 準備金は配当できない額、剰余金は配当の元になる額です。分配可能額の式に、準備金は出てきません |
| 純資産額と分配可能額 | 純資産額は純資産の部の合計（導出属性）、分配可能額は剰余金から自己株式などを引いた額（規則の関数）です。純資産額が大きくても、ほとんどが資本金と準備金なら、配当できる額はわずかです |
| 配当の 10 分の 1 と資本金の 4 分の 1 | 前者は 1 回の配当ごとに積む額、後者は積み立てをやめる上限です。小さいほうを積みます |

**このモデルが成り立たない場面**: 会社法の剰余金の定義（第 446 条）と、分配可能額の調整（臨時計算書類、自己株式の処分、のれん等調整額など）は扱いません。純資産額が 300 万円以上でも、分配可能額の計算で 300 万円との差額を引く調整（会社計算規則）は扱いません。中間配当、現物配当、配当の決議（第 454 条）、違法配当の責任（第 462 条）、欠損の填補の責任も扱いません。準備金の減少と、資本金の減少の効力が生じる日も扱いません。

## 14.8 練習問題

| 種類 | 問題 |
| :--- | :--- |
| 想起 | 本文を閉じて、`reserve_to_set_aside` を書いてください |
| 生成 | 準備金の積立てを含めて、その他利益剰余金から配当できる最大の額を返す関数 `max_dividend(sheet: BalanceSheet) -> Decimal` を考えます。まず、分配可能額がそのまま答えになるかを、2025 年 3 月期で確かめるテストを書いてください |
| 交互 | 第 8 章では、議決権の数を表の列にせず、持株数と単元株式数から計算しました。この章の純資産額と、同じ理由ですか |
| 図 | 2025 年 3 月期の純資産の部を、オブジェクト図に描いてください。導出属性の値も、`/` を付けて書きます |

??? note "解答（先に自分で取り組んでから、開いてください）"

    **想起**: 14.3 節の式と見比べてください。丸めの位置と、0 を下回らない処理を確かめます。

    **生成**: 分配可能額（1 億 8,500 万円）を配当すると、積立て（1,500 万円）を足して、その他利益剰余金が 2 億円減ります。その他利益剰余金は 1 億 8,000 万円しかないので、そのままでは足りません。

    ```python
    from decimal import Decimal

    from lib.chapter14.dividends import BalanceSheet, distributable_amount, reserve_to_set_aside

    M = Decimal(1_000_000)
    FY2025 = BalanceSheet(300 * M, 50 * M, 20 * M, 10 * M, 180 * M, 15 * M)


    def test_分配可能額をそのまま配当するとその他利益剰余金が足りない() -> None:
        dividend = distributable_amount(FY2025)
        needed = dividend + reserve_to_set_aside(FY2025, dividend)
        assert needed == 200 * M
        assert needed > FY2025.other_retained_earnings
    ```

    答えは、その他資本剰余金からも配当する（資本準備金に積む）かどうかで変わります。どの剰余金から配当するかを引数にして、関数を広げてください。

    **交互**: 同じ理由です。どちらも、ほかの列から計算できる値を列に持つと、元の値を変えたときに食い違うからです。

    **図**:

    <!-- diagram: manual -->
    ```plantuml
    @startuml
    object ":BalanceSheet「純資産の部」" as fy2025 {
      capital = 300000000
      capital_reserve = 50000000
      other_capital_surplus = 20000000
      retained_reserve = 10000000
      other_retained_earnings = 180000000
      treasury_stock = 15000000
      / reserves = 60000000
      / surplus = 200000000
      / net_assets = 545000000
    }
    @enduml
    ```

## 14.9 振り返り・まとめ

- 予想の 3 で、10 分の 1 ではなく、資本金の 4 分の 1 までの残りが答えになることに気づけましたか。「小さいほう」の規則は、`min` の 1 行です
- 予想の 5 で、純資産額の列を持たせたなら、正規化の前の表と同じです。持たない理由を、更新の食い違いで説明できるかを確かめてください

この章では、次のことをしました。

- 純資産の部を、6 つの額と 3 つの導出属性を持つ値オブジェクトにした
- 分配可能額・準備金の積立て・配当の制限を、`Decimal` と明示した丸めで計算した
- 計算できる列を持たない表（正規化の後）にし、正規化の前の表と比べた

次の第 15 章では、会社どうしを組み替える **事業再編** を扱います。合併・会社分割・株式交換・株式移転・事業譲渡は、手続きの多くが共通で、違いは「何を承継するか」「債権者の異議が要るか」などの方針です。方針を関数の値として差し替える、ストラテジーの形にします。
