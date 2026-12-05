"""章をまたいで、公開する名前が重複しないことの検査。

練習問題の解答は、その章以前のすべての章を `import *` して実行する（check_articles）。
名前が重複すると、あとの章の定義が、前の章の定義を、黙って上書きする。
連載ごとの `test/tools/test_lib_names.py` から、この関数を呼ぶ。
"""

import ast
import importlib
from collections import defaultdict
from pathlib import Path


def public_names(path: Path) -> list[str]:
    """モジュールのトップレベルで定義された、公開する名前（`_` で始まらないもの）。"""
    names: list[str] = []
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.FunctionDef | ast.ClassDef):
            names.append(node.name)
        elif isinstance(node, ast.Assign):
            names.extend(t.id for t in node.targets if isinstance(t, ast.Name))
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            names.append(node.target.id)
    return [name for name in names if not name.startswith("_")]


def duplicated_names(lib_dir: Path) -> dict[str, list[str]]:
    """`lib/chapterNN/*.py` の公開名のうち、複数のファイルで定義されているもの。"""
    owners: dict[str, list[str]] = defaultdict(list)
    for path in sorted(lib_dir.glob("chapter*/*.py")):
        if path.name == "__init__.py":
            continue
        for name in public_names(path):
            owners[name].append(f"{path.parent.name}/{path.name}")
    return {name: where for name, where in owners.items() if len(where) > 1}


def conflicting_names(lib_dir: Path) -> dict[str, list[str]]:
    """`import *` で持ち込まれる名前のうち、ファイルによって別のものを指しているもの。

    `duplicated_names` は、定義した名前だけを調べる。`import *` は、`import` した名前
    （`np`・`minimize` など）も持ち込むので、ここで、読み込んで確かめる。
    同じものを指す名前（同じ関数を、2 つのファイルが `import` した場合）は、
    衝突とみなさない。`__all__` があれば、その名前だけを調べる。
    `lib_dir` の親が、`import` の探索先にあること。
    """
    owners: dict[str, list[tuple[str, object]]] = defaultdict(list)
    for path in sorted(lib_dir.glob("chapter*/*.py")):
        if path.name == "__init__.py":
            continue
        module = importlib.import_module(
            f"{lib_dir.name}.{path.parent.name}.{path.stem}"
        )
        exported = getattr(module, "__all__", None)
        names = exported if exported is not None else vars(module)
        for name in names:
            if not name.startswith("_"):
                owners[name].append(
                    (f"{path.parent.name}/{path.name}", getattr(module, name))
                )
    return {
        name: [where for where, _ in items]
        for name, items in owners.items()
        if any(obj is not items[0][1] for _, obj in items)
    }
