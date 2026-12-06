import sqlite3
import typing
from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum, IntEnum
from pathlib import Path
from typing import Protocol

from article_tools.render_diagrams import (
    DiagramBlock,
    article_files,
    check_markdown,
    class_diagram,
    decision_table,
    er_diagram,
    find_blocks,
    object_diagram,
    replace_blocks,
    state_diagram,
    term_of,
    type_name,
)


class Kind(Enum):
    """区分"""

    STRENGTH = "強み"
    WEAKNESS = "弱み"


@dataclass(frozen=True)
class Item:
    """項目

    説明の 2 行目は、図に出さない。
    """

    text: str
    kind: Kind


@dataclass
class Board:
    """一覧"""

    name: str
    items: list[Item]
    leader: Item | None
    owner: Item
    score: int | None = None

    def total(self, weight: float) -> int:
        """合計"""
        return len(self.items)

    @property
    def size(self) -> int:
        return len(self.items)

    def _hidden(self) -> None:
        pass


class NoDoc:
    pass


@dataclass
class Odd:
    """多重度を付けない型"""

    backups: list[Item] | None
    either: Item | Kind | None
    empty: tuple[()]
    pair: tuple[Item, ...]
    bare = property()


def test_型の名前は書いたとおりに表す() -> None:
    assert type_name(int) == "int"
    assert type_name(list[Item]) == "list[Item]"
    assert type_name(Item | None) == "Item | None"
    assert type_name(dict[str, int]) == "dict[str, int]"
    assert type_name(type(None)) == "None"
    assert type_name(tuple[Item, ...]) == "tuple[Item, ...]"


def test_理論の用語はdocstringの1行目() -> None:
    assert term_of(Item) == "項目"
    assert term_of(NoDoc) == ""


def test_dataclassは属性と公開の操作と導出属性をクラスにする() -> None:
    text = class_diagram([Board], title="一覧の図")
    assert text.startswith("@startuml\ntitle 一覧の図\n")
    assert text.endswith("@enduml\n")
    assert 'class "Board「一覧」" as Board {' in text
    assert "  + name: str\n" in text
    assert "  + score: int | None\n" in text
    assert "  + total(weight: float): int\n" in text
    assert "  + / size: int\n" in text
    assert "_hidden" not in text


def test_図にあるクラスを指す属性は関連にし多重度を付ける() -> None:
    text = class_diagram([Board, Item, Kind], title="t")
    assert 'Board --> "*" Item : items\n' in text
    assert 'Board --> "0..1" Item : leader\n' in text
    assert 'Board --> "1" Item : owner\n' in text
    assert 'Item --> "1" Kind : kind\n' in text
    assert "  + items:" not in text
    assert "  + kind:" not in text


def test_図にないクラスを指す属性は属性のまま() -> None:
    text = class_diagram([Board], title="t")
    assert "  + items: list[Item]\n" in text
    assert "  + owner: Item\n" in text


def test_関連にできない型は属性のままにする() -> None:
    text = class_diagram([Odd, Item, Kind], title="t")
    assert "  + backups: list[Item] | None\n" in text
    assert "  + either: Item | Kind | None\n" in text
    assert "  + empty: tuple[]\n" in text
    assert 'Odd --> "*" Item : pair\n' in text
    assert "bare" not in text


def test_列挙型は名前と値を並べる() -> None:
    text = class_diagram([Kind], title="t")
    assert (
        'enum "Kind「区分」" as Kind {\n  STRENGTH「強み」\n  WEAKNESS「弱み」\n}\n'
        in text
    )


class Control(Enum):
    """統制の型

    値が組で、表示の名前（label）を持つ列挙型。
    """

    WEAK = ("弱い", 1)
    STRONG = ("強い", 2)

    def __init__(self, label: str, rank: int) -> None:
        self.label = label
        self.rank = rank


@dataclass(frozen=True)
class Choice:
    """選択"""

    control: Control | None


def test_値が組の列挙型はlabelを表示する() -> None:
    text = class_diagram([Control], title="t")
    assert "  WEAK「弱い」\n  STRONG「強い」\n" in text
    choice = object_diagram(Choice(Control.STRONG), title="t")
    assert "  control = STRONG「強い」\n" in choice


def test_用語がないクラスは名前だけを表示する() -> None:
    assert 'class "NoDoc" as NoDoc {\n}\n' in class_diagram([NoDoc], title="t")


ARTICLE = """# 章

## 1.3 予想する

紙に描く。

<!-- diagram: manual -->
```plantuml
@startuml
class 白紙
@enduml
```

## 1.5 プログラミング

<!-- diagram: ch01-company -->
```plantuml
old
```
"""


def test_目印の直後の図を名前と本文で取り出す() -> None:
    blocks = find_blocks(ARTICLE)
    assert [(b.name, b.body) for b in blocks] == [
        ("manual", "@startuml\nclass 白紙\n@enduml\n"),
        ("ch01-company", "old\n"),
    ]


def test_生成した図で記事の図を置き換える() -> None:
    replaced = replace_blocks(ARTICLE, {"ch01-company": "new\n"})
    assert "```plantuml\nnew\n```" in replaced
    assert "class 白紙" in replaced
    assert replace_blocks(replaced, {"ch01-company": "new\n"}) == replaced


def test_記事の図が生成した図と同じなら問題はない() -> None:
    article = replace_blocks(ARTICLE, {"ch01-company": "new\n"})
    assert check_markdown(article, {"ch01-company": "new\n"}) == []


def test_古い図と登録にない名前を報告する() -> None:
    assert check_markdown(ARTICLE, {"ch01-company": "new\n"}) == [
        "図 ch01-company が生成した図と違う（render_diagrams で作り直す）"
    ]
    assert check_markdown(ARTICLE, {}) == ["図 ch01-company は登録にない"]


def test_目印のない図を報告する() -> None:
    article = "```plantuml\n@startuml\n@enduml\n```\n"
    assert check_markdown(article, {}) == [
        "目印のない図: @startuml（<!-- diagram: 名前 --> か manual を付ける）"
    ]


def test_関連の端が名前でない手書きの図を報告する() -> None:
    article = (
        "<!-- diagram: manual -->\n```plantuml\n@startuml\n"
        'class "A「甲」" as A\nA --> "?" ? : ?\nA --> "*" B : b\n'
        "[*] --> A\nA -left-> B\n@enduml\n```\n"
    )
    assert check_markdown(article, {}) == [
        '関連の端が名前でない: A --> "?" ? : ?（? などは描けない。仮の名前を付ける）'
    ]


def test_字下げした手書きの図の関連も調べる() -> None:
    article = "    <!-- diagram: manual -->\n    ```plantuml\n    A ..> ?\n    ```\n"
    assert len(check_markdown(article, {})) == 1


def test_予想する節に生成した図を置くと報告する() -> None:
    article = (
        "## 1.3 予想する\n\n<!-- diagram: ch01-company -->\n"
        "```plantuml\nnew\n```\n\n## 1.4 考え方\n"
    )
    assert check_markdown(article, {"ch01-company": "new\n"}) == [
        "図 ch01-company が予想する節にある（答えを先に見せない）"
    ]


def test_執筆計画は検査の対象にしない(tmp_path: Path) -> None:
    for name in ["01-a.md", "index.md", "outline.md", "how-to-read.md"]:
        (tmp_path / name).write_text("", encoding="utf-8")
    assert [p.name for p in article_files(tmp_path)] == [
        "01-a.md",
        "how-to-read.md",
        "index.md",
    ]


@dataclass(frozen=True)
class Period:
    """期間"""

    start: int
    years: int


@dataclass(frozen=True)
class Plan:
    """計画"""

    title: str
    period: Period
    items: tuple[Item, ...]
    backup: Period | None = None


def test_オブジェクト図は具体的な値と参照の先のオブジェクトを描く() -> None:
    plan = Plan("拡大", Period(2027, 3), (Item("技術", Kind.STRENGTH),))
    assert object_diagram(plan, title="例") == (
        "@startuml\n"
        "title 例\n"
        'object ":Plan「計画」" as o1 {\n'
        "  title = '拡大'\n"
        "  backup = None\n"
        "}\n"
        'object ":Period「期間」" as o2 {\n'
        "  start = 2027\n"
        "  years = 3\n"
        "}\n"
        'object ":Item「項目」" as o3 {\n'
        "  text = '技術'\n"
        "  kind = STRENGTH「強み」\n"
        "}\n"
        "o1 --> o2 : period\n"
        "o1 --> o3 : items\n"
        "@enduml\n"
    )


def test_オブジェクト図は同じオブジェクトを1つの箱にする() -> None:
    shared = Period(2027, 1)
    plan = Plan("拡大", shared, (), backup=shared)
    diagram = object_diagram(plan, title="例")
    assert diagram.count('object ":Period「期間」"') == 1
    assert "o1 --> o2 : period\no1 --> o2 : backup\n" in diagram
    assert "  items = ()\n" in diagram


@dataclass(frozen=True)
class Mixed:
    """混在"""

    values: tuple[object, ...]


def test_dataclassでないものが混じった並びは値として書く() -> None:
    diagram = object_diagram(Mixed((Period(2027, 1), "メモ")), title="例")
    assert "  values = (Period(start=2027, years=1), 'メモ')\n" in diagram
    assert "-->" not in diagram


class Stage(Enum):
    """段階"""

    NEW = "新規"
    GROWING = "成長"
    MATURE = "成熟"


class Event(Enum):
    """出来事"""

    WIN = "勝つ"
    SLOW = "鈍る"


def test_状態機械図は遷移の表から状態と遷移を描く() -> None:
    transitions = {
        Stage.NEW: {Event.WIN: Stage.GROWING},
        Stage.GROWING: {Event.SLOW: Stage.MATURE},
    }
    assert state_diagram(transitions, title="例", initial=Stage.NEW) == (
        "@startuml\n"
        "title 例\n"
        'state "NEW「新規」" as NEW\n'
        'state "GROWING「成長」" as GROWING\n'
        'state "MATURE「成熟」" as MATURE\n'
        "[*] --> NEW\n"
        "NEW --> GROWING : 勝つ\n"
        "GROWING --> MATURE : 鈍る\n"
        "@enduml\n"
    )


def test_状態機械図は始まりの状態を省ける() -> None:
    diagram = state_diagram({Stage.NEW: {Event.WIN: Stage.GROWING}}, title="例")
    assert "[*]" not in diagram
    assert 'state "MATURE「成熟」" as MATURE\n' in diagram


@dataclass
class Shelf:
    """棚"""

    name: str
    boards: tuple[Board, ...]


def test_集約の境界は枠で囲み境界の中への関連をコンポジションにする() -> None:
    diagram = class_diagram(
        [Shelf, Board, Item, Kind], title="例", boundary=("棚の集約", [Shelf, Board])
    )
    lines = diagram.splitlines()
    assert lines[3] == 'package "棚の集約" <<Rectangle>> {'
    board_end = lines.index("}", lines.index('class "Board「一覧」" as Board {'))
    assert lines[board_end + 1 : board_end + 3] == [
        "}",
        'class "Item「項目」" as Item {',
    ]
    assert 'Shelf *-- "*" Board : boards' in lines
    assert 'Board --> "*" Item : items' in lines


def test_境界の外から中を指す関連はコンポジションにしない() -> None:
    diagram = class_diagram([Shelf, Board], title="例", boundary=("一覧", [Board]))
    assert 'Shelf --> "*" Board : boards' in diagram.splitlines()


class Level(IntEnum):
    """水準"""

    LOW = 0
    HIGH = 1


def test_状態機械図の始まりは値が0の状態でも描く() -> None:
    diagram = state_diagram(
        {Level.LOW: {Event.WIN: Level.HIGH}}, title="例", initial=Level.LOW
    )
    assert "[*] --> LOW\n" in diagram


_ER_SCHEMA = """
CREATE TABLE industry (  -- 業界
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL
);
CREATE TABLE company (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    parent_id INTEGER REFERENCES company (id),
    industry_id INTEGER NOT NULL REFERENCES industry (id),
    note TEXT
);
CREATE TABLE market_share (  -- 市場シェア
    industry_id INTEGER NOT NULL REFERENCES industry (id),
    company_id INTEGER NOT NULL REFERENCES company (id),
    share REAL NOT NULL,
    PRIMARY KEY (industry_id, company_id)
);
"""


def _er_connection() -> sqlite3.Connection:
    connection = sqlite3.connect(":memory:")
    connection.executescript(_ER_SCHEMA)
    return connection


def test_ER図はテーブルを主キーとほかの列に分けて描く() -> None:
    diagram = er_diagram(_er_connection(), ["industry", "market_share"], title="業界")
    assert diagram.startswith("@startuml\ntitle 業界\nhide circle\n")
    assert (
        'entity "industry「業界」" as industry {\n'
        "  * id : INTEGER <<PK>>\n"
        "  --\n"
        "  * name : TEXT\n"
        "}\n"
    ) in diagram
    assert (
        'entity "market_share「市場シェア」" as market_share {\n'
        "  * industry_id : INTEGER <<PK>> <<FK>>\n"
        "  * company_id : INTEGER <<PK>> <<FK>>\n"
        "  --\n"
        "  * share : REAL\n"
        "}\n"
    ) in diagram
    assert diagram.endswith("@enduml\n")


def test_ER図は外部キーを多重度つきの関連にし図にない表への関連は描かない() -> None:
    diagram = er_diagram(_er_connection(), ["industry", "market_share"], title="業界")
    assert "industry ||--o{ market_share : industry_id\n" in diagram
    assert "company ||--o{" not in diagram


def test_ER図はNULLを許す外部キーを0か1の関連にし用語がなければ名前だけにする() -> None:
    diagram = er_diagram(_er_connection(), ["company"], title="企業")
    assert 'entity "company" as company {\n' in diagram
    assert "  parent_id : INTEGER <<FK>>\n" in diagram
    assert "  note : TEXT\n" in diagram
    assert "company |o--o{ company : parent_id\n" in diagram


def test_ER図は主キーでないNOT_NULLの外部キーを1の関連にする() -> None:
    diagram = er_diagram(_er_connection(), ["industry", "company"], title="企業")
    assert "  * industry_id : INTEGER <<FK>>\n" in diagram
    assert "industry ||--o{ company : industry_id\n" in diagram


def test_列を省いたER図は表の名前と関連だけを描く() -> None:
    diagram = er_diagram(
        _er_connection(), ["industry", "company"], title="企業", show_columns=False
    )
    assert 'entity "company" as company\n' in diagram
    assert "industry_id : INTEGER" not in diagram
    assert "industry ||--o{ company : industry_id\n" in diagram


class Store(Protocol):
    """保管庫"""

    def find(self, name: str) -> str: ...


class MemoryStore(Store):
    def find(self, name: str) -> str:
        return name


class Base:
    pass


class Child(Base):
    pass


def test_Protocolはインターフェースにし明示した実装を実現の矢印で結ぶ() -> None:
    diagram = class_diagram([Store, MemoryStore], title="保管")
    assert (
        'interface "Store「保管庫」" as Store {\n  + find(name: str): str\n}' in diagram
    )
    assert (
        'class "MemoryStore" as MemoryStore {\n  + find(name: str): str\n}' in diagram
    )
    assert "Store <|.. MemoryStore\n" in diagram


def test_普通の基底クラスは継承の矢印で結び図にない基底は描かない() -> None:
    diagram = class_diagram([Base, Child, MemoryStore], title="継承")
    assert "Base <|-- Child\n" in diagram
    assert "<|.." not in diagram


def test_呼び出せるものの型は引数の並びと戻り値で表す() -> None:
    assert type_name(Callable[[int, str], bool]) == "Callable[[int, str], bool]"


@dataclass(frozen=True)
class Row[T]:
    """行"""

    value: T


class Log[T]:
    """記録"""

    def __init__(self) -> None:
        self._rows: list[Row[T]] = []

    @property
    def rows(self) -> tuple[Row[T], ...]:
        return tuple(self._rows)

    def latest(self) -> T | None:
        return self._rows[-1].value if self._rows else None


@dataclass
class Pair[T]:
    """組"""

    head: Row[T]


@dataclass
class Ledger:
    """台帳"""

    kinds: Log[Kind]
    first: Row[Kind] | None

    @classmethod
    def open(cls, first: Row[Kind]) -> "Ledger":
        return cls(Log(), first)


def test_型引数の和はNoneとの和として表す() -> None:
    hints = typing.get_type_hints(Log.latest)
    assert type_name(hints["return"]) == "T | None"


def test_型引数を持つクラスは名前に型引数を添える() -> None:
    text = class_diagram([Log, Row], title="t")
    assert 'class "Log[T]「記録」" as Log {' in text
    assert 'class "Row[T]「行」" as Row {' in text


def test_型引数を与えたクラスを指す属性は関連にし型を添える() -> None:
    text = class_diagram([Ledger, Log, Row, Kind], title="t")
    assert 'Ledger --> "1" Log : kinds: Log[Kind]\n' in text
    assert 'Ledger --> "0..1" Row : first: Row[Kind]\n' in text


def test_型引数のままの型を指す属性は型を添えない() -> None:
    text = class_diagram([Pair, Row], title="t")
    assert 'Pair --> "1" Row : head\n' in text


def test_図にあるクラスを返す導出属性は関連にする() -> None:
    text = class_diagram([Log, Row], title="t")
    assert 'Log --> "*" Row : / rows\n' in text
    assert "  + / rows:" not in text
    assert "  + / rows: tuple[Row[T], ...]\n" in class_diagram([Log], title="t")


def test_クラスメソッドはクラスの操作として下線を引く() -> None:
    text = class_diagram([Ledger], title="t")
    assert "  + {static} open(first: Row[Kind]): Ledger\n" in text


def test_決定表は条件のすべての組み合わせで規則を呼んだ結果を用語で並べる() -> None:
    def rule(large: bool, stage: Stage) -> frozenset[Stage]:
        return frozenset({stage, Stage.NEW} if large else {stage})

    assert decision_table(
        rule,
        [("大きいか", [True, False]), ("段階", [Stage.MATURE, Stage.GROWING])],
        outcome="段階の組",
    ) == (
        "| 大きいか | 段階 | 段階の組 |\n"
        "| :--- | :--- | :--- |\n"
        "| はい | 成熟 | 新規、成熟 |\n"
        "| はい | 成長 | 新規、成長 |\n"
        "| いいえ | 成熟 | 成熟 |\n"
        "| いいえ | 成長 | 成長 |\n"
    )


def test_決定表は空の結果をなしと書き値はそのまま書く() -> None:
    def rule(n: int) -> object:
        return frozenset() if n == 0 else n * 10

    table = decision_table(rule, [("数", [0, 2])], outcome="結果")
    assert "| 0 | なし |\n" in table
    assert "| 2 | 20 |\n" in table


TABLE_ARTICLE = """# 例

<!-- diagram: ch01-table -->
| a | b |
| :--- | :--- |
| 1 | 2 |

後の文
"""


def test_目印の付いた表も図として取り出す() -> None:
    assert find_blocks(TABLE_ARTICLE) == [
        DiagramBlock("ch01-table", "| a | b |\n| :--- | :--- |\n| 1 | 2 |\n")
    ]


def test_目印の付いた表を生成した表に置き換える() -> None:
    new = "| a | b |\n| :--- | :--- |\n| 3 | 4 |\n"
    replaced = replace_blocks(TABLE_ARTICLE, {"ch01-table": new})
    assert "<!-- diagram: ch01-table -->\n" + new + "\n後の文" in replaced
    assert check_markdown(replaced, {"ch01-table": new}) == []
    assert check_markdown(TABLE_ARTICLE, {"ch01-table": new}) == [
        "図 ch01-table が生成した図と違う（render_diagrams で作り直す）"
    ]


EMPTY_ARTICLE = """# 例

<!-- diagram: ch01-table -->

後の文
"""


def test_中身のない目印に生成した表を入れる() -> None:
    new = "| a | b |\n| :--- | :--- |\n| 3 | 4 |\n"
    replaced = replace_blocks(EMPTY_ARTICLE, {"ch01-table": new})
    assert "<!-- diagram: ch01-table -->\n" + new + "\n後の文" in replaced
    assert check_markdown(replaced, {"ch01-table": new}) == []


def test_中身のない目印を報告する() -> None:
    assert check_markdown(EMPTY_ARTICLE, {"ch01-table": "| a |\n"}) == [
        "図 ch01-table の目印の後に図も表もない（render_diagrams で作り直す）"
    ]


def test_生成した図が表でなければ中身のない目印に入れない() -> None:
    assert replace_blocks(EMPTY_ARTICLE, {"ch01-table": "@startuml\n"}) == (
        EMPTY_ARTICLE
    )


def test_予想する節に生成した表を置けない() -> None:
    article = "## 1.2 予想する\n\n" + TABLE_ARTICLE.split("\n", 2)[2]
    assert check_markdown(article, {"ch01-table": "| a | b |\n"})[-1:] == [
        "図 ch01-table が予想する節にある（答えを先に見せない）"
    ]


def test_ER図は主キーだけの外部キーを0か1の関連にする() -> None:
    connection = sqlite3.connect(":memory:")
    connection.executescript(
        "CREATE TABLE a (id INTEGER PRIMARY KEY);"
        "CREATE TABLE b (a_id INTEGER PRIMARY KEY REFERENCES a (id), x TEXT);"
        "CREATE TABLE c (a_id INTEGER REFERENCES a (id), k TEXT,"
        " PRIMARY KEY (a_id, k));"
    )
    diagram = er_diagram(connection, ["a", "b", "c"], title="例")
    assert "a ||--o| b : a_id\n" in diagram
    assert "a ||--o{ c : a_id\n" in diagram
