"""記事の UML の図（PlantUML）を、実装から生成し、記事の図と一致するかを調べる。

記事の図は、直前に目印を置く。

- `<!-- diagram: 名前 -->`: シリーズの `tools/diagram_registry.py` の `DIAGRAMS[名前]`
  （PlantUML の本文）から生成する図。手で書き換えない
  （クラス図・オブジェクト図・状態機械図・ER 図・決定表）
- `<!-- diagram: manual -->`: 手で書く図（アクティビティ図、予想の白紙の枠など）

検査（`--check`）では、次を報告する。終了コードは、問題があれば 1。

1. 生成する図が、今の実装から生成した図と違う（古い）
2. 目印の名前が、登録にない
3. 目印のない図がある
4. 生成する図が「予想する」の節にある（読者が手で描く前に、答えを見せない）
5. 目印の後に図も表もない（作り直しでは、生成した表を入れる）

使い方（`apps/<シリーズ名>/python/` で）:

    uv run python -m article_tools.render_diagrams          # 記事の図を作り直す
    uv run python -m article_tools.render_diagrams --check  # 検査だけをする
"""

import dataclasses
import importlib
import inspect
import itertools
import re
import sqlite3
import sys
import types
import typing
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from article_tools.check_articles import APP_DIR, DOCS_DIR

MANUAL = "manual"
_BLOCK = re.compile(r"<!-- diagram: (\S+) -->\n(\s*)```plantuml\n(.*?)\2```", re.S)
_ANY_BLOCK = re.compile(r"```plantuml\n(.*?)```", re.S)
# 目印の直後の Markdown の表（決定表）。PlantUML の salt はサイトで正しく描けなかった
_TABLE_BLOCK = re.compile(r"<!-- diagram: (\S+) -->\n((?:\|.*\n)+)")
# 図も表も続かない目印（表の目印を置いただけで、まだ生成していない）
_EMPTY = re.compile(r"<!-- diagram: (\S+) -->\n(?!\s*```plantuml\n|\|)")
_PREDICT = re.compile(r"^## [\d.]* ?予想する\n(.*?)(?=^## |\Z)", re.S | re.M)
# 関連の行: 端、（多重度）、矢印、（多重度）、端、（: ラベル）
_RELATION = re.compile(
    r'^(\S+)\s+(?:"[^"]*"\s+)?\S*(?:--|\.\.|-\w+-)\S*\s+(?:"[^"]*"\s+)?(\S+?)(?:\s*:.*)?$'
)
_END = re.compile(r"\w+|\[\*\]")
# 多重度を付ける、要素の集まりの型
_COLLECTIONS = (list, tuple, set, frozenset, Sequence)


def type_name(annotation: object) -> str:
    """型ヒントを、コードに書いたとおりの短い名前にする。"""
    if annotation is type(None):
        return "None"
    if isinstance(annotation, list):
        return "[" + ", ".join(type_name(a) for a in annotation) + "]"
    args = typing.get_args(annotation)
    origin = typing.get_origin(annotation)
    if isinstance(annotation, types.UnionType) or origin is typing.Union:
        return " | ".join(type_name(arg) for arg in args)
    if origin is not None:
        inner = ", ".join("..." if a is Ellipsis else type_name(a) for a in args)
        return f"{type_name(origin)}[{inner}]"
    return getattr(annotation, "__name__", str(annotation))


def term_of(cls: type) -> str:
    """クラスの docstring の 1 行目（理論の用語）。なければ空。"""
    doc = cls.__dict__.get("__doc__") or ""
    return doc.strip().split("\n")[0].strip()


def _label(cls: type) -> str:
    params = getattr(cls, "__type_params__", ())
    name = cls.__name__
    if params:
        name += "[" + ", ".join(p.__name__ for p in params) + "]"
    term = term_of(cls)
    return f"{name}「{term}」" if term else name


def _shown(annotation: object, shown: set[type]) -> type | None:
    """図にあるクラスそのものか、図にあるクラスに型引数を与えた型なら、そのクラス。"""
    if annotation in shown:
        return typing.cast(type, annotation)
    origin = typing.get_origin(annotation)
    return typing.cast(type, origin) if origin in shown else None


def _given(annotation: object) -> str:
    """型引数を具体的な型で与えた型なら、関連に添える型の名前。そうでなければ空。"""
    args = typing.get_args(annotation)
    if not args or any(isinstance(a, typing.TypeVar) for a in args):
        return ""
    return type_name(annotation)


def _target(annotation: object, shown: set[type]) -> tuple[type, str, str] | None:
    """図にあるクラスを指す型なら、そのクラスと多重度と、関連に添える型を返す。"""
    found = _shown(annotation, shown)
    if found:
        return found, "1", _given(annotation)
    args = typing.get_args(annotation)
    origin = typing.get_origin(annotation)
    if isinstance(annotation, types.UnionType) or origin is typing.Union:
        rest = [a for a in args if a is not type(None)]
        one = _target(rest[0], shown) if len(rest) == 1 else None
        return (one[0], "0..1", one[2]) if one and one[1] == "1" else None
    element = _shown(args[0], shown) if origin in _COLLECTIONS and args else None
    return (element, "*", "") if element else None


def _link(cls: type, arrow: str, target: tuple[type, str, str], name: str) -> str:
    label = f"{name}: {target[2]}" if target[2] else name
    return f'{cls.__name__} {arrow} "{target[1]}" {target[0].__name__} : {label}'


def _operations(cls: type, shown: set[type]) -> tuple[list[str], list[str]]:
    """公開の操作と導出属性の行と、図にあるクラスを返す導出属性の関連の行。"""
    lines = []
    links = []
    for name, member in cls.__dict__.items():
        if name.startswith("_"):
            continue
        if isinstance(member, property) and member.fget is not None:
            hint = typing.get_type_hints(member.fget).get("return")
            target = _target(hint, shown)
            if target:
                links.append(_link(cls, "-->", target, f"/ {name}"))
            else:
                lines.append(f"  + / {name}: {type_name(hint)}")
        elif inspect.isfunction(member) or isinstance(member, classmethod):
            function = typing.cast(
                Callable[..., object], getattr(member, "__func__", member)
            )
            hints = typing.get_type_hints(function)
            params = [
                f"{p}: {type_name(hints[p])}"
                for p in inspect.signature(function).parameters
                if p not in ("self", "cls")
            ]
            ret = type_name(hints.get("return"))
            mark = "{static} " if isinstance(member, classmethod) else ""
            lines.append(f"  + {mark}{name}({', '.join(params)}): {ret}")
    return lines, links


def _class_block(
    cls: type, shown: set[type], inside: set[type]
) -> tuple[list[str], list[str]]:
    """クラス 1 つの、箱の行と、関連の行。集約の境界の中どうしはコンポジション。"""
    if issubclass(cls, Enum):
        members = [f"  {_member_text(m)}" for m in cls]
        return [f'enum "{_label(cls)}" as {cls.__name__} {{', *members, "}"], []
    body: list[str] = []
    links: list[str] = []
    if dataclasses.is_dataclass(cls):
        hints = typing.get_type_hints(cls)
        for field in dataclasses.fields(cls):
            target = _target(hints[field.name], shown)
            if target:
                arrow = "*--" if {cls, target[0]} <= inside else "-->"
                links.append(_link(cls, arrow, target, field.name))
            else:
                body.append(f"  + {field.name}: {type_name(hints[field.name])}")
    operations, derived = _operations(cls, shown)
    body.extend(operations)
    links.extend(derived)
    for base in cls.__bases__:
        if base in shown:
            arrow = "<|.." if _is_protocol(base) else "<|--"
            links.append(f"{base.__name__} {arrow} {cls.__name__}")
    keyword = "interface" if _is_protocol(cls) else "class"
    return [f'{keyword} "{_label(cls)}" as {cls.__name__} {{', *body, "}"], links


def _is_protocol(cls: type) -> bool:
    return bool(getattr(cls, "_is_protocol", False))


def class_diagram(
    classes: Sequence[type],
    title: str,
    boundary: tuple[str, Sequence[type]] | None = None,
) -> str:
    """クラスの一覧から、PlantUML のクラス図を生成する。

    boundary（名前, クラスの一覧）を渡すと、そのクラスを集約の境界の枠で囲む。
    """
    shown = set(classes)
    inside = set(boundary[1]) if boundary else set()
    boxes: list[str] = []
    links: list[str] = []

    def draw(group: Sequence[type]) -> None:
        for cls in group:
            box, link = _class_block(cls, shown, inside)
            boxes.extend(box)
            links.extend(link)

    if boundary:
        boxes.append(f'package "{boundary[0]}" <<Rectangle>> {{')
        draw(boundary[1])
        boxes.append("}")
    draw([cls for cls in classes if cls not in inside])
    lines = ["@startuml", f"title {title}", "hide empty members", *boxes, *links]
    return "\n".join([*lines, "@enduml"]) + "\n"


def _member_text(member: Enum) -> str:
    """列挙型の値の表示。値が組のときは、表示の名前（label）を使う。"""
    return f"{member.name}「{_term(member)}」"


def _value_text(value: object) -> str:
    if isinstance(value, Enum):
        return _member_text(value)
    return repr(value)


def _referenced(value: object) -> list[object] | None:
    """図の箱にする、参照の先のオブジェクト。値として書くものは None。"""
    if dataclasses.is_dataclass(value):
        return [value]
    if isinstance(value, (list, tuple)) and value:
        if all(dataclasses.is_dataclass(v) for v in value):
            return list(value)
    return None


def object_diagram(root: object, title: str) -> str:
    """dataclass のインスタンスから、PlantUML のオブジェクト図を生成する。

    参照の先の dataclass のインスタンスは、別の箱と、属性の名前の付いた矢印にする。
    同じインスタンスは 1 つの箱にする。
    """
    aliases: dict[int, str] = {id(root): "o1"}
    queue: list[object] = [root]
    boxes: list[str] = []
    links: list[str] = []
    for obj in queue:
        alias = aliases[id(obj)]
        body: list[str] = []
        for field in dataclasses.fields(typing.cast(typing.Any, obj)):
            value = getattr(obj, field.name)
            targets = _referenced(value)
            if targets is None:
                body.append(f"  {field.name} = {_value_text(value)}")
                continue
            for target in targets:
                if id(target) not in aliases:
                    aliases[id(target)] = f"o{len(aliases) + 1}"
                    queue.append(target)
                links.append(f"{alias} --> {aliases[id(target)]} : {field.name}")
        label = f":{_label(type(obj))}"
        boxes.extend([f'object "{label}" as {alias} {{', *body, "}"])
    lines = ["@startuml", f"title {title}", *boxes, *links]
    return "\n".join([*lines, "@enduml"]) + "\n"


def state_diagram[S: Enum, E: Enum](
    transitions: Mapping[S, Mapping[E, S]],
    title: str,
    initial: S | None = None,
) -> str:
    """遷移の表（状態 -> 出来事 -> 次の状態）から、PlantUML の状態機械図を生成する。

    状態は、列挙型のすべての値を、定義の順に描く。initial を渡すと、始まりの矢印を描く。
    """
    states = list(type(next(iter(transitions))))
    lines = ["@startuml", f"title {title}"]
    lines.extend(f'state "{s.name}「{s.value}」" as {s.name}' for s in states)
    if initial is not None:
        lines.append(f"[*] --> {initial.name}")
    for source, events in transitions.items():
        lines.extend(
            f"{source.name} --> {target.name} : {event.value}"
            for event, target in events.items()
        )
    return "\n".join([*lines, "@enduml"]) + "\n"


def _definition_order(member: Enum) -> int:
    return list(type(member)).index(member)


def _term(member: Enum) -> str:
    """列挙型の値の用語（値が組のときは label）。"""
    label = getattr(member, "label", None)
    return label if isinstance(label, str) else str(member.value)


def _cell(value: object) -> str:
    """決定表のます目の表示。真偽ははい・いいえ、列挙型は用語にし、
    集まりは列挙型の定義の順に並べる。"""
    if isinstance(value, bool):
        return "はい" if value else "いいえ"
    if isinstance(value, Enum):
        return _term(value)
    if isinstance(value, (set, frozenset)):
        members = sorted(value, key=_definition_order)
        return "、".join(_term(m) for m in members) or "なし"
    return str(value)


def decision_table(
    rule: Callable[..., object],
    conditions: Sequence[tuple[str, Sequence[object]]],
    outcome: str,
) -> str:
    """判定の関数を、条件の値のすべての組み合わせで呼び、Markdown の表にする。

    条件は（見出し, 値の並び）の組で、関数の引数の順に並べる。行は、前の条件ほど
    ゆっくり変わる順（itertools.product の順）に並べる。
    """
    header = [*(name for name, _ in conditions), outcome]
    rows = [header, [":---"] * len(header)]
    for values in itertools.product(*(values for _, values in conditions)):
        rows.append([_cell(cell) for cell in [*values, rule(*values)]])
    return "".join("| " + " | ".join(row) + " |\n" for row in rows)


_TABLE_TERM = re.compile(r"\(\s*-- *(.+)")


def _table_term(connection: sqlite3.Connection, table: str) -> str:
    """CREATE TABLE の括弧の直後のコメント（理論の用語）。なければ空。"""
    row = connection.execute(
        "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = ?", (table,)
    ).fetchone()
    found = _TABLE_TERM.search(row[0])
    return found.group(1) if found else ""


def er_diagram(
    connection: sqlite3.Connection,
    tables: Sequence[str],
    title: str,
    show_columns: bool = True,
) -> str:
    """SQLite のテーブルから、PlantUML の ER 図を生成する。

    主キーの列を区切り線の上に並べ、NOT NULL の列に * を付ける。外部キーは、
    参照の先が図にあれば、多重度つきの関連（NULL を許すと 0 か 1）にする。
    外部キーだけで主キーになる表は、参照の先の行 1 つに 0 か 1 行（1 対 1）にする。
    show_columns を False にすると、列を省き、表の名前と関連だけを描く（全体図）。
    """
    boxes: list[str] = []
    links: list[str] = []
    for table in tables:
        columns = connection.execute(f"PRAGMA table_info({table})").fetchall()
        foreign = connection.execute(f"PRAGMA foreign_key_list({table})").fetchall()
        fk_columns = {row[3]: row[2] for row in foreign}
        primary = [row[1] for row in columns if row[5]]
        keys: list[str] = []
        others: list[str] = []
        for _, name, kind, notnull, _, pk in columns:
            mark = "* " if notnull or pk else ""
            tags = (" <<PK>>" if pk else "") + (" <<FK>>" if name in fk_columns else "")
            (keys if pk else others).append(f"  {mark}{name} : {kind}{tags}")
            target = fk_columns.get(name)
            if target in tables:
                one = "||" if mark else "|o"
                many = "o|" if primary == [name] else "o{"
                links.append(f"{target} {one}--{many} {table} : {name}")
        term = _table_term(connection, table)
        label = f"{table}「{term}」" if term else table
        if show_columns:
            body = [f'entity "{label}" as {table} {{', *keys, "  --", *others, "}"]
            boxes.extend(body)
        else:
            boxes.append(f'entity "{label}" as {table}')
    lines = ["@startuml", f"title {title}", "hide circle", *boxes, *links]
    return "\n".join([*lines, "@enduml"]) + "\n"


@dataclass(frozen=True)
class DiagramBlock:
    name: str
    body: str


def find_blocks(markdown: str) -> list[DiagramBlock]:
    """目印の付いた図と表を、出てくる順に取り出す。字下げは除く。"""
    found = [
        (m.start(), DiagramBlock(m.group(1), _dedent(m.group(3), m.group(2))))
        for m in _BLOCK.finditer(markdown)
    ]
    found += [
        (m.start(), DiagramBlock(m.group(1), m.group(2)))
        for m in _TABLE_BLOCK.finditer(markdown)
    ]
    return [block for _, block in sorted(found, key=lambda item: item[0])]


def _dedent(body: str, indent: str) -> str:
    return "".join(line.removeprefix(indent) for line in body.splitlines(True))


def replace_blocks(markdown: str, generated: Mapping[str, str]) -> str:
    """生成する図の本文を、生成した図に置き換える。字下げは保つ。"""

    def replace(match: re.Match[str]) -> str:
        name, indent = match.group(1), match.group(2)
        if name not in generated:
            return match.group(0)
        body = "".join(indent + line for line in generated[name].splitlines(True))
        return f"<!-- diagram: {name} -->\n{indent}```plantuml\n{body}{indent}```"

    def replace_table(match: re.Match[str]) -> str:
        name = match.group(1)
        if name not in generated:
            return match.group(0)
        return f"<!-- diagram: {name} -->\n{generated[name]}"

    def fill(match: re.Match[str]) -> str:
        body = generated.get(match.group(1), "")
        if not body.startswith("|"):
            return match.group(0)
        return f"<!-- diagram: {match.group(1)} -->\n{body}"

    replaced = _TABLE_BLOCK.sub(replace_table, _BLOCK.sub(replace, markdown))
    return _EMPTY.sub(fill, replaced)


def _relation_problems(markdown: str) -> list[str]:
    """手書きの図も含めて、関連の端が名前でない行（PlantUML が描けない）を返す。"""
    problems = []
    for body in _ANY_BLOCK.findall(markdown):
        for line in body.split("\n"):
            relation = _RELATION.match(line.strip())
            if relation and not all(_END.fullmatch(end) for end in relation.groups()):
                problems.append(
                    f"関連の端が名前でない: {line.strip()}"
                    "（? などは描けない。仮の名前を付ける）"
                )
    return problems


def check_markdown(markdown: str, generated: Mapping[str, str]) -> list[str]:
    """記事 1 つの図の問題を返す。"""
    problems: list[str] = []
    for block in find_blocks(markdown):
        if block.name == MANUAL:
            continue
        if block.name not in generated:
            problems.append(f"図 {block.name} は登録にない")
        elif block.body != generated[block.name]:
            problems.append(
                f"図 {block.name} が生成した図と違う（render_diagrams で作り直す）"
            )
    problems.extend(
        f"図 {name} の目印の後に図も表もない（render_diagrams で作り直す）"
        for name in _EMPTY.findall(markdown)
        if name != MANUAL
    )
    for body in _ANY_BLOCK.findall(_BLOCK.sub("", markdown)):
        first = body.strip().split("\n")[0]
        problems.append(
            f"目印のない図: {first}（<!-- diagram: 名前 --> か manual を付ける）"
        )
    problems.extend(_relation_problems(markdown))
    for section in _PREDICT.finditer(markdown):
        problems.extend(
            f"図 {b.name} が予想する節にある（答えを先に見せない）"
            for b in find_blocks(section.group(1))
            if b.name != MANUAL
        )
    return problems


def article_files(docs_dir: Path) -> list[Path]:
    """図を調べる記事。執筆計画（outline.md。サイトに載せない）は除く。"""
    return sorted(p for p in docs_dir.glob("*.md") if p.name != "outline.md")


def load_registry(app_dir: Path) -> dict[str, str]:
    """シリーズの `tools/diagram_registry.py` の `DIAGRAMS` を読み込む。"""
    if str(app_dir) not in sys.path:
        sys.path.insert(0, str(app_dir))
    module = importlib.import_module("tools.diagram_registry")
    diagrams: dict[str, str] = module.DIAGRAMS
    return diagrams


def main(argv: Sequence[str]) -> int:
    generated = load_registry(APP_DIR)
    check = "--check" in argv
    problems: list[str] = []
    for path in article_files(DOCS_DIR):
        text = path.read_text(encoding="utf-8")
        if not check:
            updated = replace_blocks(text, generated)
            if updated != text:
                path.write_text(updated, encoding="utf-8")
                print(f"作り直した: {path.name}")
            text = updated
        problems.extend(f"{path.name}: {p}" for p in check_markdown(text, generated))
    print(f"{'NG' if problems else 'OK'}  記事の図と実装の照合")
    for problem in problems:
        print(f"    {problem}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
