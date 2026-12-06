---
type: Article
title: "第 22 章: ドメインモデルとデータモデルを往復して連載をまとめる"
description: "国際取引（知財の条約、ウィーン売買条約、インコタームズの危険の移転、租税条約）を題材に取引条件をモデルにし、連載のすべての表を 1 つのデータベースにまとめて、ドメインの境界とパッケージ図を描く。第 4・5 部の到達チェックつき。"
tags: [article,business-law-programming,python]
status: draft
generated: { by: claude-code, at: 2026-12-06T00:00:00Z }
---

# 第 22 章: ドメインモデルとデータモデルを往復して連載をまとめる

## 22.1 この章の地図

連載の最後の章です。前半では、架空技研が機器を海外に輸出する場面を扱います。売買の物品が運ばれる途中で壊れたとき、損を負うのは売主か買主か。**インコタームズ** の取引条件が、その境目（危険の移転の地点）を決めます。取引条件を、地点を属性に持つ列挙型にします。

後半では、第 8 章から作ってきた **すべての表を 1 つのデータベース** に入れ、表を **ドメイン**（連載の 5 つの部）に割り当てます。どの外部キーがドメインの境界をまたぐかを、スキーマから求め、連載全体の **パッケージ図** を描きます。

| 項目 | 内容 |
| :--- | :--- |
| 経営法務の題材 | 知的財産権の条約（パリ条約・特許協力条約・ベルヌ条約など）、ウィーン売買条約、インコタームズ（費用と危険の分岐）、租税条約 |
| 新しく使う Python | 新出なし（第 3 章の列挙型の属性、第 8 章の外部キー、第 10 章のスキーマを使い回す） |
| 新しく使うモデリング | ドメインの境界（表の割り当て）と、境界をまたぐ参照、パッケージ図 |
| 完成形 | 列挙型 `Incoterm`「インコタームズ 2020 の取引条件」・`Point`「物品の引渡しの地点」・`Party`「売買の当事者」、値オブジェクト `Domain`「連載のドメイン」、`risk_transfer_point`・`risk_bearer`・`connect_all`・`load_all_samples`・`row_counts`・`cross_domain_references` |
| ファイル | 実装: `lib/chapter22/overview.py`／テスト: `test/chapter22/`（自分で書くときは `practice/chapter22/`） |
| 前提 | 第 8〜21 章のスキーマと共通データ |

### 用語とコードの対応

| 経営法務の言葉 | 意味 | コードの名前 |
| :--- | :--- | :--- |
| インコタームズ | 国際商業会議所（ICC）が定めた、貿易の取引条件の解釈の規則 | `Incoterm` |
| 危険の移転 | 物品の滅失・損傷の損を負う人が、売主から買主に変わること | `risk_transfer_point`、`risk_bearer` |

## 22.2 予想する

1. FOB の条件で、積地の港で本船につり上げている最中（船上に置く前）に、機器が落ちて壊れました。損を負うのは、売主と買主のどちらですか
2. CIF の条件で、海上で船が沈みました。運賃と保険料を払ったのは売主です。損を負うのはどちらですか
3. DAP の条件で、海上で船が沈みました。どちらですか
4. 連載のすべての表を 1 つのデータベースに作り、共通データを全部入れると、表はいくつで、外部キーの違反は出ますか
5. 表を連載の 5 つの部（ドメイン）に割り当てると、ドメインの境界をまたぐ外部キーは、どれですか
6. **図を描く**: 連載全体のパッケージ図を描いてください。パッケージは 5 つの部で、パッケージどうしの依存（外部キーと、関数の使い回し）を矢印にします

## 22.3 国際取引の規則

### 知的財産権の条約

特許権・商標権は、国ごとに成り立ちます（属地主義）。日本の特許権は、外国では効きません。条約は、外国で権利を取る手続きをそろえます。

| 条約 | 要点 |
| :--- | :--- |
| パリ条約 | 内国民待遇、優先権（特許・実用新案は 12 か月、意匠・商標は 6 か月）、各国の特許の独立 |
| 特許協力条約（PCT） | 1 つの国際出願で、複数の国に出願したことにする |
| マドリッド協定議定書 | 商標の国際登録 |
| ベルヌ条約 | 著作権は、登録などの方式なしに生じる（無方式主義。第 7 章） |

### ウィーン売買条約とインコタームズ

**ウィーン売買条約**（国際物品売買契約に関する国際連合条約、CISG）は、営業所が別の締約国にある当事者どうしの物品の売買に当てはまります。日本では 2009 年 8 月 1 日に発効しました。当事者は、契約で条約を当てはめないことにできます。

**インコタームズ** は法律ではなく、ICC の規則です（この章は 2020 年版で書きました）。契約に「FOB 横浜（インコタームズ 2020）」のように書いて、はじめて当事者を拘束します。11 の規則があり、費用と危険を、売主と買主のどちらが、どこまで負うかを決めます。この章では 4 つを扱います。危険が買主に移るのは、EXW（工場渡し）は売主の施設で引き取れる状態にした時、FOB（本船渡し）と CIF（運賃保険料込み）は積地の港で本船の船上に置いた時、DAP（仕向地持込渡し）は仕向地で荷卸しの準備ができた時です（22.4 の表）。主な運送の費用は CIF と DAP で売主、保険は CIF だけ売主が負います。

- **CIF は、費用と危険の境目がずれます**。売主は仕向地までの運賃と保険料を払いますが、危険は積地で買主に移ります。海上で沈めば、損を負うのは買主で、買主が保険金を請求します

**租税条約** は、国をまたぐ取引の所得に 2 つの国が税を掛ける（二重課税）のを避けるため、国どうしで結びます。外国の会社が日本に支店などの **恒久的施設** を持たなければ、その事業の所得に日本は課税しない、などの決まりがあります。この章では説明だけにします。

## 22.4 ドメインモデル

### Red: 危険の移転のテストを書く

`practice/chapter22/test_overview.py` に書きます。

<!-- replay: set practice/chapter22/test_overview.py -->
```python
import pytest

from practice.chapter22.overview import (
    Incoterm,
    Party,
    Point,
    risk_bearer,
    risk_transfer_point,
)


def test_FOBとCIFは本船の船上で危険が移る() -> None:
    assert risk_transfer_point(Incoterm.FOB) is Point.ON_BOARD
    assert risk_transfer_point(Incoterm.CIF) is Point.ON_BOARD


def test_EXWは売主の施設で危険が移りDAPは仕向地で移る() -> None:
    assert risk_transfer_point(Incoterm.EXW) is Point.SELLER_PREMISES
    assert risk_transfer_point(Incoterm.DAP) is Point.DESTINATION


@pytest.mark.parametrize(
    ("passed", "bearer"),
    [
        (None, Party.SELLER),
        (Point.SELLER_PREMISES, Party.SELLER),
        (Point.ON_BOARD, Party.BUYER),
        (Point.DESTINATION, Party.BUYER),
    ],
)
def test_FOBで滅失したときに危険を負う人(passed: Point | None, bearer: Party) -> None:
    assert risk_bearer(Incoterm.FOB, passed) is bearer


def test_DAPでは海上で滅失すれば売主() -> None:
    assert risk_bearer(Incoterm.DAP, Point.ON_BOARD) is Party.SELLER
    assert risk_bearer(Incoterm.DAP, Point.DESTINATION) is Party.BUYER
```

<!-- replay: run -->
```text
ModuleNotFoundError
```

### Green: 取引条件と地点

`practice/chapter22/overview.py` に書きます。

<!-- replay: set practice/chapter22/overview.py -->
```python
import sqlite3
from dataclasses import dataclass
from enum import Enum

from lib.chapter08.shareholders import DATA_DIR, SCHEMA, load_csv
from lib.chapter10.organ_design import ORGAN_SCHEMA
from lib.chapter11.officers import OFFICER_SCHEMA
from lib.chapter13.share_classes import SHARE_CLASS_SCHEMA
from lib.chapter14.dividends import BALANCE_SHEET_SCHEMA
from lib.chapter16.company_group import GROUP_SCHEMA
from lib.chapter18.contract_types import CONTRACT_SCHEMA
from lib.chapter20.consumer import CONSUMER_SCHEMA
from lib.chapter21.inheritance import FAMILY_SCHEMA


class Point(Enum):
    """物品の引渡しの地点（運ばれる順）"""

    SELLER_PREMISES = "売主の施設で、引き取れる状態にした"
    ON_BOARD = "積地の港で、本船の船上に置いた"
    DESTINATION = "仕向地で、荷卸しの準備ができた"


class Party(Enum):
    """売買の当事者"""

    SELLER = "売主"
    BUYER = "買主"


class Incoterm(Enum):
    """インコタームズ 2020 の取引条件"""

    EXW = ("EXW（工場渡し）", Point.SELLER_PREMISES, False, False)
    FOB = ("FOB（本船渡し）", Point.ON_BOARD, False, False)
    CIF = ("CIF（運賃保険料込み）", Point.ON_BOARD, True, True)
    DAP = ("DAP（仕向地持込渡し）", Point.DESTINATION, True, False)

    def __init__(
        self,
        label: str,
        transfer: Point,
        seller_pays_freight: bool,
        seller_insures: bool,
    ) -> None:
        self.label = label
        self.transfer = transfer  # 危険が売主から買主に移る地点
        self.seller_pays_freight = seller_pays_freight  # 主な運送の費用
        self.seller_insures = seller_insures  # 運送中の保険


def risk_transfer_point(term: Incoterm) -> Point:
    """危険（物品の滅失・損傷の負担）が買主に移る地点。"""
    return term.transfer


def risk_bearer(term: Incoterm, passed: Point | None) -> Party:
    """物品が passed の地点を過ぎた後に滅失したとき、危険を負う当事者。
    passed が None なら、最初の地点の前（売主の手元）。"""
    order = list(Point)
    if passed is not None and order.index(passed) >= order.index(term.transfer):
        return Party.BUYER
    return Party.SELLER
```

<!-- replay: run -->
```text
7 passed
```

- **地点は、運ばれる順に並べた列挙型**: `Point` の値の定義の順が、物品の運ばれる順です。`list(Point)` の位置（`index`）で、地点の前後を比べます
- **危険の移る地点は、取引条件の属性**: `Incoterm` の値は、名前・地点・運賃・保険の組です。FOB と CIF は、地点が同じで、費用の属性だけが違います。費用と危険を別の属性にしたので、「費用を払う人が危険も負う」という思い込みが、モデルに入りません
- **危険を負う人は、地点の比較で決まる**: `risk_bearer` は、滅失の前に過ぎた地点が、危険の移る地点と同じか後なら買主、前なら売主を返します。最初の地点の前（`None`）は売主です

取引条件ごとの結果を、すべての組み合わせで呼んだ表です（実装から生成）。

<!-- diagram: ch22-risk -->

### Red: 連載全体の表のテストを書く

`import` の行を書き換えて、テストを足します。

<!-- replay: imports practice/chapter22/test_overview.py -->
```python
import pytest

from practice.chapter22.overview import (
    ALL_TABLES,
    SERIES_DOMAINS,
    Incoterm,
    Party,
    Point,
    connect_all,
    cross_domain_references,
    load_all_samples,
    risk_bearer,
    risk_transfer_point,
    row_counts,
)
```

<!-- replay: add practice/chapter22/test_overview.py -->
```python
def test_表はどれか1つのドメインに属する() -> None:
    owned = [table for domain in SERIES_DOMAINS for table in domain.tables]
    assert sorted(owned) == sorted(ALL_TABLES)
    assert len(owned) == len(set(owned))


def test_ドメインは第1章から第22章までを重ならずに覆う() -> None:
    chapters = [c for domain in SERIES_DOMAINS for c in domain.chapters]
    assert chapters == list(range(1, 23))


def test_すべての表を1つのデータベースに作り共通データを入れられる() -> None:
    connection = connect_all()
    load_all_samples(connection)
    assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
    counts = dict(row_counts(connection))
    assert counts["shareholder"] == 8
    assert counts["contract"] == 8
    assert counts["consumer_transaction"] == 4
    assert counts["person"] == 8


def test_境界をまたぐ外部キーは会社の表への2本だけ() -> None:
    assert cross_domain_references(connect_all()) == [
        ("share_class", "company"),
        ("balance_sheet", "company"),
    ]
```

<!-- replay: run -->
```text
ImportError: cannot import name 'ALL_TABLES'
```

### Green: ドメインと、1 つのデータベース

末尾に足します。

<!-- replay: add practice/chapter22/overview.py -->
```python
@dataclass(frozen=True)
class Domain:
    """連載のドメイン"""

    label: str
    chapters: range
    tables: tuple[str, ...]


SERIES_DOMAINS = (
    Domain("知的財産権", range(1, 8), ()),
    Domain(
        "株式会社の機関",
        range(8, 12),
        (
            "company",
            "shareholder",
            "shareholding",
            "company_profile",
            "organ",
            "officer",
            "appointment",
        ),
    ),
    Domain(
        "設立・資金調達・事業再編",
        range(12, 17),
        ("share_class", "share_class_feature", "balance_sheet", "group_company"),
    ),
    Domain("契約", range(17, 20), ("counterparty", "contract", "claim", "guarantee")),
    Domain(
        "消費者保護・倒産・相続",
        range(20, 23),
        ("consumer_transaction", "person", "parentage", "marriage"),
    ),
)
ALL_SCHEMAS = (
    SCHEMA,
    ORGAN_SCHEMA,
    OFFICER_SCHEMA,
    SHARE_CLASS_SCHEMA,
    BALANCE_SHEET_SCHEMA,
    GROUP_SCHEMA,
    CONTRACT_SCHEMA,
    CONSUMER_SCHEMA,
    FAMILY_SCHEMA,
)
ALL_TABLES = tuple(table for domain in SERIES_DOMAINS for table in domain.tables)


def connect_all() -> sqlite3.Connection:
    """連載のすべての表を、1 つのデータベースに作る。"""
    connection = sqlite3.connect(":memory:")
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript("".join(ALL_SCHEMAS))
    return connection


def load_all_samples(connection: sqlite3.Connection) -> None:
    """共通データを、参照される表から順に（ドメインの順に）入れる。"""
    for table in ALL_TABLES:
        load_csv(connection, table, DATA_DIR / f"{table}.csv")


def row_counts(connection: sqlite3.Connection) -> list[tuple[str, int]]:
    """表ごとの行の数。"""
    return [
        (table, connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])
        for table in ALL_TABLES
    ]


def cross_domain_references(connection: sqlite3.Connection) -> list[tuple[str, str]]:
    """ドメインの境界をまたぐ外部キー（参照する表, 参照される表）。"""
    domain_of = {table: d.label for d in SERIES_DOMAINS for table in d.tables}
    found = []
    for table in ALL_TABLES:
        for row in connection.execute(f"PRAGMA foreign_key_list({table})"):
            if domain_of[row[2]] != domain_of[table]:
                found.append((table, row[2]))
    return found
```

<!-- replay: run -->
```text
11 passed
```

- **ドメインは、章の範囲と表の組**: `Domain` は、名前・章（`range`）・表の名前の組です。第 1 部（知的財産権）は表を持ちません。第 1〜7 章は、ドメインモデルだけで書いたからです
- **割り当ての漏れと重なりを、テストで確かめる**: すべての表が、ちょうど 1 つのドメインに属すること、章が 1〜22 を重ならずに覆うことを、テストにします。表を足したのにドメインに割り当て忘れると、テストが落ちます
- **入れる順は、参照される表から**: `load_all_samples` は、ドメインの順（`ALL_TABLES`）に CSV を入れます。外部キーの制約を有効にしているので、参照される行が先にないと失敗します。`SERIES_DOMAINS` の表の順は、この制約を満たすように並べました

完成形のテストには、ここまでの 11 件に加えて、4 つの取引条件の運賃と保険、CIF の危険のテストがあります。章全体のテストは次のとおりです。

```bash
uv run pytest test/chapter22
```

```text
16 passed
```

## 22.5 データモデル

連載のすべての表の ER 図です（`connect_all` のスキーマから生成）。

<!-- diagram: ch22-all-tables -->
```plantuml
@startuml
title 連載のすべての表（第 22 章）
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
entity "officer「役員等」" as officer {
  * id : INTEGER <<PK>>
  --
  * code : TEXT
}
entity "appointment「就任」" as appointment {
  * id : INTEGER <<PK>>
  --
  * company_id : INTEGER <<FK>>
  * officer_id : INTEGER <<FK>>
  * role : TEXT
  * valid_from : TEXT
  valid_to : TEXT
}
entity "share_class「株式の種類」" as share_class {
  * id : INTEGER <<PK>>
  --
  * company_id : INTEGER <<FK>>
  * name : TEXT
}
entity "share_class_feature「種類株式の内容の定め」" as share_class_feature {
  * share_class_id : INTEGER <<PK>> <<FK>>
  * feature : TEXT <<PK>>
  --
  * detail : TEXT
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
entity "group_company「グループの会社」" as group_company {
  * id : INTEGER <<PK>>
  --
  * code : TEXT
  * name : TEXT
  parent_id : INTEGER <<FK>>
  * votes_held : INTEGER
  * total_votes : INTEGER
}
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
entity "consumer_transaction「消費者との取引」" as consumer_transaction {
  * id : INTEGER <<PK>>
  --
  * kind : TEXT
  * concluded_on : TEXT
  document_received_on : TEXT
  * misrepresented : INTEGER
  known_on : TEXT
}
entity "person「人」" as person {
  * id : INTEGER <<PK>>
  --
  * code : TEXT
  * alive : INTEGER
  * renounced : INTEGER
}
entity "parentage「親子」" as parentage {
  * child_id : INTEGER <<PK>> <<FK>>
  * parent_id : INTEGER <<PK>> <<FK>>
  --
}
entity "marriage「婚姻」" as marriage {
  * id : INTEGER <<PK>>
  --
  * partner_id : INTEGER <<FK>>
  * other_id : INTEGER <<FK>>
}
company ||--o{ shareholding : company_id
shareholder ||--o{ shareholding : shareholder_id
company ||--o| company_profile : company_id
company ||--o{ organ : company_id
company ||--o{ appointment : company_id
officer ||--o{ appointment : officer_id
company ||--o{ share_class : company_id
share_class ||--o{ share_class_feature : share_class_id
company ||--o{ balance_sheet : company_id
group_company |o--o{ group_company : parent_id
counterparty ||--o{ contract : counterparty_id
contract ||--o{ claim : contract_id
claim ||--o{ guarantee : claim_id
person ||--o{ parentage : child_id
person ||--o{ parentage : parent_id
person ||--o{ marriage : partner_id
person ||--o{ marriage : other_id
@enduml
```

- **5 つの島に分かれる**: 外部キーでつながる表のまとまりは、株式会社（第 8〜14 章）、企業グループ（第 16 章）、契約（第 17〜19 章）、消費者との取引（第 20 章）、家族（第 21 章）の 5 つです。架空技研の会社の行（`company`）と、企業グループの会社（`group_company`）、取引先（`counterparty`）は、外部キーでつながっていません
- **つながないことを選んだ**: どれも「架空技研」を指していますが、表どうしを外部キーで結ぶと、契約の表を使うだけの章でも、株主の表を先に作らなければならなくなります。章ごとに表を作って試せるように、ドメインの境界では外部キーを張らず、共通の記号（会社の `code` など）で対応させました。境界をまたぐ外部キーは、同じ株式会社の資本の話である、株式の種類と純資産の部から `company` への 2 本だけです
- **ドメインモデルでは、関数でつながる**: 表がつながっていなくても、コードは章をまたいで関数を使い回しています。第 19 章の時効は第 2 章の `expiry_date` を、第 20・21 章は第 19 章の期間の関数を使います。この依存は、表からは見えません。パッケージ図に描きます

## 22.6 予想の答え合わせ

次の内容を `practice/chapter22/answer.py` に保存して、`uv run python -m practice.chapter22.answer` で実行します。

```python
from lib.chapter22.overview import (
    ALL_TABLES,
    Incoterm,
    Point,
    connect_all,
    cross_domain_references,
    load_all_samples,
    risk_bearer,
    row_counts,
)

print(risk_bearer(Incoterm.FOB, Point.SELLER_PREMISES).value)
print(risk_bearer(Incoterm.CIF, Point.ON_BOARD).value)
print(risk_bearer(Incoterm.DAP, Point.ON_BOARD).value)
connection = connect_all()
load_all_samples(connection)
print(len(ALL_TABLES), connection.execute("PRAGMA foreign_key_check").fetchall())
print(sum(count for _, count in row_counts(connection)))
print(cross_domain_references(connection))
```

```text
売主
買主
売主
19 []
101
[('share_class', 'company'), ('balance_sheet', 'company')]
```

- 1 つ目の問い: 売主です。FOB の危険は、本船の船上に置いた時に移ります。つり上げている最中は、まだ移っていません
- 2 つ目の問い: 買主です。運賃と保険料を払ったのが売主でも、危険は積地で移っています
- 3 つ目の問い: 売主です。DAP の危険は、仕向地で移ります
- 4 つ目の問い: 表は 19 で、外部キーの違反は出ません（空の一覧）。共通データは全部で 101 行です。5 つ目の問い: `share_class` と `balance_sheet` から `company` への 2 本です

連載全体のパッケージ図です。外部キーの依存は `cross_domain_references` の結果から、関数の依存は各章の `import` の行から描きました（手で描いた図）。

<!-- diagram: manual -->
```plantuml
@startuml
title 連載全体のドメイン（第 22 章）
package "知的財産権（第 1〜7 章）" as ip {
  class "RegisteredRight「登録された権利」" as RegisteredRight
  class "Patent「特許権」" as Patent
}
package "株式会社の機関（第 8〜11 章）" as organ {
  class "company「株式会社」" as company
  class "Violation「違反」" as Violation
}
package "設立・資金調達・事業再編（第 12〜16 章）" as finance {
  class "share_class「株式の種類」" as share_class
  class "group_company「グループの会社」" as group_company
}
package "契約（第 17〜19 章）" as contract {
  class "Contract「契約」" as Contract
  class "LimitationRule「期間の制限の規則」" as LimitationRule
}
package "消費者保護・倒産・相続（第 20〜22 章）" as consumer {
  class "ConsumerTransaction「消費者との取引」" as ConsumerTransaction
  class "Family「家族」" as Family
}
finance ..> organ : 外部キーと関数
contract ..> organ : 関数（違反）
contract ..> ip : 関数（期間の満了の日）
consumer ..> contract : 関数（期間の規則）
consumer ..> organ : 関数（違反）
@enduml
```

見比べる観点です。

- **依存の向きは、後の部から前の部へ**: 矢印は、どれも後の部から前の部に向きます。前の部は、後の部を知りません。連載の順に読めるのは、この向きのおかげです
- **汎用の部品が、ドメインに置かれている**: 期間の満了の日（`expiry_date`）は知的財産権に、違反（`Violation`）は株式会社の機関に置かれ、ほかのドメインから使われています。どちらもそのドメインの言葉ではありません。共通の部品（共有カーネル）のパッケージに移すと、契約のドメインが知的財産権に依存しなくなります。練習問題で扱います

## 22.7 規則で言うと

1. **ドメインモデルとデータモデルは、同じ概念の 2 つの見方として往復する。** クラス図から表を作り、表から作った値をドメインモデルに戻して判定する（第 8 章から第 21 章まで、毎章この往復をしました）
2. **ドメインの境界は、表とパッケージの割り当てで決め、テストで確かめる。** 境界をまたぐ参照は、スキーマとコードから求めて、図にする
3. **費用と危険のように、いっしょに語られる 2 つの概念は、別の属性にする。** 1 つの属性にまとめると、ずれる場面（CIF）を表せない

ドメインモデルとデータモデルを往復する手順を、連載全体でまとめます。

| 手順 | ドメインモデル | データモデル |
| :--- | :--- | :--- |
| 1 | 用語を集め、クラス図を描く（第 1 章） | — |
| 2 | 値オブジェクトとエンティティ、集約の境界を決める（第 2・6 章） | 集約ごとに表を作り、主キーを決める（第 8 章） |
| 3 | 関連と多重度を描く（第 9・18 章） | 外部キーと、多対多の関連の表を作る（第 13・21 章） |
| 4 | 規則を、判定の関数と列挙型の属性にする（第 3・10・19 章） | 規則から作れる制約だけを CHECK にし、規則そのものは表に持たない（第 10・14 章） |
| 5 | 表の行から値オブジェクトを組み立て、判定する（第 16・21 章） | 期間の重なりや再帰の問い合わせなど、集合の操作は SQL に任せる（第 11・16 章） |
| 6 | パッケージの依存を描く（この章） | ドメインごとに表を割り当て、境界をまたぐ外部キーを数える（この章） |

**このモデルが成り立たない場面**: インコタームズの 11 の規則のうち 4 つだけを扱い、費用の細かい分担（輸出・輸入の通関、積込み・荷卸しの費用）、CIF の保険の条件（最低の補償）、FCA や CPT などの複合輸送の規則は扱いません。ウィーン売買条約の適用の判定や、知的財産権の条約の手続き、租税条約の中身は、説明だけです。連載全体の表は、架空技研を表す行を共通の記号で対応させているだけで、外部キーで一致を強制していません。

## 22.8 練習問題

| 種類 | 問題 |
| :--- | :--- |
| 想起 | 本文を閉じて、4 つの取引条件の、危険の移る地点・運賃・保険の表を書いてください |
| 生成 | 輸出の契約の表 `export_contract`（`contract_id` は第 18 章の `contract` への外部キー、`incoterm`、`port`）を足すとき、どのドメインに割り当てますか。`SERIES_DOMAINS` に足し、`cross_domain_references` のテストがどう変わるかを、テストから書いて確かめてください |
| 交互 | 第 15 章の事業再編の方針の表と、この章の取引条件の列挙型を比べて、「規則の違いを属性の値に置き、計算は 1 つの関数にする」形が、どちらにも使われていることを説明してください |
| 図 | 期間の満了の日と違反を、共通の部品のパッケージ（`shared`）に移したパッケージ図を描いてください。矢印の数がどう変わるかを数えます |

??? note "解答（先に自分で取り組んでから、開いてください）"

    **想起**: 22.3 の表と見比べてください。FOB と CIF は危険の地点が同じで、費用だけが違います。

    **生成**: 輸出の契約は契約の一種なので、「契約」のドメインに足します。`contract` と同じドメインなので、境界をまたぐ外部キーは増えません。テストは、`ALL_TABLES` に `export_contract` が入ること、`cross_domain_references` の結果が変わらないことを確かめます。インコタームズの列は、第 18 章の契約の種類と同じく、`Incoterm` の名前の一覧から CHECK を作ります。

    **交互**: 第 15 章では、事業再編の手法ごとの違い（承継の方式・債権者の異議）を方針の表の値に置き、判定の関数は 1 つでした。この章でも、取引条件の違い（危険の地点・費用）を列挙型の値に置き、`risk_bearer` は 1 つです。取引条件を足すときは、値を 1 つ足すだけで、関数は変わりません。

    **図**:

    <!-- diagram: manual -->
    ```plantuml
    @startuml
    package "共通の部品（expiry_date・Violation）" as shared
    package "知的財産権" as ip
    package "株式会社の機関" as organ
    package "設立・資金調達・事業再編" as finance
    package "契約" as contract
    package "消費者保護・倒産・相続" as consumer
    ip ..> shared
    organ ..> shared
    finance ..> organ
    contract ..> shared
    consumer ..> contract
    consumer ..> shared
    @enduml
    ```

    ドメインどうしの矢印は 5 本から 2 本に減り、契約は知的財産権にも株式会社の機関にも依存しなくなります。共通の部品への矢印が増えますが、共通の部品は、どのドメインにも依存しません。

## 22.9 到達チェック（第 4・5 部）

第 17〜22 章で学んだことを、**本文を見ずに、白紙に書き出して** 確かめます。書き終えてから、カッコの中の節と見比べてください。

| # | 白紙に書き出すこと | 見比べる節 |
| :--- | :--- | :--- |
| 1 | **図を描く**: 連載全体のパッケージ図（5 つのドメインと依存の矢印） | 22.6 |
| 2 | **図を描く**: 契約の成立から解除までの状態機械図（出来事とガード） | 17.6 の答え合わせ |
| 3 | 保証と連帯保証の違いを、抗弁の有無（属性）と、保証人が負う額の計算で説明する | 18.3、18.4 |
| 4 | 時効の 2 つの起算点と、満了の日の求め方（早いほう・完成猶予・更新） | 19.3、19.4 |
| 5 | クーリング・オフの最後の日を、受け取った日を 1 日目に数えて求め、通知を発した日で判定する | 20.3、20.4 |
| 6 | 法定相続分を分数で計算する手順（順位・配偶者の割合・系統の等分・代襲と放棄） | 21.3、21.4 |
| 7 | ドメインモデルとデータモデルを往復する手順（6 つ） | 22.7 |

## 22.10 振り返り・まとめ

- 予想の 2 で、運賃と保険料を払った売主が損を負うと考えましたか。費用と危険は、CIF では別の地点で分かれます

この章では、次のことをしました。

- インコタームズの取引条件を、危険の地点と費用を属性に持つ列挙型にし、危険を負う人を地点の前後で判定した
- 連載のすべての表を 1 つのデータベースに作り、表をドメインに割り当てて、境界をまたぐ外部キーを求めた
- 連載全体のパッケージ図を描き、ドメインモデルとデータモデルを往復する手順をまとめた

連載はこれで終わりです。経営法務の規則は、改正で変わります。この連載では、法令の数値（年数・割合・日数・金額）を、判定の関数の引数の既定値と、一か所の定数や表にまとめました。改正があったら、テストの境界値を新しい値に直し、テストが落ちるのを確かめてから定数を直してください。記事の確認日も、あわせて直します。
