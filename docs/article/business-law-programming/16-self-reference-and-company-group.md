---
type: Article
title: "第 16 章: 自己参照の関連と再帰で企業グループをたどる"
description: "親会社と子会社（議決権の過半数、完全子会社、子会社の子会社）、持分会社（合名・合資・合同）と社員の責任、LLP と投資事業有限責任組合を題材に、自分を指す関連と表、再帰の関数と WITH RECURSIVE の問い合わせを作る。第 3 部の到達チェックつき。"
tags: [article,business-law-programming,python]
status: draft
generated: { by: claude-code, at: 2026-12-06T00:00:00Z }
---

# 第 16 章: 自己参照の関連と再帰で企業グループをたどる

## 16.1 この章の地図

第 15 章の株式交換・株式移転で、会社は別の会社の親会社になります。親会社の子会社が、さらに別の会社を子会社にすると、**企業グループ** の木ができます。会社が会社を持つ関係は、クラスで言えば **同じクラスどうしの関連**（自己参照）です。子会社の子会社まで含めて「子会社」を求めるには、木を **再帰** でたどります。

後半では、株式会社でない会社（**持分会社**）を扱います。合名会社・合資会社・合同会社は、社員（出資者）の責任の組み合わせで区別されます。

| 項目 | 内容 |
| :--- | :--- |
| 経営法務の題材 | 親会社と子会社（議決権の過半数、子会社の子会社）、完全子会社、持分会社（合名・合資・合同）と社員の責任、有限責任社員の責任の限度、LLP・投資事業有限責任組合などとの比較 |
| 新しく使う Python | 再帰の関数、`WITH RECURSIVE`（SQL の再帰の問い合わせ） |
| 新しく使うモデリング | 自己参照の関連（クラスと表）、木構造、オブジェクト図（企業グループ） |
| 完成形 | 値オブジェクト `GroupCompany`「グループの会社」・`CompanyGroup`「企業グループ」、列挙型 `MemberLiability`「社員の責任」・`MembershipCompanyKind`「持分会社の種類」、`member_violations`・`liability_cap`、表 `group_company` と `subsidiaries_in_table`・`load_group` |
| ファイル | 実装: `lib/chapter16/company_group.py`／共通データ: `data/group_company.csv`／テスト: `test/chapter16/`（自分で書くときは `practice/chapter16/`） |
| 前提 | 第 9 章（過半数の基準）、第 10 章（違反の一覧）、第 15 章（株式交換・株式移転） |

### 用語とコードの対応

| 経営法務の言葉 | 意味 | コードの名前 |
| :--- | :--- | :--- |
| 子会社 | 会社が総株主の議決権の過半数を持つ株式会社など（第 2 条 第 3 号） | `is_controlled`、`subsidiaries` |
| 親会社 | 株式会社を子会社とする会社など（第 2 条 第 4 号） | `parent` |
| 完全子会社 | 親会社が発行済株式の全部を持つ子会社 | `is_wholly_owned` |
| 持分会社 | 合名会社・合資会社・合同会社 | `MembershipCompanyKind` |
| 無限責任社員 | 会社の債務を、限度なく弁済する責任を負う社員 | `MemberLiability.UNLIMITED` |
| 有限責任社員 | 出資の価額を限度に責任を負う社員 | `MemberLiability.LIMITED` |

## 16.2 予想する

架空技研の企業グループは、次のとおりです。議決権の割合は、親が持つ割合です。

| 会社 | 親 | 親が持つ議決権 |
| :--- | :--- | ---: |
| G1 架空技研 | — | — |
| G2 架空ソフト | G1 | 1,000 個のうち 1,000 個 |
| G3 架空販売 | G1 | 1,000 個のうち 600 個 |
| G4 架空物流 | G3 | 1,000 個のうち 550 個 |
| G5 架空精機 | G1 | 1,000 個のうち 300 個 |
| G6 架空工業 | G5 | 1,000 個のうち 600 個 |

1. 架空技研の子会社はどれですか。完全子会社はどれですか
2. G6 架空工業は、架空技研の子会社ですか
3. 架空技研が、架空販売の議決権をちょうど 500 個（半分）持つなら、架空販売は子会社ですか
4. 合資会社を、有限責任社員だけで作れますか。合同会社に、無限責任社員を加えられますか
5. 合同会社の社員が、100 万円の出資を約束し、60 万円を払い込みました。会社の債務について、この社員の責任の上限はいくらですか
6. **図を描く**: グループの会社を 1 つの表にした ER 図を描いてください。親の会社を指す列を持たせます（枠の例は次のとおりです）

<!-- diagram: manual -->
```plantuml
@startuml
hide circle
entity "?「グループの会社」" as group_company {
  * id : INTEGER <<PK>>
  --
  * code : TEXT
  ?
}
@enduml
```

## 16.3 会社のつながりと持分会社

### 親会社と子会社

**子会社** は、会社が総株主の議決権の **過半数**（半分を含まない。第 9 章の `MAJORITY`）を持つ株式会社、そのほか、会社が経営を支配している法人として法務省令で定めるものです（第 2 条 第 3 号。2026 年 12 月 6 日に、会社法の条文で確かめました。以下同じ）。**親会社** は、株式会社を子会社とする会社などです（同条 第 4 号）。

- **子会社の子会社も子会社**: 法務省令（会社法施行規則 第 3 条）は、親会社が、自社と子会社を合わせて議決権の過半数を持つ会社も、子会社とします。この記事では、施行規則の本文を一次情報で読めていません。そこで、「子会社が過半数を持つ会社」をたどって子会社とする、単純な形にします
- **完全子会社**: 親会社が発行済株式の全部を持つ子会社です。株式交換・株式移転（第 15 章）で生まれます。この記事では、議決権の全部を持つことで表します

### 持分会社と社員の責任

持分会社は、出資者（**社員**）が会社の経営にも当たる会社です。社員の責任の組み合わせで、3 つの種類が決まります（第 576 条 第 2 項〜第 4 項）。

| 種類 | 社員の責任 | 条文 |
| :--- | :--- | :--- |
| 合名会社 | 全員が無限責任社員 | 第 576 条 第 2 項 |
| 合資会社 | 無限責任社員と有限責任社員の両方 | 第 576 条 第 3 項 |
| 合同会社 | 全員が有限責任社員 | 第 576 条 第 4 項 |

- 社員は、会社の財産で債務を払いきれないときなどに、連帯して会社の債務を弁済する責任を負います（第 580 条 第 1 項）
- **有限責任社員の責任は、出資の価額のうち、まだ履行していない額が限度** です（第 580 条 第 2 項）。払い込んだ分は、すでに会社の財産になっているからです
- 持分会社の業務は、原則として社員が執行し、定款の変更には総社員の同意が要ります。種類の変更（合資会社から合同会社へなど）は、定款の変更で行います。株式会社との間の変更は **組織変更** と呼びます。この章のモデルでは扱いません

### 会社でない仕組みとの比較

事業のための仕組みには、会社のほかにもあります。次の表は、この記事を書いた時点で、根拠の法律の条文を一次情報で確かめていません。一般的な説明として読んでください。

| 仕組み | 法人格 | 出資者の責任 |
| :--- | :--- | :--- |
| 特例有限会社 | ある（株式会社の一種として存続する、会社法の施行前の有限会社） | 有限責任 |
| LLP（有限責任事業組合） | ない | 全員が有限責任 |
| 投資事業有限責任組合 | ない | 無限責任組合員と有限責任組合員 |
| NPO 法人（特定非営利活動法人） | ある | — （出資者という考え方がない） |

## 16.4 ドメインモデル

### Red: 企業グループのテストを書く

`practice/chapter16/test_company_group.py` に書きます。

<!-- replay: set practice/chapter16/test_company_group.py -->
```python
import pytest

from practice.chapter16.company_group import CompanyGroup, GroupCompany

G1 = GroupCompany("G1", "架空技研")
G2 = GroupCompany("G2", "架空ソフト", G1, 1000, 1000)
G3 = GroupCompany("G3", "架空販売", G1, 600, 1000)
G4 = GroupCompany("G4", "架空物流", G3, 550, 1000)
G5 = GroupCompany("G5", "架空精機", G1, 300, 1000)
G6 = GroupCompany("G6", "架空工業", G5, 600, 1000)
GROUP = CompanyGroup((G1, G2, G3, G4, G5, G6))


def test_親が議決権の過半数を持てば子会社() -> None:
    assert G3.is_controlled() is True
    assert GroupCompany("X", "x", G1, 501, 1000).is_controlled() is True
    assert GroupCompany("Y", "y", G1, 500, 1000).is_controlled() is False
    assert G1.is_controlled() is False


def test_すべての議決権を持てば完全子会社() -> None:
    assert G2.is_wholly_owned() is True
    assert G3.is_wholly_owned() is False
    assert GroupCompany("Z", "z", None, 1, 1).is_wholly_owned() is False


def test_子会社の子会社も子会社() -> None:
    assert GROUP.subsidiaries("G1") == [G2, G3, G4]


def test_子会社でない会社の先はたどらない() -> None:
    assert GROUP.subsidiaries("G5") == [G6]
    assert G6 not in GROUP.subsidiaries("G1")


def test_グループにない会社はエラー() -> None:
    with pytest.raises(LookupError, match="グループに G9 はない"):
        GROUP.subsidiaries("G9")
```

<!-- replay: run -->
```text
ModuleNotFoundError
```

### Green: 自分を指す関連と、再帰

<!-- replay: set practice/chapter16/company_group.py -->
```python
from dataclasses import dataclass

from lib.chapter09.resolution import MAJORITY


@dataclass(frozen=True)
class GroupCompany:
    """グループの会社"""

    code: str
    name: str
    parent: "GroupCompany | None" = None
    votes_held: int = 0  # 親が持つ議決権の数
    total_votes: int = 1

    def is_controlled(self) -> bool:
        """親が議決権の過半数を持つか。"""
        if self.parent is None:
            return False
        return MAJORITY.is_met(self.votes_held, self.total_votes)

    def is_wholly_owned(self) -> bool:
        """親がすべての議決権を持つか。"""
        return self.parent is not None and self.votes_held == self.total_votes


@dataclass(frozen=True)
class CompanyGroup:
    """企業グループ"""

    companies: tuple[GroupCompany, ...]

    def find(self, code: str) -> GroupCompany:
        for company in self.companies:
            if company.code == code:
                return company
        raise LookupError(f"グループに {code} はない")

    def subsidiaries(self, code: str) -> list[GroupCompany]:
        """子会社（子会社の子会社を含む）。"""
        top = self.find(code)
        found = []
        for company in self.companies:
            if company.parent is top and company.is_controlled():
                found.append(company)
                found.extend(self.subsidiaries(company.code))
        return found
```

<!-- replay: run -->
```text
5 passed
```

- **`parent: "GroupCompany | None"`**: クラスの中で、まだ定義の終わっていない自分の名前を型に使うので、文字列で書きます。会社は、親の会社（同じクラスの値）を 1 つ持つか、持ちません（グループの頂点）。これが **自己参照** の関連です
- **親を指す向きにする**: 親が子の並びを持つ形もありますが、子が親を 1 つ指す形にしました。表の外部キーと同じ向きです
- **`subsidiaries` は、自分を呼ぶ（再帰）**: 頂点の直接の子のうち、過半数を持たれている会社を集め、それぞれについて、同じ関数で子会社を集めて足します。子のない会社では、何も足さずに終わります。過半数を持たれていない会社（G5）の先は、たどりません
- 値オブジェクトは、作った後に変えられない（`frozen=True`）ので、親を後から付け替えられません。親を先に作るしかないので、**循環**（A の親が B、B の親が A）は作れません。表では、作れてしまいます（16.5 節）

### Red: 持分会社のテストを書く

`import` の行を書き換えて、テストを足します。

<!-- replay: imports practice/chapter16/test_company_group.py -->
```python
import pytest

from lib.chapter10.organ_design import Violation
from practice.chapter16.company_group import (
    CompanyGroup,
    GroupCompany,
    MemberLiability,
    MembershipCompanyKind,
    liability_cap,
    member_violations,
)

G1 = GroupCompany("G1", "架空技研")
G2 = GroupCompany("G2", "架空ソフト", G1, 1000, 1000)
G3 = GroupCompany("G3", "架空販売", G1, 600, 1000)
G4 = GroupCompany("G4", "架空物流", G3, 550, 1000)
G5 = GroupCompany("G5", "架空精機", G1, 300, 1000)
G6 = GroupCompany("G6", "架空工業", G5, 600, 1000)
GROUP = CompanyGroup((G1, G2, G3, G4, G5, G6))
U = MemberLiability.UNLIMITED
L = MemberLiability.LIMITED
```

<!-- replay: add practice/chapter16/test_company_group.py -->
```python
def test_持分会社の種類と社員の責任() -> None:
    general = MembershipCompanyKind.GENERAL
    limited = MembershipCompanyKind.LIMITED
    llc = MembershipCompanyKind.LLC
    assert member_violations(general, [U, U]) == []
    assert member_violations(limited, [U, L, L]) == []
    assert member_violations(llc, [L]) == []


def test_社員の責任の組み合わせが種類に合わなければ違反() -> None:
    assert member_violations(MembershipCompanyKind.LIMITED, [U, U]) == [
        Violation(
            "第 576 条", "合資会社の社員は無限責任と有限責任の社員でなければならない"
        )
    ]
    assert member_violations(MembershipCompanyKind.LLC, [L, U]) == [
        Violation("第 576 条", "合同会社の社員は有限責任の社員でなければならない")
    ]


def test_有限責任社員は未履行の出資の価額まで責任を負う() -> None:
    assert liability_cap(L, contribution=1_000_000, paid=600_000) == 400_000
    assert liability_cap(U, contribution=1_000_000, paid=600_000) is None
```

<!-- replay: run -->
```text
ImportError: cannot import name 'MemberLiability'
```

### Green: 社員の責任の組み合わせ

`import` の行を書き換え、末尾に足します。

<!-- replay: imports practice/chapter16/company_group.py -->
```python
from dataclasses import dataclass
from enum import Enum

from lib.chapter09.resolution import MAJORITY
from lib.chapter10.organ_design import Violation
```

<!-- replay: add practice/chapter16/company_group.py -->
```python
class MemberLiability(Enum):
    """社員の責任"""

    UNLIMITED = "無限責任"
    LIMITED = "有限責任"


class MembershipCompanyKind(Enum):
    """持分会社の種類"""

    GENERAL = ("合名会社", frozenset({MemberLiability.UNLIMITED}))
    LIMITED = ("合資会社", frozenset(MemberLiability))
    LLC = ("合同会社", frozenset({MemberLiability.LIMITED}))

    def __init__(self, label: str, liabilities: frozenset[MemberLiability]) -> None:
        self.label = label
        self.liabilities = liabilities  # 社員の責任の組み合わせ


def member_violations(
    kind: MembershipCompanyKind, members: list[MemberLiability]
) -> list[Violation]:
    """持分会社の種類と、社員の責任の組み合わせの違反。"""
    if not members:
        raise ValueError("社員が 1 人もいない")
    if set(members) != kind.liabilities:
        names = "と".join(r.value for r in MemberLiability if r in kind.liabilities)
        message = f"{kind.label}の社員は{names}の社員でなければならない"
        return [Violation("第 576 条", message)]
    return []


def liability_cap(
    liability: MemberLiability, contribution: int, paid: int
) -> int | None:
    """会社の債務を弁済する責任の上限（無限責任は上限がない）。"""
    if liability is MemberLiability.UNLIMITED:
        return None
    return contribution - paid
```

<!-- replay: run -->
```text
8 passed
```

- **種類が、許す責任の集合を持つ**: 合名会社は {無限責任}、合資会社は {無限責任, 有限責任}、合同会社は {有限責任} です。社員の責任の集合が、種類の集合と **ちょうど一致** すれば、規則を満たします。合資会社では、両方がそろっていることも、この一致で確かめられます
- **違反の文は、列挙型の定義の順に並べる**: 集合には順がないので、`MemberLiability` の定義の順に、種類が許す責任だけを取り出してつなぎます（第 12 章の欠けた事項と同じ考え方です）
- **無限責任の上限は `None`**: 0 などで代用すると、「上限 0 円」と区別できません

完成形のテストには、ここまでの 8 件に加えて、社員のいない持分会社と、表を使う 4 件のテストがあります。

## 16.5 データモデル

### 自分を指す外部キー

グループの会社を、1 つの表にします。親の会社は、同じ表の行です。

```python
GROUP_SCHEMA = """
CREATE TABLE group_company (  -- グループの会社
    id INTEGER PRIMARY KEY,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    parent_id INTEGER REFERENCES group_company (id) CHECK (parent_id <> id),
    votes_held INTEGER NOT NULL,
    total_votes INTEGER NOT NULL CHECK (total_votes >= 1),
    CHECK (votes_held BETWEEN 0 AND total_votes)
);
"""
```

- **`parent_id` は、同じ表の `id` を指す外部キー**: 頂点の会社は、親がないので `NULL` です。`NOT NULL` を付けません
- **`CHECK (parent_id <> id)`**: 自分を親にする行を防ぎます。ただし、2 つ以上の行で輪になる循環（G3 の親が G4、G4 の親が G3）は、1 行の `CHECK` では防げません。行をまたぐ規則なので、ドメインモデルと整合テストで確かめます（第 10 章の考え方）
- **議決権は、親が持つ数と全体の数で持つ**: 過半数の判定を、割り算なしで `votes_held * 2 > total_votes` と書けます

`data/group_company.csv` は、予想の表と同じ 6 行です。頂点の G1 架空技研は、`parent_id` が空です。

### WITH RECURSIVE で木をたどる

```python
def connect_group() -> sqlite3.Connection:
    """グループの会社の表を持つデータベースを作る。"""
    connection = sqlite3.connect(":memory:")
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript(GROUP_SCHEMA)
    return connection


def load_group_sample(connection: sqlite3.Connection) -> None:
    """共通データ（企業グループ）を入れる。"""
    load_csv(connection, "group_company", DATA_DIR / "group_company.csv")


SUBSIDIARIES = """
WITH RECURSIVE subsidiary (id, code, depth, path) AS (
    SELECT id, code, 1, '/' || :code || '/' || code || '/' FROM group_company
    WHERE parent_id = (SELECT id FROM group_company WHERE code = :code)
        AND votes_held * 2 > total_votes
    UNION ALL
    SELECT child.id, child.code, subsidiary.depth + 1,
        subsidiary.path || child.code || '/'
    FROM group_company AS child
    JOIN subsidiary ON child.parent_id = subsidiary.id
    WHERE child.votes_held * 2 > child.total_votes
        AND instr(subsidiary.path, '/' || child.code || '/') = 0  -- 循環で止める
)
SELECT code, depth FROM subsidiary ORDER BY depth, code
"""


def subsidiaries_in_table(
    connection: sqlite3.Connection, code: str
) -> list[tuple[str, int]]:
    """表から、子会社（子会社の子会社を含む）と、親からの深さを求める。"""
    return connection.execute(SUBSIDIARIES, {"code": code}).fetchall()
```

`WITH RECURSIVE` は、2 つの部分を `UNION ALL` でつないだ、名前付きの一時的な表（`subsidiary`）を作ります。

1. **最初の部分**: 頂点の会社の直接の子のうち、過半数を持たれている会社を、深さ 1 として選びます
2. **繰り返す部分**: すでに `subsidiary` に入った会社を親とする会社のうち、過半数を持たれている会社を、深さを 1 つ増やして足します。新しい行が足されなくなったら終わります。Python の `subsidiaries` が自分を呼ぶのと同じ形です。深さ（`depth`）は親から何代目かで、子会社の子会社の G4 架空物流は 2 です
3. **循環で止める**: たどった会社のコードを `path`（`/G1/G3/G4/`）に積み、すでに `path` にある会社は足しません。`CHECK` で防げない輪が表にあっても、繰り返しが終わります

### 頂点から読み込んで、値オブジェクトを作る

```python
FROM_ROOTS = """
WITH RECURSIVE tree (id, depth) AS (
    SELECT id, 0 FROM group_company WHERE parent_id IS NULL
    UNION ALL
    SELECT child.id, tree.depth + 1
    FROM group_company AS child JOIN tree ON child.parent_id = tree.id
)
SELECT group_company.id, code, name, parent_id, votes_held, total_votes
FROM tree JOIN group_company ON group_company.id = tree.id
ORDER BY tree.depth, group_company.id
"""


def load_group(connection: sqlite3.Connection) -> CompanyGroup:
    """表から、親を先に作りながら、企業グループを読み込む。"""
    built: dict[int, GroupCompany] = {}
    for key, code, name, parent_id, held, total in connection.execute(FROM_ROOTS):
        parent = None if parent_id is None else built[parent_id]
        built[key] = GroupCompany(code, name, parent, held, total)
    return CompanyGroup(tuple(built.values()))
```

- **親を先に作る**: 値オブジェクトは、親の値を渡して作るので、親が先に要ります。`WITH RECURSIVE` で頂点（親のない会社）から深さ順にたどり、その順に作ります
- **循環した行は、読み込まれない**: 輪になった会社は、どの頂点からもたどれないので、`FROM_ROOTS` の結果に現れません。読み込んだ会社の数が、表の行の数と一致することを、`test/data/` のテストで確かめています。数が合わなければ、表に循環があります

章全体のテストは次のとおりです。

```bash
uv run pytest test/chapter16
```

```text
14 passed
```

## 16.6 予想の答え合わせ

次の内容を `practice/chapter16/answer.py` に保存して、`uv run python -m practice.chapter16.answer` で実行します。

```python
from lib.chapter16.company_group import (
    GroupCompany,
    MemberLiability,
    MembershipCompanyKind,
    connect_group,
    liability_cap,
    load_group,
    load_group_sample,
    member_violations,
    subsidiaries_in_table,
)

connection = connect_group()
load_group_sample(connection)
group = load_group(connection)
print([company.code for company in group.subsidiaries("G1")])
print([company.code for company in group.companies if company.is_wholly_owned()])
print(subsidiaries_in_table(connection, "G1"))
half = GroupCompany("G3", "架空販売", group.find("G1"), 500, 1000)
print(half.is_controlled())
U = MemberLiability.UNLIMITED
L = MemberLiability.LIMITED
print(member_violations(MembershipCompanyKind.LIMITED, [L, L]))
print(member_violations(MembershipCompanyKind.LLC, [L, U]))
print(liability_cap(L, contribution=1_000_000, paid=600_000))
```

```text
['G2', 'G3', 'G4']
['G2']
[('G2', 1), ('G3', 1), ('G4', 2)]
False
[Violation(article='第 576 条', message='合資会社の社員は無限責任と有限責任の社員でなければならない')]
[Violation(article='第 576 条', message='合同会社の社員は有限責任の社員でなければならない')]
400000
```

- 1 つ目の問い: 子会社は G2 架空ソフト・G3 架空販売・G4 架空物流です（G4 は子会社の子会社）。完全子会社は G2 です
- 2 つ目の問い: このモデルでは、子会社ではありません。G5 架空精機が子会社でない（30%）ので、その先をたどりません。実際には、施行規則の「合わせて過半数」の判断や、支配の実態で変わることがあります
- 3 つ目の問い: 子会社ではありません。過半数は、半分を含みません
- 4 つ目の問い: どちらもできません。合資会社には無限責任社員が、合同会社は全員が有限責任社員でなければなりません
- 5 つ目の問い: 40 万円です。出資の価額 100 万円のうち、まだ履行していない額です

クラス図・オブジェクト図・ER 図は、完成した実装・値・スキーマから生成したものです。オブジェクト図には、架空技研から子会社をたどれる会社と、G5 架空精機を載せています。

<!-- diagram: ch16-company-group -->
```plantuml
@startuml
title 企業グループ（第 16 章）
hide empty members
class "CompanyGroup「企業グループ」" as CompanyGroup {
  + find(code: str): GroupCompany
  + subsidiaries(code: str): list[GroupCompany]
}
class "GroupCompany「グループの会社」" as GroupCompany {
  + code: str
  + name: str
  + votes_held: int
  + total_votes: int
  + is_controlled(): bool
  + is_wholly_owned(): bool
}
CompanyGroup --> "*" GroupCompany : companies
GroupCompany --> "0..1" GroupCompany : parent
@enduml
```

<!-- diagram: ch16-kaku-group -->
```plantuml
@startuml
title 架空技研の企業グループ（第 16 章）
object ":CompanyGroup「企業グループ」" as o1 {
}
object ":GroupCompany「グループの会社」" as o2 {
  code = 'G1'
  name = '架空技研'
  parent = None
  votes_held = 0
  total_votes = 1
}
object ":GroupCompany「グループの会社」" as o3 {
  code = 'G2'
  name = '架空ソフト'
  votes_held = 1000
  total_votes = 1000
}
object ":GroupCompany「グループの会社」" as o4 {
  code = 'G3'
  name = '架空販売'
  votes_held = 600
  total_votes = 1000
}
object ":GroupCompany「グループの会社」" as o5 {
  code = 'G4'
  name = '架空物流'
  votes_held = 550
  total_votes = 1000
}
object ":GroupCompany「グループの会社」" as o6 {
  code = 'G5'
  name = '架空精機'
  votes_held = 300
  total_votes = 1000
}
o1 --> o2 : companies
o1 --> o3 : companies
o1 --> o4 : companies
o1 --> o5 : companies
o1 --> o6 : companies
o3 --> o2 : parent
o4 --> o2 : parent
o5 --> o4 : parent
o6 --> o2 : parent
@enduml
```

<!-- diagram: ch16-group-table -->
```plantuml
@startuml
title グループの会社の表（第 16 章）
hide circle
entity "group_company「グループの会社」" as group_company {
  * id : INTEGER <<PK>>
  --
  * code : TEXT
  * name : TEXT
  parent_id : INTEGER <<FK>>
  * votes_held : INTEGER
  * total_votes : INTEGER
}
group_company |o--o{ group_company : parent_id
@enduml
```

見比べる観点です。

- **クラス図の矢印が、自分に戻る**: `GroupCompany` から `GroupCompany` への `parent` の関連で、多重度は `0..1` です。頂点の会社は、親を持ちません
- **オブジェクト図では、木になる**: 同じクラスの 5 つのオブジェクトが、`parent` の矢印で G1 架空技研に向かって集まります。クラス図の 1 本の矢印が、オブジェクト図では何本もの矢印になります。G4 架空物流の矢印は、G1 ではなく G3 架空販売を指します
- **ER 図の線も、自分に戻る**: `group_company` から `group_company` への線で、親の側が `|o`（0 か 1）です。クラス図の `0..1` と同じことを表しています

## 16.7 規則で言うと

1. **同じ種類のもの同士の関係は、自分を指す関連（外部キー）にする。** 子が親を 1 つ指す向きにすると、表と値オブジェクトの向きがそろう
2. **木をたどるときは、再帰で書く。** Python では自分を呼ぶ関数、SQL では `WITH RECURSIVE` にする。止まる条件（子がない、条件を満たさない）を確かめる
3. **自己参照の表には、循環を防ぐ仕組みを別に用意する。** 1 行の `CHECK` は自分を指す行だけを防ぐ。輪は、頂点からたどれるかで確かめる

| 混同しやすい点 | モデルの違い |
| :--- | :--- |
| 子会社と完全子会社 | 議決権の割合の基準の違いです。子会社は過半数（半分を含まない）、完全子会社は全部です |
| 子会社と関連会社 | 子会社は会社法の定義（支配）、関連会社は会計の考え方（重要な影響）です。この章のモデルで G5 架空精機（30%）は、子会社ではありません |
| 合名会社・合資会社・合同会社 | 社員の責任の集合の違いです。{無限}、{無限, 有限}、{有限} です |
| 有限責任社員と株主 | どちらも出資の範囲の責任ですが、有限責任社員は、まだ履行していない出資の額まで、会社の債権者に直接責任を負います。株主は、払込みが済んでいるので、債権者に責任を負いません |
| 合同会社と LLP | どちらも全員が有限責任ですが、合同会社は法人格があり、LLP はありません |

**このモデルが成り立たない場面**: 親会社と子会社を合わせて過半数を持つ場合（施行規則 第 3 条）、議決権の過半数を持たなくても経営を支配している場合、会社以外の法人（子会社等・親会社等）は扱いません。1 つの会社に親が 2 つ以上ある場合（複数の会社が株式を持ち合う形）も扱いません。持分会社の業務の執行、持分の譲渡、退社と持分の払戻し、組織変更も扱いません。

## 16.8 練習問題

| 種類 | 問題 |
| :--- | :--- |
| 想起 | 本文を閉じて、`SUBSIDIARIES` の `WITH RECURSIVE` の 2 つの部分を書いてください |
| 生成 | 企業グループから、ある会社の親会社をたどって、頂点の会社までの並びを返すメソッドを考えます。`GroupCompany` を受け取り、自分から頂点までの記号の並びを返す関数 `path_to_top(company: GroupCompany) -> list[str]` を、テストから書いてください |
| 交互 | 第 15 章の株式交換で、架空技研が G3 架空販売の残りの株式（40%）を取得すると、このモデルのどの値が変わりますか。完全子会社はどれになりますか |
| 図 | 合資会社と、その社員 3 人（無限責任 1 人、有限責任 2 人）を、オブジェクト図に描いてください |

??? note "解答（先に自分で取り組んでから、開いてください）"

    **想起**: 16.5 節の 2 つの部分（最初の部分と、繰り返す部分）と見比べてください。繰り返す部分で、`subsidiary` と結合しているかを確かめます。

    **生成**:

    ```python
    from lib.chapter16.company_group import GroupCompany


    def path_to_top(company: GroupCompany) -> list[str]:
        if company.parent is None:
            return [company.code]
        return [company.code, *path_to_top(company.parent)]


    def test_頂点までの記号の並び() -> None:
        top = GroupCompany("G1", "架空技研")
        sales = GroupCompany("G3", "架空販売", top, 600, 1000)
        logistics = GroupCompany("G4", "架空物流", sales, 550, 1000)
        assert path_to_top(logistics) == ["G4", "G3", "G1"]
        assert path_to_top(top) == ["G1"]
    ```

    **交互**: G3 架空販売の `votes_held` が 600 から 1,000 に変わり、完全子会社は G2 と G3 になります。

    **図**:

    <!-- diagram: manual -->
    ```plantuml
    @startuml
    object ":合資会社" as company
    object "社員 1" as m1 {
      liability = UNLIMITED「無限責任」
    }
    object "社員 2" as m2 {
      liability = LIMITED「有限責任」
    }
    object "社員 3" as m3 {
      liability = LIMITED「有限責任」
    }
    company --> m1
    company --> m2
    company --> m3
    @enduml
    ```

## 16.9 到達チェック（第 3 部）

第 12〜16 章で学んだことを、**本文を見ずに、白紙に書き出して** 確かめます。書き終えてから、カッコの中の節と見比べてください。

| # | 白紙に書き出すこと | 見比べる節 |
| :--- | :--- | :--- |
| 1 | **図を描く**: 発起設立の手続きの状態機械図（検査役の調査の寄り道を含む） | 12.6 の答え合わせ |
| 2 | 種類株式と内容の多対多を、関連クラスと中間の表にする手順を 3 行で説明する | 13.4、13.5 |
| 3 | 純資産額や分配可能額を、表の列に持たない理由 | 14.5 |
| 4 | 事業再編の 5 つの手法の違いを、承継の方式と債権者の異議で説明する | 15.3 |
| 5 | **図を描く**: グループの会社の表（自分を指す外部キー）の ER 図と、子会社をたどる `WITH RECURSIVE` | 16.5 |
| 6 | 設立の前提の検査（例外）と、配当の規則の検査（違反の一覧）を使い分けた理由 | 12.4、14.4 |

## 16.10 振り返り・まとめ

- 予想の 2 で、G6 架空工業を子会社に含めましたか。再帰では、止まる条件（過半数を満たさない会社の先はたどらない）が答えを決めます
- 予想の 4 は、種類が許す責任の集合と社員の責任の集合の一致で答えられました

この章では、次のことをしました。

- 親会社と子会社を、自分を指す関連（`parent`）と再帰の関数にした
- 同じ関係を、自分を指す外部キーの表と `WITH RECURSIVE` の問い合わせにし、頂点から深さ順に値オブジェクトを作った
- 持分会社の種類と社員の責任を、責任の集合の一致で確かめた

第 4 部（第 17 章）からは、**契約** を扱います。最初は、契約の成立から、無効・取消し・解除までを、状態機械の出来事とガードで表します。
