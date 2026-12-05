"""図の登録のテスト。図の本文は、article_tools.render_diagrams で生成する。"""

import re

from tools.diagram_registry import DIAGRAMS


def test_図の名前は章の番号で始まる() -> None:
    assert DIAGRAMS
    assert all(re.fullmatch(r"ch\d{2}-[a-z0-9-]+", name) for name in DIAGRAMS)


def test_図はPlantUMLの本文になっている() -> None:
    for body in DIAGRAMS.values():
        assert body.startswith("@startuml\n")
        assert body.endswith("@enduml\n")
