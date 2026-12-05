"""記事の手順を `practice/` で再現して、各段階の出力を記事と照合する。

    uv run python -m tools.replay_article <記事のパス> ...

記事には、サイトに表示されないコメントの目印を書く。目印の直後のコードブロックが対象。

- `<!-- replay: imports パス -->`: ファイルの先頭の import を置き換える
- `<!-- replay: add パス -->`: ファイルの末尾に足す
- `<!-- replay: set パス -->`: ファイル全体を置き換える
- `<!-- replay: run -->`: その章の `practice/` のテストを実行し、直後の出力と照合する

章の `practice/chapterNN/` は、作ってから、終わったら消す。すでにあるときは、
読者の作業を消さないように、何もせずに失敗する。
"""

import re
import shutil
import subprocess
import sys
import textwrap
from dataclasses import dataclass
from pathlib import Path

APP_DIR = Path(__file__).resolve().parents[1]
_STEP = re.compile(r"<!-- replay: (\w+) ?(\S*) -->\n\s*```\w*\n(.*?)\n\s*```", re.S)
_COUNT = re.compile(r"(\d+ failed, )?\d+ passed")
# import の後に続く本文の始まり
_BODY_START = re.compile(r"^(@|def |class |[A-Z_]+ =|[A-Z]\w+ = |# )", re.M)


@dataclass(frozen=True)
class Step:
    mode: str
    path: str
    body: str


def parse_steps(markdown: str) -> list[Step]:
    return [
        Step(m.group(1), m.group(2), textwrap.dedent(m.group(3)).strip("\n"))
        for m in _STEP.finditer(markdown)
    ]


def apply_step(old: str, step: Step) -> str:
    """ファイルの内容 old に、手順を 1 つ適用した内容を返す。"""
    if step.mode == "add" and old:
        return old.rstrip("\n") + "\n\n\n" + step.body + "\n"
    if step.mode == "imports":
        start = _BODY_START.search(old)
        if start:
            return step.body + "\n\n\n" + old[start.start() :].rstrip("\n") + "\n"
    return step.body + "\n"


def run_matches(expected: str, output: str) -> bool:
    """件数は最後の行と一致、エラーは出力に含まれることを求める。"""
    if _COUNT.fullmatch(expected):
        return output.strip().splitlines()[-1].startswith(expected + " in ")
    return expected in output


def _run_tests(chapter: str) -> str:
    command = [sys.executable, "-m", "pytest", f"practice/{chapter}", "-q"]
    result = subprocess.run(
        [*command, "-p", "no:cacheprovider"],
        cwd=APP_DIR,
        capture_output=True,
        text=True,
        check=False,
    )
    return result.stdout


def replay(article: Path) -> list[str]:
    """1 つの記事の手順を再現して、食い違いを返す。"""
    steps = parse_steps(article.read_text(encoding="utf-8"))
    if not any(step.mode == "run" for step in steps):
        return [f"{article.name}: 再現する手順の目印がない"]
    chapter = f"chapter{article.name[:2]}"
    root = APP_DIR / "practice" / chapter
    if root.exists():
        return [f"{root} がすでにある。中身を退避してから実行する"]
    root.mkdir()
    problems = []
    try:
        for number, step in enumerate(steps, start=1):
            if step.mode == "run":
                output = _run_tests(chapter)
                if not run_matches(step.body, output):
                    last = output.strip().splitlines()[-1]
                    problems.append(
                        f"{article.name} 手順 {number}: 記事 {step.body} / 実際 {last}"
                    )
                continue
            target = APP_DIR / step.path
            old = target.read_text(encoding="utf-8") if target.exists() else ""
            target.write_text(apply_step(old, step), encoding="utf-8")
    finally:
        shutil.rmtree(root)
    return problems


def main(argv: list[str]) -> int:
    problems = [p for name in argv for p in replay(Path(name).resolve())]
    if not argv:
        problems = ["記事のパスを指定する"]
    print(f"{'NG' if problems else 'OK'}  記事の手順の再現（{len(argv)} 本）")
    for problem in problems:
        print(f"    {problem}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
