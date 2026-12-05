---
type: Article
title: "第 10 章: 制約と決定表で機関設計を確かめる"
description: "会社の分類（公開会社か・大会社か）で必要な機関が決まる機関設計を題材に、規則ごとに違反の一覧を返す関数と、SQL の CHECK 制約と、判定の関数から生成する決定表を作る。"
tags: [article,business-law-programming,python]
status: draft
generated: { by: claude-code, at: 2026-12-05T00:00:00Z }
---

# 第 10 章: 制約と決定表で機関設計を確かめる

## 10.1 この章の地図

株式会社には、株主総会と取締役のほかに、取締役会・監査役・会計監査人などの **機関** を置けます。どの機関を置かなければならないか、置いてはならないかは、会社が **公開会社か** と **大会社か** の 2 つの軸と、すでに置いた機関で決まります。この組み合わせを **機関設計** といいます。

この章では、機関設計の規則を、規則ごとに **違反の一覧** を返す関数にします。2 つの軸の組み合わせは **決定表** にし、決定表は判定の関数から生成します。データベースの側では、1 行の中で確かめられる規則を **`CHECK` 制約** にします。

| 項目 | 内容 |
| :--- | :--- |
| 経営法務の題材 | 公開会社と大会社の定義、必ず置く機関（取締役会・監査役・監査役会・会計監査人）、会計参与、委員会型の会社（監査等委員会設置会社・指名委員会等設置会社）と監査役の排他、取締役会と監査役会の人数 |
| 新しく使う Python | SQL の `CHECK`、違反を `list` で返す、関数の並び（タプル）を順に呼ぶ |
| 新しく使うモデリング | 制約（1 行の制約と、行をまたぐ規則）、決定表 |
| 完成形 | 列挙型 `Organ`「機関」、値オブジェクト `CompanyProfile`「機関設計」・`Violation`「違反」、`is_large_company`・`required_organs`・`validate_organ_design` と 4 つの規則、表 `company_profile`・`organ` と `profile_of` |
| ファイル | 実装: `lib/chapter10/organ_design.py`／共通データ: `data/company_profile.csv`・`data/organ.csv`／テスト: `test/chapter10/`（自分で書くときは `practice/chapter10/`） |
| 前提 | 第 4 章（順序のある判定）、第 7 章（規則の組み合わせ）、第 8 章（表と制約） |

### 用語とコードの対応

| 経営法務の言葉 | 意味 | コードの名前 |
| :--- | :--- | :--- |
| 公開会社 | 株式の全部か一部を、譲渡に会社の承認が要らない株式にしている会社。上場とは別のこと | `CompanyProfile.public` |
| 大会社 | 最終事業年度の貸借対照表で、資本金が 5 億円以上か、負債の合計が 200 億円以上の会社 | `is_large_company` |
| 機関 | 会社の意思を決めたり、業務を執行・監査したりする人や会議 | `Organ` |
| 委員会型の会社 | 監査等委員会設置会社と指名委員会等設置会社。取締役会の中の委員会が監査を担う | `COMMITTEES`、`has_committee` |
| 社外監査役 | 会社や子会社の役員・従業員だった期間がないなど、外部の目を持つ監査役 | `outside_auditors` |
| 機関設計 | 会社が置く機関の組み合わせ | `CompanyProfile` |

## 10.2 予想する

1. 次の 3 社のうち、大会社はどれですか。(a) 資本金 5 億円・負債 10 億円、(b) 資本金 4 億 9,999 万 9,999 円・負債 199 億円、(c) 資本金 1 億円・負債 200 億円
2. 架空技研は、公開会社ではなく（全部の株式に譲渡制限がある）、資本金 3 億円・負債 50 億円です。少なくとも置かなければならない機関は何ですか。架空技研は、取締役会と監査役を置き、取締役は 5 人です。規則に反していませんか
3. 取締役会と会計参与を置き、監査役を置かない会社があります（公開会社ではない）。この会社が、株式の譲渡制限をやめて公開会社になると、何が足りなくなりますか
4. 監査等委員会を置く会社が、監査役も置けますか
5. **図を描く**: 公開会社か（はい・いいえ）と、大会社か（はい・いいえ）の 4 つの組み合わせごとに、監査役を置く会社が少なくとも置く機関を書いた表（決定表）を作ってください

決定表の枠の例です。

<!-- diagram: manual -->
```plantuml
@startuml
salt
{#
  公開会社か | 大会社か | 少なくとも置く機関
  はい | はい | ?
  はい | いいえ | ?
  いいえ | はい | ?
  いいえ | いいえ | ?
}
@enduml
```

## 10.3 機関設計の規則

### 2 つの軸

機関設計は、会社の 2 つの性質で、大きく決まります（2026 年 12 月 5 日に、会社法の条文で確かめました）。

- **公開会社**（第 2 条 第 5 号）: 全部の株式に譲渡制限（譲渡に会社の承認が要る）を付けた会社は、公開会社では **ありません**。1 種類でも譲渡制限のない株式があれば、公開会社です。株主が入れ替わりうるので、経営を見張る仕組みを厚くします
- **大会社**（第 2 条 第 6 号）: 資本金 5 億円以上 **か** 負債の合計 200 億円以上。債権者が多く、決算の誤りの影響が大きいので、会計の専門家（会計監査人）の監査を求めます

### 規則の一覧

| 規則 | 条文 |
| :--- | :--- |
| 取締役を 1 人以上置く | 第 326 条 第 1 項 |
| 公開会社、監査役会・監査等委員会・指名委員会等を置く会社は、取締役会を置く | 第 327 条 第 1 項 |
| 取締役会を置く会社（委員会型を除く）は、監査役を置く。ただし、公開会社でない会社は、会計参与で代えられる | 第 327 条 第 2 項 |
| 会計監査人を置く会社（委員会型を除く）は、監査役を置く | 第 327 条 第 3 項 |
| 委員会型の会社は、監査役を置けない。会計監査人を置く | 第 327 条 第 4 項・第 5 項 |
| 指名委員会等設置会社は、監査等委員会を置けない | 第 327 条 第 6 項 |
| 大会社（公開会社でないものと委員会型を除く）は、監査役会と会計監査人を置く | 第 328 条 第 1 項 |
| 公開会社でない大会社は、会計監査人を置く | 第 328 条 第 2 項 |
| 取締役会を置く会社の取締役は 3 人以上 | 第 331 条 第 5 項 |
| 監査役会を置く会社の監査役は 3 人以上で、半数以上は社外監査役 | 第 335 条 第 3 項 |

規則は 10 個ありますが、ばらばらではありません。**何を見張るか** で、4 つにまとまります。取締役と取締役会、監査役と監査役会、大会社の会計、委員会型の会社です。この章のモデルでは、この 4 つを、それぞれ違反の一覧を返す関数にします。

### 違反の一覧を返す

第 4 章の特許の要件は、最初に当たった拒絶の理由を 1 つ返しました。機関設計では、**違反をすべて** 返します。会社が機関設計を見直すときには、直すべき点を一度に知りたいからです。

- 規則ごとの関数は、違反がなければ空の `list`、あれば `Violation` の `list` を返します
- 全体の関数は、規則の関数を順に呼び、結果をつなげます。規則を足すときは、関数を 1 つ書いて、並びに足すだけです
- 例外（`ValueError`）は、人数がマイナスのような、判定できない入力にだけ使います

## 10.4 ドメインモデル

### Red: 大会社と必ず置く機関のテストを書く

`practice/chapter10/test_organ_design.py` に書きます。

<!-- replay: set practice/chapter10/test_organ_design.py -->
```python
from practice.chapter10.organ_design import Organ, is_large_company, required_organs

BASE = {Organ.SHAREHOLDERS_MEETING, Organ.DIRECTOR}


def test_資本金5億円以上か負債200億円以上なら大会社() -> None:
    assert is_large_company(capital=500_000_000, liabilities=0) is True
    assert is_large_company(capital=499_999_999, liabilities=0) is False
    assert is_large_company(capital=0, liabilities=20_000_000_000) is True
    assert is_large_company(capital=0, liabilities=19_999_999_999) is False


def test_公開会社でも大会社でもなければ株主総会と取締役だけでよい() -> None:
    assert required_organs(public=False, large=False) == BASE


def test_公開会社は取締役会と監査役を置く() -> None:
    assert required_organs(public=True, large=False) == BASE | {
        Organ.BOARD,
        Organ.AUDITOR,
    }


def test_公開会社でない大会社は会計監査人と監査役を置く() -> None:
    expected = BASE | {Organ.AUDITOR, Organ.ACCOUNTING_AUDITOR}
    assert required_organs(public=False, large=True) == expected


def test_公開会社である大会社は監査役会と会計監査人を置く() -> None:
    expected = BASE | {
        Organ.BOARD,
        Organ.AUDITOR,
        Organ.AUDIT_BOARD,
        Organ.ACCOUNTING_AUDITOR,
    }
    assert required_organs(public=True, large=True) == expected
```

<!-- replay: run -->
```text
ModuleNotFoundError
```

### Green: 2 つの軸で機関を足す

<!-- replay: set practice/chapter10/organ_design.py -->
```python
from enum import Enum


LARGE_CAPITAL = 500_000_000  # 資本金 5 億円以上
LARGE_LIABILITIES = 20_000_000_000  # 負債の合計 200 億円以上
BOARD_MIN = 3  # 取締役会を置く会社の取締役の数
AUDIT_BOARD_MIN = 3  # 監査役会を置く会社の監査役の数


class Organ(Enum):
    """機関"""

    SHAREHOLDERS_MEETING = "株主総会"
    DIRECTOR = "取締役"
    BOARD = "取締役会"
    AUDITOR = "監査役"
    AUDIT_BOARD = "監査役会"
    ACCOUNTING_AUDITOR = "会計監査人"
    ACCOUNTING_ADVISOR = "会計参与"
    AUDIT_COMMITTEE = "監査等委員会"
    NOMINATING_COMMITTEES = "指名委員会等"


COMMITTEES = frozenset({Organ.AUDIT_COMMITTEE, Organ.NOMINATING_COMMITTEES})


def is_large_company(
    capital: int,
    liabilities: int,
    large_capital: int = LARGE_CAPITAL,
    large_liabilities: int = LARGE_LIABILITIES,
) -> bool:
    """大会社か。最終事業年度の貸借対照表の資本金と負債の合計で決まる。"""
    return capital >= large_capital or liabilities >= large_liabilities


def required_organs(public: bool, large: bool) -> frozenset[Organ]:
    """監査役を置く会社（委員会型でない会社）が、少なくとも置く機関。"""
    organs = {Organ.SHAREHOLDERS_MEETING, Organ.DIRECTOR}
    if public:
        organs |= {Organ.BOARD, Organ.AUDITOR}
    if large:
        organs |= {Organ.AUDITOR, Organ.ACCOUNTING_AUDITOR}
    if public and large:
        organs |= {Organ.AUDIT_BOARD}
    return frozenset(organs)
```

<!-- replay: run -->
```text
5 passed
```

- 大会社の基準の額は、既定値つきの引数にしました。法令の数値が変わっても、定数を直せば済みます
- `required_organs` は、**監査役を置く会社** が少なくとも置く機関です。委員会型の会社は、監査役の代わりに委員会を置くので、この関数の対象ではありません（次の規則で確かめます）
- 公開会社の行と大会社の行は、同じ `AUDITOR` を足すことがあります。集合（`set`）なので、重なっても 1 つです

### Red: 違反の一覧のテストを書く

機関設計を値オブジェクトにし、規則に反する点を返す関数のテストです。`import` の行を書き換えて、テストを足します。

<!-- replay: imports practice/chapter10/test_organ_design.py -->
```python
from dataclasses import replace

from practice.chapter10.organ_design import (
    CompanyProfile,
    Organ,
    Violation,
    is_large_company,
    required_organs,
    validate_organ_design,
)
```

<!-- replay: add practice/chapter10/test_organ_design.py -->
```python
SMALL = CompanyProfile(
    public=False,
    capital=300_000_000,
    liabilities=5_000_000_000,
    organs=frozenset({Organ.BOARD, Organ.AUDITOR}),
    directors=3,
    auditors=1,
)
LARGE = CompanyProfile(
    public=True,
    capital=500_000_000,
    liabilities=0,
    organs=frozenset(
        {Organ.BOARD, Organ.AUDITOR, Organ.AUDIT_BOARD, Organ.ACCOUNTING_AUDITOR}
    ),
    directors=5,
    auditors=3,
    outside_auditors=2,
)


def articles(profile: CompanyProfile) -> list[str]:
    return [v.article for v in validate_organ_design(profile)]


def test_規則を満たす機関設計には違反がない() -> None:
    assert validate_organ_design(SMALL) == []
    assert validate_organ_design(LARGE) == []
    minimal = CompanyProfile(False, 10_000_000, 0, frozenset())
    assert validate_organ_design(minimal) == []


def test_公開会社が取締役会を置かないと違反() -> None:
    profile = replace(SMALL, public=True, organs=frozenset({Organ.AUDITOR}))
    assert validate_organ_design(profile) == [
        Violation("第 327 条 第 1 項", "公開会社は取締役会を置く")
    ]


def test_取締役会を置く会社は監査役を置く() -> None:
    assert articles(replace(SMALL, organs=frozenset({Organ.BOARD}))) == [
        "第 327 条 第 2 項・第 3 項"
    ]


def test_委員会型の会社は監査役を置けず会計監査人を置く() -> None:
    organs = frozenset({Organ.BOARD, Organ.AUDIT_COMMITTEE, Organ.AUDITOR})
    profile = replace(LARGE, organs=organs)
    assert articles(profile) == ["第 327 条 第 4 項", "第 328 条", "第 327 条 第 5 項"]
    organs = frozenset({Organ.BOARD, Organ.AUDIT_COMMITTEE, Organ.ACCOUNTING_AUDITOR})
    assert validate_organ_design(replace(LARGE, organs=organs)) == []
```

<!-- replay: run -->
```text
ImportError: cannot import name 'CompanyProfile'
```

### Green: 規則ごとの関数をつなげる

`import` の行を書き換え、末尾に足します。

<!-- replay: imports practice/chapter10/organ_design.py -->
```python
from dataclasses import dataclass
from enum import Enum
```

<!-- replay: add practice/chapter10/organ_design.py -->
```python
@dataclass(frozen=True)
class Violation:
    """違反"""

    article: str
    message: str


@dataclass(frozen=True)
class CompanyProfile:
    """機関設計"""

    public: bool
    capital: int
    liabilities: int
    organs: frozenset[Organ]  # 株主総会と取締役のほかに置く機関
    directors: int = 1
    auditors: int = 0
    outside_auditors: int = 0

    def __post_init__(self) -> None:
        if min(self.directors, self.auditors, self.outside_auditors) < 0:
            raise ValueError("人数は 0 以上でなければならない")
        if self.outside_auditors > self.auditors:
            raise ValueError("社外監査役の数は監査役の数を超えられない")

    def is_large(self) -> bool:
        return is_large_company(self.capital, self.liabilities)

    def has(self, organ: Organ) -> bool:
        return organ in self.organs

    def has_committee(self) -> bool:
        return bool(self.organs & COMMITTEES)


def board_rules(p: CompanyProfile) -> list[Violation]:
    """取締役と取締役会の規則。"""
    if p.directors < 1:
        return [Violation("第 326 条 第 1 項", "取締役は 1 人以上置く")]
    if p.has(Organ.BOARD):
        if p.directors < BOARD_MIN:
            return [Violation("第 331 条 第 5 項", "取締役会の取締役は 3 人以上")]
        return []
    if p.public:
        return [Violation("第 327 条 第 1 項", "公開会社は取締役会を置く")]
    if p.has(Organ.AUDIT_BOARD) or p.has_committee():
        return [Violation("第 327 条 第 1 項", "監査役会や委員会には取締役会が要る")]
    return []


def auditor_rules(p: CompanyProfile) -> list[Violation]:
    """監査役と監査役会の規則。"""
    if p.has_committee():
        if p.has(Organ.AUDITOR) or p.has(Organ.AUDIT_BOARD):
            return [Violation("第 327 条 第 4 項", "委員会型の会社は監査役を置けない")]
        return []
    violations = []
    advisor_instead = not p.public and p.has(Organ.ACCOUNTING_ADVISOR)
    board_needs = p.has(Organ.BOARD) and not advisor_instead
    if (board_needs or p.has(Organ.ACCOUNTING_AUDITOR)) and not p.has(Organ.AUDITOR):
        violations.append(
            Violation(
                "第 327 条 第 2 項・第 3 項", "取締役会や会計監査人には監査役が要る"
            )
        )
    too_few = p.auditors < AUDIT_BOARD_MIN or p.outside_auditors * 2 < p.auditors
    if p.has(Organ.AUDIT_BOARD) and too_few:
        violations.append(
            Violation("第 335 条 第 3 項", "監査役会は 3 人以上で半数以上が社外")
        )
    return violations


def large_company_rules(p: CompanyProfile) -> list[Violation]:
    """大会社の規則。"""
    if not p.is_large():
        return []
    violations = []
    if not p.has(Organ.ACCOUNTING_AUDITOR):
        violations.append(Violation("第 328 条", "大会社は会計監査人を置く"))
    if p.public and not p.has_committee() and not p.has(Organ.AUDIT_BOARD):
        violations.append(
            Violation("第 328 条 第 1 項", "公開会社である大会社は監査役会を置く")
        )
    return violations


def committee_rules(p: CompanyProfile) -> list[Violation]:
    """委員会型の会社の規則。"""
    if p.organs >= COMMITTEES:
        return [Violation("第 327 条 第 6 項", "2 つの委員会型は両方を置けない")]
    if p.has_committee() and not p.has(Organ.ACCOUNTING_AUDITOR):
        return [Violation("第 327 条 第 5 項", "委員会型の会社は会計監査人を置く")]
    return []


RULES = (board_rules, auditor_rules, large_company_rules, committee_rules)


def validate_organ_design(profile: CompanyProfile) -> list[Violation]:
    """機関設計の違反を、規則の順にすべて返す。違反がなければ空。"""
    return [violation for rule in RULES for violation in rule(profile)]
```

<!-- replay: run -->
```text
9 passed
```

読みどころは、次の 4 つです。

- **規則の関数は、見張る対象ごと**: 1 つの関数の中は、第 4 章と同じガード（早期リターン）です。例えば `board_rules` は、取締役がいなければ、取締役会の人数を調べずに返します。取締役会の有無で、人数の規則と設置の規則を分けています
- **委員会型の会社は、監査役の規則を入れ替える**: `auditor_rules` は、委員会があれば「監査役を置けない」だけを調べ、なければ「監査役が要る」と監査役会の人数を調べます
- **「半数以上」を整数で比べる**: `outside_auditors * 2 < auditors` は、「社外監査役の数が、監査役の数の半分に満たない」です。割り算をせずに、両辺に 2 を掛けて比べています（3 人中 1 人は足りず、4 人中 2 人は足ります）
- **全体の関数は、並びを順に呼ぶだけ**: `RULES` は関数のタプルです。関数も値なので、並びに入れて、順に呼べます

完成形のテストには、ここまでの 9 件に加えて、取締役の人数、会計参与で監査役に代える場面、会計監査人と監査役、監査役会の人数と社外の割合、大会社の規則、委員会と取締役会、2 つの委員会の排他、人数の範囲のテストがあります。

## 10.5 データモデル

### CHECK 制約

第 8 章の `NOT NULL` と `UNIQUE` は、値が「ない」ことと「重なる」ことを禁じました。**`CHECK (条件)`** は、行に入れる値が条件を満たすことを求めます。条件に反する行は、データベースが `IntegrityError` で止めます。

会社の分類の表と、機関の設置の表を足します。

```python
ORGAN_SCHEMA = """
CREATE TABLE company_profile (  -- 会社の分類
    company_id INTEGER PRIMARY KEY REFERENCES company (id),
    public INTEGER NOT NULL CHECK (public IN (0, 1)),
    capital INTEGER NOT NULL CHECK (capital >= 0),
    liabilities INTEGER NOT NULL CHECK (liabilities >= 0),
    directors INTEGER NOT NULL CHECK (directors >= 1),
    auditors INTEGER NOT NULL CHECK (auditors >= 0),
    outside_auditors INTEGER NOT NULL
        CHECK (outside_auditors BETWEEN 0 AND auditors)
);
CREATE TABLE organ (  -- 機関の設置
    company_id INTEGER NOT NULL REFERENCES company (id),
    name TEXT NOT NULL CHECK (name IN ('取締役会', '監査役', '監査役会',
        '会計監査人', '会計参与', '監査等委員会', '指名委員会等')),
    PRIMARY KEY (company_id, name)
);
"""
```

- `CHECK (public IN (0, 1))`: SQLite には真偽の型がないので、0 と 1 の整数で持ち、ほかの値を禁じます
- `CHECK (directors >= 1)`: 取締役は 1 人以上（第 326 条 第 1 項）を、データベースでも守ります
- `CHECK (outside_auditors BETWEEN 0 AND auditors)`: 社外監査役の数は、同じ行の監査役の数を超えられません。**同じ行の 2 つの列** を比べる制約です
- `CHECK (name IN (...))`: 機関の名前を、決まった 7 つに限ります。株主総会と取締役は、どの会社にもあるので、表に入れません。この並びは、列挙型 `Organ` の値と同じでなければならないので、テストで確かめます
- `company_profile` の主キーは、外部キーの `company_id` だけです。会社 1 つに、分類の行は 0 か 1 つ（1 対 1）です

`CHECK` が確かめられるのは、**1 行の中** の条件だけです。「委員会を置く会社は監査役を置けない」は、`organ` の表の **2 つの行** の組み合わせの規則なので、`CHECK` では書けません。行をまたぐ規則は、ドメインモデルの `validate_organ_design` で確かめます。

表から機関設計を読み込む関数です（第 8 章の表のスキーマ `SCHEMA` と読み込みの関数を使います）。

```python
def connect_organs() -> sqlite3.Connection:
    """第 8 章の表に、会社の分類と機関の設置の表を足したデータベースを作る。"""
    connection = sqlite3.connect(":memory:")
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript(SCHEMA + ORGAN_SCHEMA)
    return connection


def load_organ_sample(connection: sqlite3.Connection) -> None:
    """共通データ（第 8 章の表と、会社の分類・機関の設置）を入れる。"""
    load_sample(connection)
    for table in ["company_profile", "organ"]:
        load_csv(connection, table, DATA_DIR / f"{table}.csv")


def profile_of(connection: sqlite3.Connection, company_id: int) -> CompanyProfile:
    """表から、会社の機関設計を読み込む。"""
    row = connection.execute(
        "SELECT public, capital, liabilities, directors, auditors, outside_auditors"
        " FROM company_profile WHERE company_id = ?",
        (company_id,),
    ).fetchone()
    if row is None:
        raise LookupError(f"会社 {company_id} はない")
    public, capital, liabilities, directors, auditors, outside = row
    names = connection.execute(
        "SELECT name FROM organ WHERE company_id = ?", (company_id,)
    ).fetchall()
    organs = frozenset(Organ(name) for (name,) in names)
    return CompanyProfile(
        bool(public), capital, liabilities, organs, directors, auditors, outside
    )
```

`profile_of` は、表の行から値オブジェクト `CompanyProfile` を組み立てます。第 9 章のリポジトリと同じ役目を、関数 1 つで果たしています。

完成形のテストには、機関の表の名前と列挙型が同じこと、社外監査役の数と取締役の人数の `CHECK`、表から読み込んだ機関設計の検査のテストもあります。章全体のテストは次のとおりです。

```bash
uv run pytest test/chapter10
```

```text
22 passed
```

### 予想の答え合わせ

次の内容を `practice/chapter10/answer.py` に保存して、`uv run python -m practice.chapter10.answer` で実行します。

```python
from dataclasses import replace

from lib.chapter10.organ_design import (
    CompanyProfile,
    Organ,
    connect_organs,
    is_large_company,
    load_organ_sample,
    profile_of,
    required_organs,
    validate_organ_design,
)

print(
    is_large_company(500_000_000, 1_000_000_000),
    is_large_company(499_999_999, 19_900_000_000),
    is_large_company(100_000_000, 20_000_000_000),
)
print([o.value for o in Organ if o in required_organs(public=False, large=False)])
connection = connect_organs()
load_organ_sample(connection)
print(validate_organ_design(profile_of(connection, company_id=1)))
organs = frozenset({Organ.BOARD, Organ.ACCOUNTING_ADVISOR})
advisor = CompanyProfile(False, 300_000_000, 5_000_000_000, organs, directors=5)
print(validate_organ_design(advisor))
print(validate_organ_design(replace(advisor, public=True)))
organs = frozenset(
    {Organ.BOARD, Organ.AUDIT_COMMITTEE, Organ.AUDITOR, Organ.ACCOUNTING_AUDITOR}
)
print([v.article for v in validate_organ_design(replace(advisor, organs=organs))])
```

```text
True False True
['株主総会', '取締役']
[]
[]
[Violation(article='第 327 条 第 2 項・第 3 項', message='取締役会や会計監査人には監査役が要る')]
['第 327 条 第 4 項']
```

- 1 つ目の問い: (a) は資本金がちょうど 5 億円で、「以上」なので大会社です。(b) はどちらも基準に届きません。(c) は負債がちょうど 200 億円で、大会社です。2 つの基準は「か」でつながるので、片方で足ります
- 2 つ目の問い: 公開会社でも大会社でもないので、少なくとも置く機関は、株主総会と取締役だけです。架空技研は、自分で選んで取締役会を置いたので、取締役会の規則（3 人以上）と、監査役の規則が当てはまります。5 人と監査役 1 人で、違反はありません
- 3 つ目の問い: 公開会社でなければ、会計参与で監査役に代えられます。公開会社になると、この例外が使えず、監査役が足りなくなります
- 4 つ目の問い: 置けません（第 327 条 第 4 項）。委員会型の会社では、監査を委員会が担います

決定表は、`required_organs` を 4 つの組み合わせで呼んだ結果から **生成した** ものです。手で書いた表と見比べてください。

<!-- diagram: ch10-required-organs -->
```plantuml
@startuml
title 機関設計の決定表（第 10 章）
salt
{#
  公開会社か | 大会社か | 少なくとも置く機関
  はい | はい | 株主総会、取締役、取締役会、監査役、監査役会、会計監査人
  はい | いいえ | 株主総会、取締役、取締役会、監査役
  いいえ | はい | 株主総会、取締役、監査役、会計監査人
  いいえ | いいえ | 株主総会、取締役
}
@enduml
```

- **行の並び**: 前の条件（公開会社か）ほどゆっくり変わる順に、すべての組み合わせを並べます。組み合わせを書き漏らすことがありません
- **はい・はいの行が一番多い**: 公開会社で大会社なら、取締役会・監査役会・会計監査人のすべてが要ります
- **いいえ・はいの行に、取締役会がない**: 公開会社でない大会社は、会計監査人が要り、そのために監査役が要ります（第 327 条 第 3 項）。取締役会は要りません

ER 図です。会社の分類の表は、会社の表と 1 対 1（`o|`）です。

<!-- diagram: ch10-organ-tables -->
```plantuml
@startuml
title 会社の分類と機関の設置（第 10 章）
hide circle
entity "company「株式会社」" as company {
  * id : INTEGER <<PK>>
  --
  * name : TEXT
  * issued_shares : INTEGER
  * share_unit : INTEGER
}
entity "company_profile「会社の分類」" as company_profile {
  * company_id : INTEGER <<PK>> <<FK>>
  --
  * public : INTEGER
  * capital : INTEGER
  * liabilities : INTEGER
  * directors : INTEGER
  * auditors : INTEGER
  * outside_auditors : INTEGER
}
entity "organ「機関の設置」" as organ {
  * company_id : INTEGER <<PK>> <<FK>>
  * name : TEXT <<PK>>
  --
}
company ||--o| company_profile : company_id
company ||--o{ organ : company_id
@enduml
```

## 10.6 規則で言うと

1. **規則は、見張る対象ごとの関数にし、違反の一覧を返す。** 全体の関数は、並びを順に呼ぶ
2. **1 行で確かめられる規則は、`CHECK` にも書く。** 行をまたぐ規則は、ドメインモデルで確かめる
3. **2 つの軸の組み合わせは、決定表にする。** 決定表は、判定の関数から生成する

| 混同しやすい点 | モデルの違い |
| :--- | :--- |
| 公開会社と上場会社 | 公開会社は、定款の譲渡制限の有無で決まる **会社の属性**（`public`）です。上場は、証券取引所との関係で、別の関連になります。上場していない公開会社もあります |
| 大会社の 2 つの基準 | 資本金と負債は「か」でつながります。どちらも「以上」で、ちょうどの額は大会社です |
| 監査役会設置型と委員会型 | 監査役を置くか、委員会を置くかは排他です（`auditor_rules` の最初の分かれ道） |
| `CHECK` とドメインモデルの規則 | `CHECK` は 1 行の中の条件、ドメインモデルの規則は行をまたぐ組み合わせを確かめます |
| 第 4 章の判定と、この章の判定 | 第 4 章は最初の 1 つの理由を返し、この章は違反をすべて返します |

**このモデルが成り立たない場面**: 委員会の構成（各委員会は 3 人以上で、過半数は社外取締役。第 400 条）、監査等委員の人数（3 人以上で過半数は社外。第 331 条 第 6 項）、社外取締役を置く義務（第 327 条の 2）、監査役の監査の範囲を会計に限る定款の定め、特別取締役は扱いません。大会社かどうかは、最終事業年度の貸借対照表で決まるので、事業年度の途中で資本金が増えても、すぐには変わりません。

## 10.7 練習問題

| 種類 | 問題 |
| :--- | :--- |
| 想起 | 本文を閉じて、決定表の 4 つの行を書いてください |
| 生成 | 指名委員会等設置会社の 3 つの委員会は、それぞれ 3 人以上で、過半数が社外取締役です（第 400 条）。委員の数と社外取締役の数から、違反を返す関数 `committee_member_rules(members: int, outside: int) -> list[Violation]` を、テストから書いてください |
| 交互 | 「取締役会を置く会社の取締役は 3 人以上」を、`company_profile` の表の `CHECK` に書けますか。書けるなら、どう書きますか。書けないなら、なぜですか |
| 図 | 予想の問い 3 の会社（取締役会と会計参与を置く、公開会社でない会社）の機関設計を、オブジェクト図に描いてください |

??? note "解答（先に自分で取り組んでから、開いてください）"

    **想起**: はい・はいは 6 つ（株主総会・取締役・取締役会・監査役・監査役会・会計監査人）、はい・いいえは 4 つ、いいえ・はいは 4 つ（取締役会の代わりに会計監査人）、いいえ・いいえは 2 つです。

    **生成**: 「過半数」は、第 9 章の `MAJORITY` を使えます。

    ```python
    def committee_member_rules(members: int, outside: int) -> list[Violation]:
        if members < 3 or not MAJORITY.is_met(outside, members):
            return [Violation("第 400 条", "委員会は 3 人以上で過半数が社外")]
        return []


    def test_委員会の構成() -> None:
        assert committee_member_rules(3, 2) == []
        assert committee_member_rules(4, 2)[0].article == "第 400 条"
        assert committee_member_rules(2, 2)[0].article == "第 400 条"
    ```

    **交互**: 書けません。取締役会を置くかどうかは `organ` の表の行にあり、`company_profile` の行の中にないからです。取締役会の有無を `company_profile` の列（`has_board`）にすれば、`CHECK (has_board = 0 OR directors >= 3)` と書けますが、同じ事実を 2 つの表に持つことになり、食い違うおそれがあります。

    **図**: 機関の集合は値として書きます。

    <!-- diagram: manual -->
    ```plantuml
    @startuml
    object ":CompanyProfile「機関設計」" as o1 {
      public = False
      capital = 300000000
      liabilities = 5000000000
      organs = {BOARD「取締役会」, ACCOUNTING_ADVISOR「会計参与」}
      directors = 5
      auditors = 0
      outside_auditors = 0
    }
    @enduml
    ```

## 10.8 振り返り

- 予想の 1 で、ちょうど 5 億円と、ちょうど 200 億円を、どう答えましたか
- 予想の 2 で、「少なくとも置く機関」と「置いたときに守る規則」を分けて考えられましたか。架空技研は、置かなくてよい取締役会を置いたので、その規則を守ります

## 10.9 まとめ

- 機関設計の規則を、見張る対象ごとの 4 つの関数にし、違反の一覧を返す `validate_organ_design` でつなげた
- 公開会社か × 大会社か の 2 つの軸を、判定の関数 `required_organs` にし、決定表を生成した
- 1 行で確かめられる規則を `CHECK` 制約にし、行をまたぐ規則はドメインモデルに置いた

第 11 章では、取締役・監査役の **任期** と、就任と退任の **履歴** を扱います。有効期間（始まりと終わり）を持つ表と、ある日の役員を問い合わせるクエリを作ります。第 2 部の到達チェックもあります。
