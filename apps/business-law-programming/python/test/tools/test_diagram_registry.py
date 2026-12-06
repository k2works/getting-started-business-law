"""図の登録のテスト。図の本文は、article_tools.render_diagrams で生成する。"""

import re

from tools.diagram_registry import DIAGRAMS


def test_図の名前は章の番号で始まる() -> None:
    assert DIAGRAMS
    assert all(re.fullmatch(r"ch\d{2}-[a-z0-9-]+", name) for name in DIAGRAMS)


def test_図はPlantUMLの本文か決定表のMarkdownの表になっている() -> None:
    for body in DIAGRAMS.values():
        is_uml = body.startswith("@startuml\n") and body.endswith("@enduml\n")
        is_table = all(line.startswith("| ") for line in body.splitlines())
        assert is_uml or is_table
