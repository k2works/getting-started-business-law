"""記事に載せる UML の図の登録。名前 -> 実装から生成した PlantUML の本文。

記事では、図の直前に `<!-- diagram: 名前 -->` を置く。図を作り直すときは、
`uv run python -m article_tools.render_diagrams` を実行する（記事の図が置き換わる）。
"""

from article_tools.render_diagrams import class_diagram

from lib.chapter01.intellectual_property import IntellectualProperty

DIAGRAMS: dict[str, str] = {
    "ch01-intellectual-property": class_diagram(
        [IntellectualProperty], "知的財産権（第 1 章）"
    ),
}
