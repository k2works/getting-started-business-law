---
type: Article
title: "第 13 章: 多対多と関連クラスで種類株式と資金調達を表す"
description: "種類株式（9 つの内容の組み合わせ）、発行可能株式総数、募集株式・新株予約権の募集事項を決める機関、社債と新株予約権付社債を題材に、多対多の関連を関連クラスと中間の表にし、JOIN をつないで読み込む。"
tags: [article,business-law-programming,python]
status: draft
generated: { by: claude-code, at: 2026-12-06T00:00:00Z }
---

# 第 13 章: 多対多と関連クラスで種類株式と資金調達を表す

## 13.1 この章の地図

会社は、株式や社債を発行してお金を集めます。株式には **種類** を設けられます。配当を先にもらえる代わりに議決権のない株式や、会社に買い取りを求められる株式などです。1 つの種類株式は、いくつもの **内容**（配当・議決権・取得請求権など）を組み合わせて持ちます。1 つの内容（たとえば議決権の制限）も、いくつもの種類株式で使われます。

この章では、この「種類と内容の組み合わせ」を **多対多の関連** として扱い、組み合わせそのものが持つ情報（どう優先するか、などの定め）を **関連クラス** にします。表では、**中間の表** にし、`JOIN` をつないで読み込みます。

| 項目 | 内容 |
| :--- | :--- |
| 経営法務の題材 | 種類株式（9 つの内容）、役員の選任権の株式を発行できない会社、発行可能株式総数の上限、募集株式・新株予約権の募集事項を決める機関（有利発行）、社債・新株予約権付社債と社債管理者 |
| 新しく使う Python | `JOIN` の連鎖と `LEFT JOIN`（SQL）、`dict.setdefault` |
| 新しく使うモデリング | 多対多の関連、関連クラス、中間の表（2 つの列の複合主キー） |
| 完成形 | 列挙型 `ShareFeature`「種類株式の内容」、値オブジェクト `ShareClassTerm`「種類株式の内容の定め」・`ShareClass`「株式の種類」、`class_violations`・`issuing_body`・`authorized_shares_violations`、表 `share_class`・`share_class_feature` と `share_classes_of` |
| ファイル | 実装: `lib/chapter13/share_classes.py`／共通データ: `data/share_class.csv`・`data/share_class_feature.csv`／テスト: `test/chapter13/`（自分で書くときは `practice/chapter13/`） |
| 前提 | 第 8 章（表と外部キー）、第 9 章（決議）、第 10 章（機関と違反の一覧） |

### 用語とコードの対応

| 経営法務の言葉 | 意味 | コードの名前 |
| :--- | :--- | :--- |
| 種類株式 | 内容の異なる 2 つ以上の種類の株式（第 108 条） | `ShareClass` |
| 種類株式の内容 | 剰余金の配当・議決権など、異なる定めを置ける 9 つの事項 | `ShareFeature` |
| 内容の定め | ある種類について、ある事項をどう定めたか（「1 株につき年 50 円を先に配当」など） | `ShareClassTerm` |
| 発行可能株式総数 | 会社が発行できる株式の数の上限（第 12 章） | `authorized_shares_violations` |
| 募集事項 | 募集する株式の数・払込金額などの事項 | `issuing_body` |
| 有利発行 | 引き受ける人に特に有利な払込金額で募集すること | `favorable` |
| 社債 | 会社が発行する、金銭の債務（返す約束） | — |
| 新株予約権 | 会社に株式の交付を求められる権利 | — |

## 13.2 予想する

架空技研は、普通株式のほかに、A 種優先株式の定款の定めを置いています。A 種優先株式は、(1) 普通株式に先立って 1 株につき年 50 円を配当する、(2) 株主総会のすべての事項に議決権がない、(3) 株主は、1 株につき普通株式 1 株と引き換えに取得を請求できる、の 3 つの定めを持ちます。

1. A 種優先株式は、9 つの内容のうち、どれをいくつ使っていますか。議決権の制限は、ほかの種類株式でも使えますか
2. 種類株主総会で取締役を選べる株式（役員の選任権の株式）を、架空技研（公開会社ではない）は発行できますか。公開会社ならどうですか
3. 新しく株式を募集するとき、募集事項を決めるのはどの機関ですか。(a) 架空技研、(b) 公開会社で、払込金額がふつうのとき、(c) 公開会社で、特に有利な払込金額のとき
4. 発行済株式が 100,000 株の公開会社が、定款を変えて発行可能株式総数を 450,000 株にできますか。400,000 株ならどうですか
5. **図を描く**: 株式の種類と、種類株式の内容と、内容の定めの 3 つの表の ER 図を描いてください。内容の定めは、どの種類の、どの内容かと、定めの文を持ちます

図の枠の例です。

<!-- diagram: manual -->
```plantuml
@startuml
hide circle
entity "?「株式の種類」" as share_class {
  * id : INTEGER <<PK>>
  --
  * name : TEXT
}
entity "?「種類株式の内容の定め」" as term {
  ?
}
share_class ||--o{ term : ?
@enduml
```

## 13.3 種類株式と資金調達

### 種類株式の 9 つの内容

会社は、次の 9 つの事項について、内容の異なる 2 つ以上の種類の株式を発行できます（第 108 条 第 1 項。2026 年 12 月 6 日に、会社法の条文で確かめました。以下同じ）。

| 号 | 事項 | よくある使い方 | コードの名前 |
| :--- | :--- | :--- | :--- |
| 1 | 剰余金の配当 | 配当を先に受ける優先株式 | `DIVIDEND` |
| 2 | 残余財産の分配 | 解散したときの分配を先に受ける | `RESIDUAL` |
| 3 | 株主総会で議決権を行使できる事項 | 議決権のない株式 | `VOTING` |
| 4 | 譲渡による取得に会社の承認が要ること | 一部の種類だけの譲渡制限 | `TRANSFER` |
| 5 | 株主が会社に取得を請求できること | 取得請求権付株式 | `PUT` |
| 6 | 一定の事由で会社が取得できること | 取得条項付株式 | `CALL` |
| 7 | 株主総会の決議で会社がその種類の全部を取得すること | 全部取得条項付種類株式 | `WHOLESALE_CALL` |
| 8 | 株主総会などの決議に、その種類の種類株主総会の決議も要ること | 拒否権付株式（黄金株） | `VETO` |
| 9 | その種類の種類株主総会で取締役・監査役を選ぶこと | 役員の選任権の株式 | `ELECTION` |

- **9 つの内容は組み合わせられる**: 1 つの種類株式が、配当の優先と議決権の制限と取得請求権を同時に持てます。1 つの内容も、いくつもの種類株式で使えます。種類と内容は **多対多** です
- 種類株式を発行するには、内容と、**発行可能種類株式総数** を定款で定めます（第 108 条 第 2 項）
- **公開会社と指名委員会等設置会社は、9 号の株式（役員の選任権）を発行できません**（第 108 条 第 1 項 ただし書）。株主総会で役員を選ぶ仕組みを、一部の株主だけで迂回できてしまうからです

### 発行可能株式総数の上限

定款を変えて発行可能株式総数を増やすとき、公開会社は、**発行済株式の総数の 4 倍** を超えられません（第 113 条 第 3 項）。取締役会の決議だけで株式を出せる公開会社で、既存の株主の持分が際限なく薄まるのを防ぐためです。公開会社でない会社には、この上限がありません。どの会社でも、発行済株式の総数を下回る数には減らせません（同条 第 2 項）。

### 募集事項を決める機関

| 会社 | 払込金額 | 募集事項を決める機関 | 条文 |
| :--- | :--- | :--- | :--- |
| 公開会社でない | どれでも | 株主総会（特別決議） | 第 199 条 第 2 項、第 309 条 第 2 項 第 5 号 |
| 公開会社 | ふつう | 取締役会 | 第 201 条 第 1 項 |
| 公開会社 | 特に有利（有利発行） | 株主総会（特別決議）。取締役が理由を説明する | 第 199 条 第 2 項・第 3 項 |

新株予約権の募集も、同じ形です（第 238 条 第 2 項・第 3 項、第 240 条 第 1 項）。この章では、株式と新株予約権に、同じ関数 `issuing_body` を使います。

- 公開会社でない会社は、株主総会の特別決議で、募集事項の決定を取締役（取締役会）に委ねることもできます（第 200 条）。この章のモデルでは扱いません
- 第 201 条 第 1 項は、公開会社では第 199 条 第 2 項の「株主総会」を「取締役会」と読み替える、という形の条文です。新株予約権の第 240 条 第 1 項も同じ形です

### 社債と新株予約権付社債

| 資金調達 | 会社から見ると | 返す義務 | 経営への参加 |
| :--- | :--- | :--- | :--- |
| 株式 | 純資産 | ない | 議決権を持つ（種類によっては持たない） |
| 社債 | 負債 | ある（償還） | 持たない |
| 新株予約権 | 純資産（行使されれば株式） | ない | 行使するまで持たない |
| 新株予約権付社債 | 負債と新株予約権の組 | ある | 行使すれば株式になる |

- 社債を発行する会社は、原則として、**社債管理者** を定めて、社債の管理を委託します。各社債の金額が 1 億円以上の場合などは、要りません（第 702 条）
- 新株予約権付社債は、社債と新株予約権を分けて譲り渡せない、1 つの組です。クラス図では、社債が新株予約権を持つ関連（コンポジション）になります（練習問題）

## 13.4 ドメインモデル

### Red: 種類株式のテストを書く

`practice/chapter13/test_share_classes.py` に書きます。

<!-- replay: set practice/chapter13/test_share_classes.py -->
```python
import pytest

from lib.chapter10.organ_design import Violation
from practice.chapter13.share_classes import (
    ShareClass,
    ShareClassTerm,
    ShareFeature,
    class_violations,
)

F = ShareFeature
PREFERRED = ShareClass(
    "A種優先株式",
    (
        ShareClassTerm(F.DIVIDEND, "1 株につき年 50 円を先に配当"),
        ShareClassTerm(F.VOTING, "議決権なし"),
    ),
)
ELECTION = ShareClass("B種株式", (ShareClassTerm(F.ELECTION, "取締役 1 人"),))


def test_種類株式の内容は9つ() -> None:
    assert len(ShareFeature) == 9


def test_株式の種類は内容の定めを複数持つ() -> None:
    assert PREFERRED.features == {F.DIVIDEND, F.VOTING}
    assert ShareClass("普通株式").features == frozenset()


def test_同じ内容を2つ定めることはできない() -> None:
    with pytest.raises(ValueError, match="同じ内容の定めが 2 つある"):
        ShareClass("C種", (ShareClassTerm(F.PUT, "a"), ShareClassTerm(F.PUT, "b")))


def test_公開会社でなければ役員の選任権の株式を発行できる() -> None:
    assert class_violations(ELECTION, public=False) == []
    assert class_violations(PREFERRED, public=True) == []


def test_公開会社と指名委員会等設置会社は役員の選任権の株式を発行できない() -> None:
    message = "公開会社と指名委員会等設置会社は役員の選任権の株式を発行できない"
    expected = [Violation("第 108 条 第 1 項", message)]
    assert class_violations(ELECTION, public=True) == expected
    assert class_violations(ELECTION, False, nominating_committees=True) == expected
```

<!-- replay: run -->
```text
ModuleNotFoundError
```

### Green: 種類と内容を、内容の定めでつなぐ

<!-- replay: set practice/chapter13/share_classes.py -->
```python
from dataclasses import dataclass
from enum import Enum

from lib.chapter10.organ_design import Violation


class ShareFeature(Enum):
    """種類株式の内容"""

    DIVIDEND = "剰余金の配当"
    RESIDUAL = "残余財産の分配"
    VOTING = "議決権の制限"
    TRANSFER = "譲渡制限"
    PUT = "取得請求権"
    CALL = "取得条項"
    WHOLESALE_CALL = "全部取得条項"
    VETO = "拒否権"
    ELECTION = "役員の選任権"


@dataclass(frozen=True)
class ShareClassTerm:
    """種類株式の内容の定め"""

    feature: ShareFeature
    detail: str


@dataclass(frozen=True)
class ShareClass:
    """株式の種類"""

    name: str
    terms: tuple[ShareClassTerm, ...] = ()

    def __post_init__(self) -> None:
        features = [term.feature for term in self.terms]
        if len(features) != len(set(features)):
            raise ValueError(f"{self.name}に同じ内容の定めが 2 つある")

    @property
    def features(self) -> frozenset[ShareFeature]:
        return frozenset(term.feature for term in self.terms)


def class_violations(
    share_class: ShareClass, public: bool, nominating_committees: bool = False
) -> list[Violation]:
    """種類株式を発行できない定めの違反。"""
    if ShareFeature.ELECTION in share_class.features and (
        public or nominating_committees
    ):
        message = "公開会社と指名委員会等設置会社は役員の選任権の株式を発行できない"
        return [Violation("第 108 条 第 1 項", message)]
    return []
```

<!-- replay: run -->
```text
5 passed
```

- **多対多を、関連クラスで分ける**: `ShareClass` が `ShareFeature` を直接持つと、「どう定めたか」（年 50 円を先に配当、など）を置く場所がありません。組み合わせ 1 つを `ShareClassTerm` にし、種類は定めの並びを持ちます。定めが、内容を 1 つ指します
- **`features` は導出属性**: 定めの並びから、内容の集合を作ります。図では `/ features` になります。持っている内容を調べるときは、これを使います
- **同じ内容は 2 回定められない**: 種類株式 1 つに、配当の定めが 2 つあると、どちらに従えばよいか分かりません。`__post_init__` で、並びの長さと集合の大きさを比べて、重なりを見つけます。表では、2 つの列の主キーが同じことを守ります（13.5 節）
- **`class_violations` は、第 10 章の違反の一覧を返す**: 発行できない種類株式は、作れないのではなく、会社の分類との組み合わせで違反になります。同じ種類株式が、公開会社でなければ問題ないからです

### Red: 発行の機関と上限のテストを書く

`import` の行を書き換えて、テストを足します。

<!-- replay: imports practice/chapter13/test_share_classes.py -->
```python
import pytest

from lib.chapter10.organ_design import Organ, Violation
from practice.chapter13.share_classes import (
    ShareClass,
    ShareClassTerm,
    ShareFeature,
    authorized_shares_violations,
    class_violations,
    issuing_body,
)
```

<!-- replay: add practice/chapter13/test_share_classes.py -->
```python
def test_公開会社は有利発行でなければ取締役会が募集事項を決める() -> None:
    assert issuing_body(public=True, favorable=False) is Organ.BOARD
    assert issuing_body(public=True, favorable=True) is Organ.SHAREHOLDERS_MEETING


def test_公開会社でなければ株主総会が募集事項を決める() -> None:
    assert issuing_body(public=False, favorable=False) is Organ.SHAREHOLDERS_MEETING
    assert issuing_body(public=False, favorable=True) is Organ.SHAREHOLDERS_MEETING


def test_公開会社の発行可能株式総数は発行済株式の4倍まで() -> None:
    assert authorized_shares_violations(400_000, 100_000, public=True) == []
    assert authorized_shares_violations(400_001, 100_000, public=True) == [
        Violation("第 113 条 第 3 項", "発行済株式の総数の 4 倍を超える")
    ]
```

<!-- replay: run -->
```text
ImportError: cannot import name 'authorized_shares_violations'
```

### Green: 決める機関と上限

`import` の行を書き換え、末尾に足します。

<!-- replay: imports practice/chapter13/share_classes.py -->
```python
from dataclasses import dataclass
from enum import Enum

from lib.chapter10.organ_design import Organ, Violation
```

<!-- replay: add practice/chapter13/share_classes.py -->
```python
AUTHORIZED_MULTIPLE = 4


def issuing_body(public: bool, favorable: bool) -> Organ:
    """募集株式・募集新株予約権の募集事項を決める機関。"""
    if public and not favorable:
        return Organ.BOARD
    return Organ.SHAREHOLDERS_MEETING


def authorized_shares_violations(
    authorized: int, issued: int, public: bool
) -> list[Violation]:
    """定款を変えた後の発行可能株式総数の違反。"""
    if authorized < issued:
        return [Violation("第 113 条 第 2 項", "発行済株式の総数を下回る")]
    if public and authorized > issued * AUTHORIZED_MULTIPLE:
        return [Violation("第 113 条 第 3 項", "発行済株式の総数の 4 倍を超える")]
    return []
```

<!-- replay: run -->
```text
8 passed
```

- **機関は、第 10 章の `Organ` を返す**: 新しい列挙型を作らず、機関設計の章で決めた値を使います。株主総会での決議の種類（特別決議）は、第 9 章の `RESOLUTION_FOR` に足せば表せます（練習問題）
- **ガードの順は、狭い条件から**: 「公開会社で、有利発行でない」ときだけ取締役会で、ほかはすべて株主総会です。例外的な 1 つを先に書くと、残りを 1 行で書けます
- **上限の検査は、下限の検査の後**: 発行済株式の総数を下回る数は、公開会社かどうかに関わらず違反です。4 倍の上限は、公開会社だけの規則です

完成形のテストには、ここまでの 8 件に加えて、公開会社でない会社に 4 倍の上限がないこと、発行済株式の総数を下回れないことのテストがあります。

## 13.5 データモデル

### 中間の表

種類と内容の多対多を、表にします。第 8 章の表のスキーマに、株式の種類と、内容の定めの表を足します。

```python
SHARE_CLASS_SCHEMA = """
CREATE TABLE share_class (  -- 株式の種類
    id INTEGER PRIMARY KEY,
    company_id INTEGER NOT NULL REFERENCES company (id),
    name TEXT NOT NULL,
    UNIQUE (company_id, name)
);
CREATE TABLE share_class_feature (  -- 種類株式の内容の定め
    share_class_id INTEGER NOT NULL REFERENCES share_class (id),
    feature TEXT NOT NULL CHECK (feature IN (
        '剰余金の配当', '残余財産の分配', '議決権の制限', '譲渡制限', '取得請求権',
        '取得条項', '全部取得条項', '拒否権', '役員の選任権'
    )),
    detail TEXT NOT NULL,
    PRIMARY KEY (share_class_id, feature)
);
"""
```

- **中間の表 `share_class_feature`**: 株式の種類（外部キー）と内容（9 つの値のどれか）の組が、主キーです。同じ組の行は 2 つ入れられません。ドメインモデルの `__post_init__` の検査と、同じ規則です
- **内容の表は作らない**: 9 つの内容は、法律が決めた値で、会社ごとに増えません。表にせず、`CHECK (feature IN (...))` で値を限ります。会社が自由に増やせる値なら、表にして外部キーで指します
- **定めの文（`detail`）は、関連クラスの属性**: 種類にも内容にも属さず、組み合わせに属する値です。中間の表の列になります
- **株式の種類は、会社ごとに名前が重ならない**: `UNIQUE (company_id, name)` で、同じ会社に「A 種優先株式」が 2 つできるのを防ぎます

`data/share_class_feature.csv` は、次のとおりです。普通株式には、定めがありません。

```text
share_class_id,feature,detail
2,剰余金の配当,普通株式に先立ち 1 株につき年 50 円
2,議決権の制限,株主総会のすべての事項に議決権がない
2,取得請求権,株主は 1 株につき普通株式 1 株と引き換えに取得を請求できる
```

### JOIN をつないで読み込む

```python
def connect_share_classes() -> sqlite3.Connection:
    """第 8 章の表に、株式の種類と内容の定めの表を足したデータベースを作る。"""
    connection = sqlite3.connect(":memory:")
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript(SCHEMA + SHARE_CLASS_SCHEMA)
    return connection


def load_share_class_sample(connection: sqlite3.Connection) -> None:
    """共通データ（第 8 章の表と、株式の種類・内容の定め）を入れる。"""
    load_sample(connection)
    for table in ["share_class", "share_class_feature"]:
        load_csv(connection, table, DATA_DIR / f"{table}.csv")


FIND_SHARE_CLASSES = """
SELECT share_class.name, share_class_feature.feature, share_class_feature.detail
FROM company
JOIN share_class ON share_class.company_id = company.id
LEFT JOIN share_class_feature
    ON share_class_feature.share_class_id = share_class.id
WHERE company.name = :company
ORDER BY share_class.id, share_class_feature.rowid
"""


def share_classes_of(connection: sqlite3.Connection, company: str) -> list[ShareClass]:
    """会社の株式の種類を、内容の定めとともに読み込む。"""
    terms: dict[str, list[ShareClassTerm]] = {}
    for name, feature, detail in connection.execute(
        FIND_SHARE_CLASSES, {"company": company}
    ):
        terms.setdefault(name, [])
        if feature is not None:
            terms[name].append(ShareClassTerm(ShareFeature(feature), detail))
    return [ShareClass(name, tuple(found)) for name, found in terms.items()]
```

- **`JOIN` の連鎖**: 会社 → 株式の種類 → 内容の定め、と外部キーを 2 回たどります。`WHERE` で会社を名前で選べるのは、会社の表まで結合しているからです
- **`LEFT JOIN`**: 内容の定めがない種類（普通株式）も、1 行として残します。定めの列は `NULL` になります。ふつうの `JOIN` だと、普通株式の行が消えます
- **行を、種類ごとにまとめ直す**: 結合の結果は、定め 1 つにつき 1 行です。`dict.setdefault(キー, [])` は、キーがなければ空の並びを入れてから、その並びを返します。種類の名前ごとに、定めを集めます
- **並び順は `rowid`**: SQLite の表は、行を入れた順の番号 `rowid` を持ちます。CSV の順（定款に書いた順）に、定めを並べます

章全体のテストは次のとおりです。

```bash
uv run pytest test/chapter13
```

```text
14 passed
```

## 13.6 予想の答え合わせ

次の内容を `practice/chapter13/answer.py` に保存して、`uv run python -m practice.chapter13.answer` で実行します。

```python
from lib.chapter13.share_classes import (
    ShareClass,
    ShareClassTerm,
    ShareFeature,
    authorized_shares_violations,
    class_violations,
    connect_share_classes,
    issuing_body,
    load_share_class_sample,
    share_classes_of,
)

connection = connect_share_classes()
load_share_class_sample(connection)
for share_class in share_classes_of(connection, "架空技研"):
    print(share_class.name, [term.feature.value for term in share_class.terms])
election = ShareClass("B種株式", (ShareClassTerm(ShareFeature.ELECTION, "取締役 1 人"),))
print(class_violations(election, public=False), class_violations(election, public=True))
print(
    issuing_body(public=False, favorable=False).value,
    issuing_body(public=True, favorable=False).value,
    issuing_body(public=True, favorable=True).value,
)
print(authorized_shares_violations(450_000, 100_000, public=True))
print(authorized_shares_violations(400_000, 100_000, public=True))
```

```text
普通株式 []
A種優先株式 ['剰余金の配当', '議決権の制限', '取得請求権']
[] [Violation(article='第 108 条 第 1 項', message='公開会社と指名委員会等設置会社は役員の選任権の株式を発行できない')]
株主総会 取締役会 株主総会
[Violation(article='第 113 条 第 3 項', message='発行済株式の総数の 4 倍を超える')]
[]
```

- 1 つ目の問い: 剰余金の配当（1 号）・議決権の制限（3 号）・取得請求権（5 号）の 3 つです。内容は種類に属するものではないので、議決権の制限は、ほかの種類株式でも使えます
- 2 つ目の問い: 架空技研は、公開会社でないので発行できます。公開会社は発行できません
- 3 つ目の問い: (a) 株主総会、(b) 取締役会、(c) 株主総会です
- 4 つ目の問い: 450,000 株は 4 倍（400,000 株）を超えるので、できません。400,000 株はちょうど 4 倍で、できます

クラス図と ER 図は、完成した実装とスキーマから生成したものです。

<!-- diagram: ch13-share-classes -->
```plantuml
@startuml
title 種類株式（第 13 章）
hide empty members
class "ShareClass「株式の種類」" as ShareClass {
  + name: str
}
class "ShareClassTerm「種類株式の内容の定め」" as ShareClassTerm {
  + detail: str
}
enum "ShareFeature「種類株式の内容」" as ShareFeature {
  DIVIDEND「剰余金の配当」
  RESIDUAL「残余財産の分配」
  VOTING「議決権の制限」
  TRANSFER「譲渡制限」
  PUT「取得請求権」
  CALL「取得条項」
  WHOLESALE_CALL「全部取得条項」
  VETO「拒否権」
  ELECTION「役員の選任権」
}
ShareClass --> "*" ShareClassTerm : terms
ShareClass --> "*" ShareFeature : / features
ShareClassTerm --> "1" ShareFeature : feature
@enduml
```

<!-- diagram: ch13-share-class-tables -->
```plantuml
@startuml
title 株式の種類の表（第 13 章）
hide circle
entity "company「株式会社」" as company {
  * id : INTEGER <<PK>>
  --
  * name : TEXT
  * issued_shares : INTEGER
  * share_unit : INTEGER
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
company ||--o{ share_class : company_id
share_class ||--o{ share_class_feature : share_class_id
@enduml
```

見比べる観点です。

- **クラス図では、種類から内容へ 2 本の道がある**: 定めを通る道（`terms` → `feature`）と、導出属性の道（`/ features`）です。導出属性は、定めから計算するので、どちらをたどっても同じ内容に着きます
- **ER 図には、内容の表がない**: 内容は、中間の表の 1 つの列（`CHECK` で 9 つに限る）です。クラス図の列挙型は、ER 図では列の値の制約になります
- **中間の表の主キーは 2 つの列**: `share_class_id` と `feature` の両方に `<<PK>>` が付きます。片方だけでは、同じ種類に同じ内容を 2 回定めることを防げません

## 13.7 規則で言うと

1. **多対多の関連は、組み合わせ 1 つを関連クラスにする。** 組み合わせに属する値（定めの文）を、関連クラスの属性にする
2. **関連クラスは、表では中間の表になる。** 2 つの外部キー（または列挙の値）の組を主キーにする
3. **法律が決めた少数の値は、表にせず `CHECK` で限る。** 利用者が増やせる値は、表にして外部キーで指す

| 混同しやすい点 | モデルの違い |
| :--- | :--- |
| 種類株式と内容 | 種類は会社が定款で作るもの（会社ごとに違う）、内容は法律が決めた 9 つの事項です。種類が内容を、定めを通して複数持ちます |
| 議決権制限株式と拒否権付株式 | 議決権の制限（3 号）は、株主総会での議決権を減らす定め、拒否権（8 号）は、株主総会の決議に加えて種類株主総会の決議を要する定めです。同じ「議決」に関わっても、別の内容です |
| 取得請求権付株式と取得条項付株式 | 取得を言い出すのが株主（5 号）か、会社（6 号）かの違いです |
| 公開会社の募集と有利発行 | 決める機関の違いです。公開会社でも、有利発行は株主総会の特別決議です |
| 株式と社債 | 純資産と負債の違いです。社債には返す義務があり、議決権がありません |

**このモデルが成り立たない場面**: 発行可能種類株式総数、種類株主総会の決議の要否、譲渡制限株式の募集での種類株主総会（第 199 条 第 4 項）、募集事項の決定の委任（第 200 条）、払込金額が特に有利かどうかの判断は扱いません。単元株式数、株式の分割・併合、自己株式の取得の手続きも扱いません（決議の種類は、第 9 章の表で足せます）。社債管理者が要らない場面のうち、1 億円以上のほかの場面（社債の総額と数による場面）は扱いません。

## 13.8 練習問題

| 種類 | 問題 |
| :--- | :--- |
| 想起 | 本文を閉じて、`SHARE_CLASS_SCHEMA` の中間の表の主キーを書いてください |
| 生成 | 株式の種類の並びから、ある内容を持つ種類の名前を返す関数 `classes_with(classes: list[ShareClass], feature: ShareFeature) -> list[str]` を、テストから書いてください |
| 交互 | 第 9 章の `Matter`「決議事項」に、募集株式の発行（公開会社でない会社）を足すと、`RESOLUTION_FOR` の値は何になりますか。第 309 条の何項ですか |
| 図 | 新株予約権付社債を、社債（`Bond`）と新株予約権（`StockOption`）のクラス図に描いてください。分けて譲り渡せないことを、関連の種類で表します |

??? note "解答（先に自分で取り組んでから、開いてください）"

    **想起**: `PRIMARY KEY (share_class_id, feature)` です。2 つの列の組で、1 つの行が決まります。

    **生成**:

    ```python
    from lib.chapter13.share_classes import ShareClass, ShareClassTerm, ShareFeature


    def classes_with(classes: list[ShareClass], feature: ShareFeature) -> list[str]:
        return [share_class.name for share_class in classes if feature in share_class.features]


    def test_ある内容を持つ種類の名前を返す() -> None:
        preferred = ShareClass("A種", (ShareClassTerm(ShareFeature.DIVIDEND, "先に"),))
        common = ShareClass("普通株式")
        assert classes_with([common, preferred], ShareFeature.DIVIDEND) == ["A種"]
        assert classes_with([common, preferred], ShareFeature.VETO) == []
    ```

    **交互**: `ResolutionKind.SPECIAL`（特別決議）です。第 309 条 第 2 項 第 5 号が、第 199 条 第 2 項の株主総会を特別決議にしています。

    **図**:

    <!-- diagram: manual -->
    ```plantuml
    @startuml
    hide empty members
    class "Bond「社債」" as Bond {
      + amount: int
    }
    class "StockOption「新株予約権」" as StockOption {
      + shares: int
    }
    Bond *-- "1" StockOption : 分けて譲り渡せない
    @enduml
    ```

## 13.9 振り返り・まとめ

- 予想の 5 で、内容の表を作りましたか。法律が決めた 9 つの値なら、`CHECK` で足ります。作った場合も、外部キーで指していれば、同じ規則を守れます
- 予想の 4 で、「4 倍を超えることができない」を、4 倍ちょうどを含む上限として読めましたか

この章では、次のことをしました。

- 種類株式と内容の多対多を、内容の定め（関連クラス）でつないだ
- 発行できない種類株式・募集事項を決める機関・発行可能株式総数の上限を、会社の分類との組み合わせで判定した
- 関連クラスを中間の表にし、`JOIN` と `LEFT JOIN` をつないで読み込んだ

次の第 14 章では、集めたお金の行き先である **純資産の部** を扱います。資本金・準備金・剰余金から、配当できる額（分配可能額）を導きます。導ける値を表に持たない理由（正規化）と、円の端数を明示して丸める `Decimal` を使います。
