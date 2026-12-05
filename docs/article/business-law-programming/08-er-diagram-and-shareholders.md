---
type: Article
title: "第 8 章: ER 図とテーブルで株主名簿を作る"
description: "株式会社の基本（法人・株主・有限責任・所有と経営の分離）と議決権の数を題材に、データモデルの基本（テーブル・主キー・外部キー・制約）を SQLite で作る。"
tags: [article,business-law-programming,python]
status: draft
generated: { by: claude-code, at: 2026-12-05T00:00:00Z }
---

# 第 8 章: ER 図とテーブルで株主名簿を作る

## 8.1 この章の地図

第 2 部では、**データモデル** に進みます。第 1 部では、知的財産権を Python のクラス（ドメインモデル）で表しました。クラスのオブジェクトは、プログラムが終わると消えます。会社の仕事では、株主・役員・契約のようなデータを **データベース** に保存し、何年も使い続けます。

データベースでは、データを **テーブル**（表）に入れます。テーブルの形と、テーブルどうしのつながりを描いた図が **ER 図** です。この章では、株式会社と株主を 3 つのテーブルで表し、株主ごとの **議決権の数** を求めます。

| 項目 | 内容 |
| :--- | :--- |
| 経営法務の題材 | 株式会社の基本（法人、株主、有限責任、所有と経営の分離）、株主名簿、議決権の数（1 株 1 議決権、単元株） |
| 新しく使う Python | `sqlite3`（標準ライブラリ）、`csv`（標準ライブラリ） |
| 新しく使うモデリング | テーブル・列・行、主キーと外部キー、制約、ER 図 |
| 完成形 | 関数 `voting_rights`・`connect`・`load_csv`・`load_sample`・`votes_by_shareholder`、定数 `SCHEMA`。そのテスト |
| ファイル | 実装: `lib/chapter08/shareholders.py`／共通データ: `data/company.csv`・`data/shareholder.csv`・`data/shareholding.csv`／テスト: `test/chapter08/`（自分で書くときは `practice/chapter08/`） |
| 前提 | 第 2 章（値オブジェクト）、第 6 章（エンティティ） |

### 用語とコードの対応

| 経営法務の言葉 | 意味 | コードの名前 |
| :--- | :--- | :--- |
| 株式会社 | 株式を発行して出資を集め、事業をする法人 | `company` テーブル |
| 株主 | 株式を持つ人。株式会社の **社員**（構成員）にあたる | `shareholder` テーブル |
| 株主名簿 | 株主と、その持つ株式の数を記録した帳簿 | `shareholding` テーブル |
| 発行済株式 | 会社が発行している株式 | `company.issued_shares` |
| 単元株式数 | 定款で定める、議決権 1 個にあたる株式の数 | `company.share_unit` |
| 議決権 | 株主総会の決議に加わる権利。数で表す | `voting_rights`、`votes_by_shareholder` |

## 8.2 予想する

架空技研株式会社（この連載の架空の会社）は、株式を 100,000 株発行しています。定款で、単元株式数を 100 株と定めています。株主は 8 人（個人 5 人・法人 3 社）で、記号 S1〜S8 で呼びます。S1 は 30,000 株、S8 は 3,000 株を持っています（数値は例のために作ったものです）。

1. S1 の議決権は何個ですか。150 株だけを持つ株主なら、何個ですか。99 株なら、何個ですか
2. 8 人が持つ株式の合計は 100,000 株です。議決権は、全部で何個ですか
3. 架空技研が借金を返せなくなりました。お金を貸した人は、S1 に「代わりに返せ」と言えますか
4. S1 が、別の会社（架空商事）の株式も持っているとします。「どの株主が、どの会社の株式を、何株持つか」を表にするとき、表をいくつに分けますか。表 1 つに全部を書くと、何が困りますか
5. **図を描く**: 会社・株主・株式の保有の 3 つの表を、ER 図に描いてください。表ごとに列を書き、行を 1 つに決める列（主キー）と、ほかの表の行を指す列（外部キー）に印を付けます。表と表の間の線には、「1 つ」と「0 個以上」の多重度を付けます

ER 図の枠の例です。四角が表、四角の中の線より上が主キー、線より下がほかの列です。`||` は「ちょうど 1 つ」、`o{` は「0 個以上」です。

<!-- diagram: manual -->
```plantuml
@startuml
hide circle
entity "?「株式会社」" as A {
  * ? : INTEGER <<PK>>
  --
  * ? : TEXT
}
entity "?「?」" as B {
  * ? <<PK>> <<FK>>
  --
  ?
}
A ||--o{ B : ?
@enduml
```

## 8.3 株式会社の基本とデータモデルの考え方

### 株式会社の 4 つの特徴

株式会社の仕組みは、次の 4 つで説明できます（2026 年 12 月 5 日に、会社法の条文で確かめました）。

| 特徴 | 内容 | 条文 |
| :--- | :--- | :--- |
| 法人 | 会社そのものが、権利と義務の主体になる。契約を結び、財産を持つのは、株主ではなく会社 | 第 3 条 |
| 株主は社員 | 株式を持つ人が、会社の構成員（社員）になる。会社の従業員のことではない | — |
| 有限責任 | 株主の責任は、引き受けた株式の **引受価額** を限度とする。払い込んだ出資を失うことはあっても、会社の借金を代わりに払う義務はない | 第 104 条 |
| 所有と経営の分離 | 会社を持つのは株主、経営するのは株主総会で選ばれた取締役。株主でない人も取締役になれる | 第 331 条 第 2 項（公開会社は、定款で取締役を株主に限れない） |

有限責任があるので、株主は「出した額より多くは失わない」と分かったうえで出資できます。その代わり、会社にお金を貸す人（債権者）は、会社の財産しか当てにできません。第 14 章で扱う、配当の制限や資本金の規則は、債権者を守るための仕組みです。

### 議決権の数

株主は、株主総会で、持つ株式の数に応じた **議決権** を使います（第 308 条 第 1 項）。

- 原則は **1 株に 1 個** です
- 定款で **単元株式数** を定めた会社では、**1 単元に 1 個** です。単元に満たない株式（単元未満株式）には、議決権がありません
- 会社がほかの会社の議決権の 4 分の 1 以上を持つなど、会社が経営を実質的に支配できる株主は、例外として議決権を持ちません（同項の括弧書き）。この連載のモデルでは扱いません

### 表に分ける

予想の問い 4 で考えた表です。会社と株主と株式の数を、表 1 つに書くと、次のようになります。

| 会社の名前 | 株主 | 株主の種類 | 株式の数 |
| :--- | :--- | :--- | ---: |
| 架空技研 | S1 | 個人 | 30,000 |
| 架空技研 | S2 | 法人 | 20,000 |
| 架空商事 | S1 | 個人 | 5,000 |

会社の名前と株主の記号が、何度も出てきます。S1 の種類を書き間違えると、同じ株主が個人と法人の 2 人に見えます。会社の単元株式数をこの表に書くと、同じ会社の行の全部に同じ値を書くことになります。

そこで、データベースでは、表を **ものごとごと** に分けます。会社の表、株主の表、そして「どの株主が、どの会社の株式を、何株持つか」の表です。3 つ目の表は、名前を書かずに、会社と株主の **番号** を書きます。

| 言葉 | 意味 | この章の例 |
| :--- | :--- | :--- |
| テーブル（表） | 同じ種類のものを、行で並べたもの | `company`・`shareholder`・`shareholding` |
| 列 | 表の項目。列ごとに型（`INTEGER`・`TEXT`）を決める | `id`・`code`・`shares` |
| 行 | 表に入れた 1 件のデータ | 「S1 は架空技研の株式を 30,000 株持つ」 |
| 主キー | 行を 1 つに決める列（の組） | `company.id`、`shareholding` は（会社の番号, 株主の番号）の組 |
| 外部キー | ほかの表の主キーを指す列 | `shareholding.shareholder_id` は `shareholder.id` を指す |
| 制約 | 表に入れてよい値の規則。データベースが守る | 記号は空にできない（`NOT NULL`）、重ならない（`UNIQUE`） |

第 6 章のエンティティ（特許権）は、番号で区別しました。表の主キーも、同じ考え方です。株式の保有の表は、会社と株主の組で 1 行が決まるので、2 つの列の組を主キーにします。

## 8.4 ドメインモデル

まず、議決権の数を、Python の関数にします。

### Red: 議決権の数のテストを書く

`practice/chapter08/` を作り、`practice/chapter08/test_shareholders.py` に次の内容を書きます。

<!-- replay: set practice/chapter08/test_shareholders.py -->
```python
import pytest

from practice.chapter08.shareholders import voting_rights


def test_単元株式数を定めなければ1株に1個の議決権がある() -> None:
    assert voting_rights(150) == 150


def test_単元株式数を定めると1単元に1個の議決権がある() -> None:
    assert voting_rights(150, unit=100) == 1
    assert voting_rights(200, unit=100) == 2


def test_1単元に満たない株式には議決権がない() -> None:
    assert voting_rights(99, unit=100) == 0
    assert voting_rights(0, unit=100) == 0


def test_株式の数と単元株式数の範囲を検査する() -> None:
    with pytest.raises(ValueError, match="株式の数"):
        voting_rights(-1)
    with pytest.raises(ValueError, match="単元株式数"):
        voting_rights(100, unit=0)
    assert voting_rights(100, unit=1) == 100
```

実行します。`practice/chapter08/shareholders.py` がまだないので、失敗します。

```bash
uv run pytest practice/chapter08
```

<!-- replay: run -->
```text
ModuleNotFoundError
```

### Green: 商で数える

`practice/chapter08/shareholders.py` を作ります。

<!-- replay: set practice/chapter08/shareholders.py -->
```python
def voting_rights(shares: int, unit: int = 1) -> int:
    """議決権の数。1 単元に 1 個で、1 単元に満たない株式には議決権がない。"""
    if shares < 0:
        raise ValueError("株式の数は 0 以上でなければならない")
    if unit < 1:
        raise ValueError("単元株式数は 1 以上でなければならない")
    return shares // unit
```

<!-- replay: run -->
```text
4 passed
```

`//` は、割り算の **商**（小数を切り捨てた整数）です。150 // 100 は 1、99 // 100 は 0 です。「1 単元に満たない株式には議決権がない」を、切り捨てで表しています。`unit` の既定値 1 は、単元株式数を定めない会社（1 株に 1 個）です。

## 8.5 データモデル

### sqlite3 を動かす

Python の標準ライブラリ **`sqlite3`** で、データベースを使えます。インストールは要りません。動かしてみます。

```python
import sqlite3

connection = sqlite3.connect(":memory:")
connection.execute("CREATE TABLE fruit (id INTEGER PRIMARY KEY, name TEXT)")
connection.execute("INSERT INTO fruit (name) VALUES ('りんご')")
connection.execute("INSERT INTO fruit (name) VALUES ('みかん')")
print(connection.execute("SELECT id, name FROM fruit").fetchall())
```

```text
[(1, 'りんご'), (2, 'みかん')]
```

- `sqlite3.connect(":memory:")` は、メモリの上にデータベースを作ります。ファイルを作らないので、プログラムが終わると消えます。テストのたびに、まっさらなデータベースを作れます
- `connection.execute(...)` に、**SQL**（データベースへの命令の言葉）を文字列で渡します
- `CREATE TABLE` は表を作り、`INSERT INTO` は行を入れ、`SELECT` は行を取り出します
- `INTEGER PRIMARY KEY` の列は、値を入れなければ、SQLite が 1, 2, … の番号を付けます
- `fetchall()` は、取り出した行を、タプルのリストで返します

### Red: 表と制約のテストを書く

3 つの表を作る関数 `connect` のテストです。表があることと、3 つの制約（主キーの重なり、いない株主を指す外部キー、空の記号）を、データベースが止めることを確かめます。`import` の行を書き換えて、テストを足します。

<!-- replay: imports practice/chapter08/test_shareholders.py -->
```python
import sqlite3

import pytest

from practice.chapter08.shareholders import connect, voting_rights
```

<!-- replay: add practice/chapter08/test_shareholders.py -->
```python
def test_データベースには3つのテーブルがある() -> None:
    connection = connect()
    rows = connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name"
    ).fetchall()
    assert rows == [("company",), ("shareholder",), ("shareholding",)]


def test_同じ会社の同じ株主の保有は2行にできない() -> None:
    connection = connect()
    connection.execute("INSERT INTO company VALUES (1, '架空技研', 100000, 100)")
    connection.execute("INSERT INTO shareholder VALUES (1, 'S1', '個人')")
    connection.execute("INSERT INTO shareholding VALUES (1, 1, 30000)")
    with pytest.raises(sqlite3.IntegrityError, match="UNIQUE"):
        connection.execute("INSERT INTO shareholding VALUES (1, 1, 100)")


def test_いない株主の保有は登録できない() -> None:
    connection = connect()
    connection.execute("INSERT INTO company VALUES (1, '架空技研', 100000, 100)")
    with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
        connection.execute("INSERT INTO shareholding VALUES (1, 99, 30000)")


def test_株主の記号は空にできない() -> None:
    connection = connect()
    with pytest.raises(sqlite3.IntegrityError, match="NOT NULL"):
        connection.execute("INSERT INTO shareholder VALUES (1, NULL, '個人')")
```

<!-- replay: run -->
```text
ImportError: cannot import name 'connect'
```

`sqlite3.IntegrityError` は、制約に反した行を入れようとしたときに、データベースが出すエラーです。`match` に、どの制約か（`UNIQUE`・`FOREIGN KEY`・`NOT NULL`）を書きます。

### Green: スキーマを書く

表の定義をまとめたものを **スキーマ** といいます。`import` の行を足して、スキーマと関数を末尾に足します。

<!-- replay: imports practice/chapter08/shareholders.py -->
```python
import sqlite3
```

<!-- replay: add practice/chapter08/shareholders.py -->
```python
SCHEMA = """
CREATE TABLE company (  -- 株式会社
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    issued_shares INTEGER NOT NULL,
    share_unit INTEGER NOT NULL
);
CREATE TABLE shareholder (  -- 株主
    id INTEGER PRIMARY KEY,
    code TEXT NOT NULL UNIQUE,
    kind TEXT NOT NULL
);
CREATE TABLE shareholding (  -- 株式の保有
    company_id INTEGER NOT NULL REFERENCES company (id),
    shareholder_id INTEGER NOT NULL REFERENCES shareholder (id),
    shares INTEGER NOT NULL,
    PRIMARY KEY (company_id, shareholder_id)
);
"""


def connect() -> sqlite3.Connection:
    """メモリ上のデータベースを作り、外部キーの検査を有効にして、表を作る。"""
    connection = sqlite3.connect(":memory:")
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript(SCHEMA)
    return connection
```

<!-- replay: run -->
```text
8 passed
```

スキーマを 1 行ずつ読みます。

- `CREATE TABLE company (  -- 株式会社` の `--` から行の終わりまでは、SQL のコメントです。この連載では、ここに法律の用語を書きます。ER 図の生成で、表の名前の横に出ます
- `id INTEGER PRIMARY KEY` は、主キーの列です
- `name TEXT NOT NULL UNIQUE` は、空にできず（`NOT NULL`）、ほかの行と重ならない（`UNIQUE`）名前です
- `shareholder_id INTEGER NOT NULL REFERENCES shareholder (id)` は、外部キーです。`shareholder` の表の `id` にある値しか入れられません
- `PRIMARY KEY (company_id, shareholder_id)` は、2 つの列の組の主キーです。同じ会社の同じ株主の行は、1 つしか入れられません
- 株主の記号（`code`）は、氏名の代わりに使う架空の記号です。この連載のデータは、個人を思わせる項目（氏名・住所）を持たせません

`PRAGMA foreign_keys = ON` は、外部キーの検査を有効にする、SQLite の設定です。SQLite は、この設定をしないと、外部キーを検査しません。`executescript` は、複数の SQL の文をまとめて実行します。

### 共通データを読み込む

この連載では、架空技研のデータを、`data/` の CSV ファイルに置き、章をまたいで使います。CSV は、値をコンマで区切ったテキストのファイルです。`data/shareholding.csv` の先頭は、次のとおりです。

```text
company_id,shareholder_id,shares
1,1,30000
1,2,20000
```

1 行目が列の名前、2 行目からがデータです。会社 1（架空技研）の株式を、株主 1（S1）が 30,000 株持っています。共通データを読み込むテストと、株主ごとの議決権の数を求めるテストを足します。

<!-- replay: imports practice/chapter08/test_shareholders.py -->
```python
import sqlite3

import pytest

from practice.chapter08.shareholders import (
    connect,
    load_sample,
    voting_rights,
    votes_by_shareholder,
)
```

<!-- replay: add practice/chapter08/test_shareholders.py -->
```python
def test_共通データを読み込む() -> None:
    connection = connect()
    load_sample(connection)
    count = "SELECT COUNT(*) FROM {}"
    assert connection.execute(count.format("company")).fetchone() == (1,)
    assert connection.execute(count.format("shareholder")).fetchone() == (8,)
    assert connection.execute(count.format("shareholding")).fetchone() == (8,)


def test_株主ごとの議決権の数を求める() -> None:
    connection = connect()
    load_sample(connection)
    votes = votes_by_shareholder(connection, company_id=1)
    assert votes[1] == 300
    assert votes[8] == 30
    assert sum(votes.values()) == 1000


def test_株主のいない会社の議決権は空() -> None:
    connection = connect()
    connection.execute("INSERT INTO company VALUES (1, '架空技研', 100000, 100)")
    assert votes_by_shareholder(connection, company_id=1) == {}


def test_ない会社の議決権は求められない() -> None:
    connection = connect()
    with pytest.raises(LookupError, match="会社 9 はない"):
        votes_by_shareholder(connection, company_id=9)
```

<!-- replay: run -->
```text
ImportError: cannot import name 'load_sample'
```

`import` の行を書き換え、末尾に足します。

<!-- replay: imports practice/chapter08/shareholders.py -->
```python
import csv
import sqlite3
from pathlib import Path
```

<!-- replay: add practice/chapter08/shareholders.py -->
```python
DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def load_csv(connection: sqlite3.Connection, table: str, path: Path) -> None:
    """CSV の 1 行目を列の名前とし、2 行目からを表に入れる。空の値は NULL にする。"""
    with path.open(encoding="utf-8", newline="") as file:
        header, *records = csv.reader(file)
    columns = ", ".join(header)
    marks = ", ".join("?" for _ in header)
    sql = f"INSERT INTO {table} ({columns}) VALUES ({marks})"
    connection.executemany(sql, [[value or None for value in r] for r in records])


def load_sample(connection: sqlite3.Connection) -> None:
    """共通データ（会社・株主・株式の保有）を、参照される表から順に入れる。"""
    for table in ["company", "shareholder", "shareholding"]:
        load_csv(connection, table, DATA_DIR / f"{table}.csv")


def votes_by_shareholder(
    connection: sqlite3.Connection, company_id: int
) -> dict[int, int]:
    """会社の株主ごとの議決権の数（株主の番号 -> 議決権の数）。"""
    row = connection.execute(
        "SELECT share_unit FROM company WHERE id = ?", (company_id,)
    ).fetchone()
    if row is None:
        raise LookupError(f"会社 {company_id} はない")
    rows = connection.execute(
        "SELECT shareholder_id, shares FROM shareholding"
        " WHERE company_id = ? ORDER BY shareholder_id",
        (company_id,),
    ).fetchall()
    return {holder: voting_rights(shares, row[0]) for holder, shares in rows}
```

<!-- replay: run -->
```text
12 passed
```

- `DATA_DIR` は、このファイルから 2 つ上のディレクトリの `data/` です（`practice/chapter08/shareholders.py` からも、`lib/chapter08/shareholders.py` からも、同じ `data/` を指します）
- `header, *records = csv.reader(file)` は、CSV の 1 行目を `header` に、残りを `records` のリストに分けます
- `?` は、SQL に値を渡す場所です。値を文字列に埋め込まず、`?` で渡すと、値に `'` が入っていても SQL が壊れません。表の名前は `?` で渡せないので、`f` 文字列で埋め込みます。表の名前は、プログラムの中で決めた値だけを使います
- `executemany` は、同じ SQL を、行ごとに実行します。`value or None` は、空の文字列を `None`（表では `NULL`）にします。第 11 章の就任の CSV で、続いている就任の終わりの日に使います
- `load_sample` は、参照される表（会社・株主）を先に、参照する表（株式の保有）を後に入れます。順を逆にすると、外部キーの検査で失敗します
- `votes_by_shareholder` は、表から株式の数を取り出し、**議決権の数の計算は 8.4 節の `voting_rights` に任せます**。「1 単元に 1 個」の規則は、ドメインモデルの 1 か所にだけ書きます。`fetchone()` は、1 行だけを取り出し、行がなければ `None` を返します

### Refactor: 完成した実装

完成形 `lib/chapter08/shareholders.py` と見比べてください。章全体のテストは次のとおりです。

```bash
uv run pytest test/chapter08
```

```text
12 passed
```

共通データそのものの整合（持株の合計が発行済株式の数を超えないこと、株主は個人 5 人と法人 3 社であること）は、`test/data/` のテストで確かめています。

### 予想の答え合わせ

数値の問いを確かめます。次の内容を `practice/chapter08/answer.py` に保存して、`uv run python -m practice.chapter08.answer` で実行します。

```python
from lib.chapter08.shareholders import (
    connect,
    load_sample,
    voting_rights,
    votes_by_shareholder,
)

print(voting_rights(30000, unit=100))
print(voting_rights(150, unit=100), voting_rights(99, unit=100))
connection = connect()
load_sample(connection)
votes = votes_by_shareholder(connection, company_id=1)
print(votes)
print(sum(votes.values()))
```

```text
300
1 0
{1: 300, 2: 200, 3: 150, 4: 120, 5: 80, 6: 70, 7: 50, 8: 30}
1000
```

- 1 つ目の問い: 30,000 ÷ 100 で 300 個です。150 株は 1 個、99 株は 0 個です（単元未満株式）
- 2 つ目の問い: 100,000 株 ÷ 100 で 1,000 個です。8 人とも単元の倍数の株式を持つので、端数は出ません。第 9 章の決議の問いは、この 1,000 個で考えます
- 3 つ目の問い: 言えません。S1 の責任は、株式を引き受けたときの引受価額が限度で、それは払込みで果たしています（有限責任）。借金は、法人である架空技研のものです
- 4 つ目の問い: 3 つに分けます（会社・株主・株式の保有）。表 1 つだと、株主の種類や会社の単元株式数を、行ごとに何度も書くことになり、書き間違いで食い違います

ER 図は、スキーマを SQLite に読み込んで **生成した** ものです。手で描いた図と見比べてください。

<!-- diagram: ch08-shareholders -->
```plantuml
@startuml
title 株式会社と株主（第 8 章）
hide circle
entity "company「株式会社」" as company {
  * id : INTEGER <<PK>>
  --
  * name : TEXT
  * issued_shares : INTEGER
  * share_unit : INTEGER
}
entity "shareholder「株主」" as shareholder {
  * id : INTEGER <<PK>>
  --
  * code : TEXT
  * kind : TEXT
}
entity "shareholding「株式の保有」" as shareholding {
  * company_id : INTEGER <<PK>> <<FK>>
  * shareholder_id : INTEGER <<PK>> <<FK>>
  --
  * shares : INTEGER
}
company ||--o{ shareholding : company_id
shareholder ||--o{ shareholding : shareholder_id
@enduml
```

見比べる観点です。

- **表の数**: 3 つです。「どの株主が、どの会社の株式を何株持つか」は、会社の属性でも株主の属性でもないので、独立した表にします（予想の問い 4）
- **主キー**: 株式の保有の表は、2 つの列の組が主キーで、どちらも外部キーでもあります（`<<PK>> <<FK>>`）
- **多重度**: 会社 1 つに保有の行は 0 個以上、保有の行 1 つに会社はちょうど 1 つです。株主の側も同じです。会社と株主は、保有の表を挟んで **多対多** になります（1 人の株主が複数の会社に、1 つの会社に複数の株主）
- **単元株式数の置き場所**: 単元株式数は会社ごとに決まるので、会社の表に置きます。保有の表に置くと、同じ会社の行に同じ値が並びます
- **議決権の数がない**: 議決権の数は、株式の数と単元株式数から計算できるので、列にしません。列にすると、株式の数を直したときに、議決権の数を直し忘れるおそれがあります（計算で求める属性は、第 14 章でくわしく扱います）

## 8.6 規則で言うと

1. **表は、ものごとごとに分ける。** 同じ名前を何度も書かず、番号（外部キー）で指す
2. **主キーで行を 1 つに決める。** 組で決まるものは、列の組を主キーにする
3. **計算の規則は、ドメインモデルの 1 か所に置く。** 表から取り出した値を、ドメインモデルの関数に渡す

| 混同しやすい点 | モデルの違い |
| :--- | :--- |
| 社員と従業員 | 会社法の社員は、株式会社では株主です（`shareholder` の表）。雇われて働く従業員は、会社と雇用契約を結ぶ人で、別のものです |
| 株式の数と議決権の数 | 株式の数は表の列（`shares`）、議決権の数は単元株式数で割って求める値（`voting_rights`）です |
| 主キーと外部キー | 主キーは自分の表の行を決める列、外部キーはほかの表の行を指す列。保有の表の 2 つの列は、両方を兼ねます |
| クラスとテーブル | クラスは振る舞い（メソッド）を持ち、テーブルは値だけを持ちます。議決権の数の計算は、Python の関数に置きました |

**このモデルが成り立たない場面**: 種類株式で、議決権のない株式や、議決権の数を変えた株式を発行した会社（第 13 章）、会社が持つ自己株式（議決権がない）、会社が経営を支配できる株主（相互保有）の議決権は扱いません。株主名簿は、ある時点の持株だけを持ち、株式の譲渡の履歴や、基準日（議決権を使える株主を決める日）を扱いません。

## 8.7 練習問題

| 種類 | 問題 |
| :--- | :--- |
| 想起 | 本文を閉じて、`SCHEMA` の `shareholding` の表を書いてください |
| 生成 | 株主ごとの持株の割合（発行済株式の数に対する割合）を返す関数 `holding_ratio(shares: int, issued: int) -> Fraction` を、テストから書いてください。発行済株式が 0 なら `ValueError` にします |
| 交互 | 議決権の数を、Python の `voting_rights` で計算しました。SQL の `shares / share_unit`（整数どうしの割り算は商になる）でも求められます。どちらに書くと、規則を変えるときに楽ですか |
| 図 | 株主の表に、株主の種類（個人・法人）を別の表にして番号で指す形の ER 図を描いてください。株主の種類は、0 人以上の株主に使われます |

??? note "解答（先に自分で取り組んでから、開いてください）"

    **想起**: 2 つの外部キーと、2 つの列の組の主キーがあるかを確かめてください。

    **生成**: 割合は、割り切れないことがあるので、分数（`Fraction`。第 9 章でくわしく扱います）で返します。

    ```python
    from fractions import Fraction


    def holding_ratio(shares: int, issued: int) -> Fraction:
        if issued <= 0:
            raise ValueError("発行済株式の数は 1 以上でなければならない")
        return Fraction(shares, issued)


    def test_持株の割合() -> None:
        assert holding_ratio(30000, 100000) == Fraction(3, 10)
        assert holding_ratio(1, 3) == Fraction(1, 3)
        with pytest.raises(ValueError, match="発行済株式"):
            holding_ratio(1, 0)
    ```

    **交互**: Python の `voting_rights` に書くと、規則が 1 か所にまとまります。例えば、単元未満株式の扱いを変えるとき、関数とそのテストだけを直せば済みます。SQL にも書くと、2 か所を同じように直す必要があります。ただし、何万人もの株主の議決権を合計するような集計は、データベースの中で計算したほうが、取り出す行が少なくて済みます（第 9 章の `GROUP BY`）。

    **図**: 株主の種類の表を作り、株主の表から外部キーで指します。

    <!-- diagram: manual -->
    ```plantuml
    @startuml
    hide circle
    entity "shareholder_kind「株主の種類」" as kind {
      * id : INTEGER <<PK>>
      --
      * name : TEXT
    }
    entity "shareholder「株主」" as shareholder {
      * id : INTEGER <<PK>>
      --
      * code : TEXT
      * kind_id : INTEGER <<FK>>
    }
    kind ||--o{ shareholder : kind_id
    @enduml
    ```

## 8.8 振り返り

- 予想の ER 図で、株式の数を株主の表の列にしようとしませんでしたか。そうすると、2 つの会社の株式を持つ S1 の株式の数を、どう書くことになったでしょうか
- 議決権の数を、表の列にしなかった理由を、1 行で書いてみてください

## 8.9 まとめ

- 株式会社の 4 つの特徴（法人・株主は社員・有限責任・所有と経営の分離）を、条文とともに整理した
- 会社・株主・株式の保有を 3 つの表に分け、主キー・外部キー・制約をスキーマに書いた
- 議決権の数を、ドメインモデルの関数 `voting_rights` で計算し、表から取り出した値に使った
- 共通データを CSV から読み込み、スキーマから ER 図を生成した

第 9 章では、ドメインモデル（クラス）とデータモデル（表）をつなぐ **リポジトリ** を作り、株主総会の決議（普通決議・特別決議・特殊決議）を判定します。
