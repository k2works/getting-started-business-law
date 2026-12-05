"""記事の手順を再現する道具（tools/replay_article.py）の、純粋な部分のテスト。"""

from tools.replay_article import Step, apply_step, parse_steps, run_matches

ARTICLE = """\
<!-- replay: imports practice/chapter09/test_a.py -->
```python
from practice.chapter09.a import f
```

説明。

- 箇条書きの中
    <!-- replay: add practice/chapter09/a.py -->
    ```python
    def f() -> int:
        return 1
    ```

<!-- replay: run -->
```text
1 passed
```
"""


def test_目印と直後のコードブロックを順に取り出す() -> None:
    assert [(s.mode, s.path) for s in parse_steps(ARTICLE)] == [
        ("imports", "practice/chapter09/test_a.py"),
        ("add", "practice/chapter09/a.py"),
        ("run", ""),
    ]
    assert parse_steps(ARTICLE)[1].body == "def f() -> int:\n    return 1"


def test_addは空行2つを空けて末尾に足す() -> None:
    assert apply_step("a = 1\n", Step("add", "x", "b = 2")) == "a = 1\n\n\nb = 2\n"
    assert apply_step("", Step("add", "x", "b = 2")) == "b = 2\n"


def test_setは全体を置き換える() -> None:
    assert apply_step("a = 1\n", Step("set", "x", "b = 2")) == "b = 2\n"


def test_importsは先頭のimportだけを置き換える() -> None:
    old = "from a import x\n\n\n# 定数\nY = 1\n\n\ndef test_y() -> None:\n    pass\n"
    new = apply_step(old, Step("imports", "x", "from a import x, z"))
    assert new == (
        "from a import x, z\n\n\n# 定数\nY = 1\n\n\ndef test_y() -> None:\n    pass\n"
    )


def test_件数は一字一句の一致を求める() -> None:
    assert run_matches("2 passed", "..\n2 passed in 0.01s\n")
    assert run_matches("1 failed, 2 passed", "x\n1 failed, 2 passed in 0.01s\n")
    assert not run_matches("2 passed", "1 failed, 2 passed in 0.01s\n")
    assert not run_matches("2 passed", "12 passed in 0.01s\n")


def test_エラーの行は出力に含まれていればよい() -> None:
    assert run_matches("ModuleNotFoundError: x", "E ModuleNotFoundError: x\n1 error\n")
    assert not run_matches("ModuleNotFoundError: x", "1 passed in 0.01s\n")
