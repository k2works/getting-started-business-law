"""章をまたぐ公開名の重複検査（article_tools/lib_names.py）のテスト。"""

import sys
from collections.abc import Iterator
from pathlib import Path

import pytest

from article_tools.lib_names import conflicting_names, duplicated_names, public_names


def test_モジュールの公開名を取り出す(tmp_path: Path) -> None:
    source = (
        "A = 1\n_B = 2\nD: int = 3\n\ndef f():\n    pass\n\n"
        "class C:\n    pass\n\ndef _g():\n    pass\n"
    )
    module = tmp_path / "m.py"
    module.write_text(source, encoding="utf-8")
    assert public_names(module) == ["A", "D", "f", "C"]


def test_章をまたいで重複した名前を見つける(tmp_path: Path) -> None:
    for chapter, body in (
        ("chapter01", "def f():\n    pass\n"),
        ("chapter02", "def f():\n    pass\n\ndef g():\n    pass\n"),
    ):
        directory = tmp_path / chapter
        directory.mkdir()
        (directory / "__init__.py").write_text("def f():\n    pass\n", encoding="utf-8")
        (directory / "m.py").write_text(body, encoding="utf-8")
    assert duplicated_names(tmp_path) == {"f": ["chapter01/m.py", "chapter02/m.py"]}


def test_重複がなければ空(tmp_path: Path) -> None:
    directory = tmp_path / "chapter01"
    directory.mkdir()
    (directory / "m.py").write_text("def f():\n    pass\n", encoding="utf-8")
    assert duplicated_names(tmp_path) == {}


# ---- conflicting_names: import * が持ち込む名前 ----


def _package(root: Path, name: str, files: dict[str, str]) -> Path:
    """`root/name/chapterNN/m.py` の形で、検査用のパッケージを作る。"""
    package = root / name
    package.mkdir()
    (package / "__init__.py").write_text("", encoding="utf-8")
    for relative, body in files.items():
        path = package / relative
        path.parent.mkdir(exist_ok=True)
        if path.parent != package:
            (path.parent / "__init__.py").touch()
        path.write_text(body, encoding="utf-8")
    return package


@pytest.fixture
def importable(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    """tmp_path を import の探索先にして、終わったら読み込んだモジュールを消す。"""
    monkeypatch.syspath_prepend(str(tmp_path))
    before = set(sys.modules)
    yield tmp_path
    for name in set(sys.modules) - before:
        del sys.modules[name]


def test_別のものを指す同じ名前は_import_した名前でも見つける(importable: Path) -> None:
    package = _package(
        importable,
        "pkg_conflict",
        {
            "chapter01/a.py": "from os.path import join\n",
            "chapter02/b.py": "def join():\n    pass\n",
        },
    )
    assert conflicting_names(package) == {"join": ["chapter01/a.py", "chapter02/b.py"]}


def test_同じものを指す名前は衝突とみなさない(importable: Path) -> None:
    package = _package(
        importable,
        "pkg_same",
        {
            "chapter01/a.py": "from os.path import join\nimport os\n",
            "chapter02/b.py": "from os.path import join\nimport os\n",
        },
    )
    assert conflicting_names(package) == {}


def test_all_があれば_import_で持ち込まれる名前だけを調べる(importable: Path) -> None:
    package = _package(
        importable,
        "pkg_all",
        {
            "chapter01/a.py": '__all__ = ["x"]\nx = 1\nfrom os.path import join\n',
            "chapter02/b.py": "def join():\n    pass\n",
        },
    )
    assert conflicting_names(package) == {}


def test_アンダースコアで始まる名前は調べない(importable: Path) -> None:
    package = _package(
        importable,
        "pkg_private",
        {
            "chapter01/a.py": "_helper = 1\n",
            "chapter02/b.py": "_helper = 2\n",
        },
    )
    assert conflicting_names(package) == {}
