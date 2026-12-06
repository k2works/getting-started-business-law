---
type: Article
title: "第 9 章: リポジトリと集計で株主総会の決議を判定する"
description: "株主総会の決議（普通決議・特別決議・特殊決議）と少数株主権を題材に、割合の基準を分数で比べるドメインモデルと、表を結合して株主名簿を組み立てるリポジトリを作る。"
tags: [article,business-law-programming,python]
status: draft
generated: { by: claude-code, at: 2026-12-05T00:00:00Z }
---

# 第 9 章: リポジトリと集計で株主総会の決議を判定する

## 9.1 この章の地図

第 8 章では、株主名簿を 3 つの表にしました。この章では、その表を使って、**株主総会の決議が成立するか** を判定します。決議の規則は「出席した議決権の過半数」「3 分の 2 以上」のような **割合** で書かれています。割合を正しく比べるために分数を使い、表とドメインモデルのあいだを **リポジトリ** でつなぎます。

| 項目 | 内容 |
| :--- | :--- |
| 経営法務の題材 | 株主総会の決議（普通決議・特別決議・特殊決議。定足数と賛成の割合）、決議事項と決議の種類、少数株主権（招集の請求・議題の提案）の持株の要件 |
| 新しく使う Python | `fractions.Fraction`、`typing.Protocol`、SQL の `JOIN` と `GROUP BY` |
| 新しく使うモデリング | リポジトリ（ドメインモデルとデータモデルの橋渡し）、集計のクエリ |
| 完成形 | 値オブジェクト `Threshold`「割合の基準」・`Ballot`「議決権の行使」、列挙型 `ResolutionKind`「決議の種類」・`Matter`「決議事項」・`MinorityRight`「少数株主権」、`is_passed`・`has_right`、`ShareholderRegister`「株主名簿」と 2 つのリポジトリ、`votes_by_kind` |
| ファイル | 実装: `lib/chapter09/resolution.py`・`lib/chapter09/repository.py`／テスト: `test/chapter09/`（自分で書くときは `practice/chapter09/`） |
| 前提 | 第 3 章（値が組の列挙型）、第 8 章（株主名簿の表） |

### 用語とコードの対応

| 経営法務の言葉 | 意味 | コードの名前 |
| :--- | :--- | :--- |
| 定足数 | 決議をするのに、出席していなければならない議決権の割合 | `ResolutionKind.quorum` |
| 普通決議 | 議決権の過半数を持つ株主が出席し、出席した議決権の過半数で決める | `ResolutionKind.ORDINARY` |
| 特別決議 | 定足数は普通決議と同じで、出席した議決権の 3 分の 2 以上で決める | `ResolutionKind.SPECIAL` |
| 特殊決議 | 株主の頭数の半数以上で、かつ全体の議決権の 3 分の 2 以上で決める | `ResolutionKind.EXTRA_SPECIAL` |
| 少数株主権 | 一定の割合以上の議決権を持つ株主だけが使える権利 | `MinorityRight`、`has_right` |
| リポジトリ | ドメインモデルのオブジェクトを、保存の方法を隠して取り出す窓口 | `ShareholderRepository` |

## 9.2 予想する

架空技研の議決権は全部で 1,000 個です（第 8 章）。株主ごとの議決権は、S1 が 300、S2 が 200、S3 が 150、S4 が 120、S5 が 80、S6 が 70、S7 が 50、S8 が 30 です。

1. S1・S2・S3・S5 が出席し、S1 と S3 が賛成しました。普通決議は成立しますか。特別決議はどうですか
2. S1 と S2 だけが出席し、2 人とも賛成しました。普通決議は成立しますか
3. 株式の譲渡制限を設ける定款の変更（特殊決議）に、S1〜S4 の 4 人が賛成し、残りの 4 人は欠席しました。成立しますか。賛成が S1〜S3 の 3 人なら、どうですか
4. S8 は、議決権の 3% を持っています。架空技研は公開会社ではありません（第 10 章）。S8 が株式を持ってから 2 か月しかたっていないとき、取締役に株主総会の招集を請求できますか
5. **図を描く**: 決議の種類（列挙型）と、割合の基準（値オブジェクト）と、議決権の行使（値オブジェクト）のクラス図を描いてください。決議の種類は、定足数と賛成の割合を、割合の基準として持ちます

図の枠の例です。

<!-- diagram: manual -->
```plantuml
@startuml
hide empty members
enum "?「決議の種類」" as Kind
class "?「割合の基準」" as Threshold
class "?「議決権の行使」" as Ballot
@enduml
```

## 9.3 株主総会の決議

### 決議の 3 つの種類

株主総会の決議の要件は、会社法 第 309 条に書かれています（2026 年 12 月 5 日に、会社法の条文で確かめました）。

| 決議 | 定足数 | 賛成 | 条文 |
| :--- | :--- | :--- | :--- |
| 普通決議 | 議決権を行使できる株主の議決権の **過半数** が出席 | 出席した議決権の **過半数** | 第 309 条 第 1 項 |
| 特別決議 | 同じ（定款で 3 分の 1 以上まで下げられる） | 出席した議決権の **3 分の 2 以上** | 第 309 条 第 2 項 |
| 特殊決議 | — | 議決権を行使できる株主の **半数以上**（頭数）で、かつ、その株主の議決権の **3 分の 2 以上** | 第 309 条 第 3 項 |

- 普通決議の定足数は、定款で変えられます（第 309 条 第 1 項の「定款に別段の定めがある場合を除き」）。ただし、役員の選任と解任の決議は、定足数を 3 分の 1 未満にできません（第 341 条）
- 特殊決議の賛成は、**出席した議決権ではなく、全体の議決権** で割ります。欠席は、反対と同じ効果になります
- 第 309 条 第 4 項には、さらに厳しい決議（総株主の半数以上で、総株主の議決権の 4 分の 3 以上）があります。この章のモデルでは扱いません

### 決議事項と決議の種類

どの事項を、どの決議で決めるかは、事項ごとに条文で決まっています。

| 決議事項 | 決議 | 条文 |
| :--- | :--- | :--- |
| 取締役の選任・解任、監査役の選任 | 普通決議 | 第 329 条・第 339 条・第 341 条 |
| 監査役の解任 | 特別決議 | 第 309 条 第 2 項 第 7 号（第 343 条 第 4 項で第 341 条を外す） |
| 計算書類の承認 | 普通決議 | 第 438 条 第 2 項 |
| 定款の変更、合併契約の承認 | 特別決議 | 第 309 条 第 2 項 第 11 号・第 12 号 |
| 株式の譲渡制限を設ける定款の変更 | 特殊決議 | 第 309 条 第 3 項 第 1 号 |

監査役は、取締役を監査する役目なので、取締役より解任しにくくしてあります。

### 少数株主権

一部の権利は、議決権を一定の割合以上持つ株主だけが使えます。

| 権利 | 議決権の要件 | 保有の期間（公開会社） | 条文 |
| :--- | :--- | :--- | :--- |
| 株主総会の招集の請求 | 全体の **100 分の 3 以上** | 6 か月前から引き続き | 第 297 条 |
| 議題の提案（取締役会を置く会社） | 全体の **100 分の 1 以上** か **300 個以上** | 6 か月前から引き続き | 第 303 条 第 2 項 |

公開会社でない会社では、保有の期間を問いません（第 297 条 第 2 項、第 303 条 第 3 項）。割合と期間は、定款で株主に有利に（低く・短く）できます。

### 「過半数」と「以上」を分数で比べる

「過半数」はちょうど半分を **含まず**、「以上」はその数を **含みます**。議決権 1,000 個のうち 500 個は過半数ではなく、2/3 以上かは 667 個から当てはまります。小数（`2 / 3` は 0.6666… で、どこかで丸めた値）で比べると、ちょうど 2/3 の比較が、丸めの誤差で逆転することがあります。Python の **`fractions.Fraction`** は、分数を割り算せずに、分子と分母のまま持ちます。`Fraction(2, 3) == Fraction(666, 999)` は `True` で、ちょうどの比較を誤りません。

## 9.4 ドメインモデル

### Red: 割合の基準のテストを書く

割合の基準を、割合（分数）と「含むか」の組の **値オブジェクト** にします。`practice/chapter09/test_resolution.py` に書きます。

<!-- replay: set practice/chapter09/test_resolution.py -->
```python
from fractions import Fraction

import pytest

from practice.chapter09.resolution import MAJORITY, TWO_THIRDS, Threshold


def test_過半数はちょうど半分を含まない() -> None:
    assert MAJORITY.is_met(501, 1000) is True
    assert MAJORITY.is_met(500, 1000) is False
    assert MAJORITY.is_met(1, 1) is True


def test_3分の2以上はちょうど3分の2を含む() -> None:
    assert TWO_THIRDS.is_met(2, 3) is True
    assert TWO_THIRDS.is_met(666, 1000) is False
    assert TWO_THIRDS.is_met(667, 1000) is True


def test_全体が0の割合は判定できない() -> None:
    with pytest.raises(ValueError, match="全体"):
        Threshold(Fraction(1, 2), inclusive=True).is_met(0, 0)
```

<!-- replay: run -->
```text
ModuleNotFoundError
```

### Green: 分数で比べる

<!-- replay: set practice/chapter09/resolution.py -->
```python
from dataclasses import dataclass
from enum import Enum
from fractions import Fraction


@dataclass(frozen=True)
class Threshold:
    """割合の基準"""

    ratio: Fraction
    inclusive: bool  # True は「以上」、False は「を超える」

    def is_met(self, part: int, whole: int) -> bool:
        if whole <= 0:
            raise ValueError("全体は 1 以上でなければならない")
        share = Fraction(part, whole)
        return share >= self.ratio if self.inclusive else share > self.ratio


MAJORITY = Threshold(Fraction(1, 2), inclusive=False)  # 過半数
HALF_OR_MORE = Threshold(Fraction(1, 2), inclusive=True)  # 半数以上
TWO_THIRDS = Threshold(Fraction(2, 3), inclusive=True)  # 3 分の 2 以上
```

<!-- replay: run -->
```text
3 passed
```

`Fraction(part, whole)` は、割り算をせずに分数を作ります。`inclusive` が `True` なら「以上」（`>=`）、`False` なら「を超える」（`>`）です。過半数は「2 分の 1 を超える」なので、`MAJORITY` は `inclusive=False` です。

### Red: 決議の成否のテストを書く

議決権の行使（何個持ち、出席したか、賛成したか）を値オブジェクトにし、決議の種類と行使の並びから、成否を判定します。`import` の行を書き換えて、テストを足します。

<!-- replay: imports practice/chapter09/test_resolution.py -->
```python
from fractions import Fraction

import pytest

from practice.chapter09.resolution import (
    MAJORITY,
    TWO_THIRDS,
    Ballot,
    ResolutionKind,
    Threshold,
    is_passed,
)

ORDINARY = ResolutionKind.ORDINARY
SPECIAL = ResolutionKind.SPECIAL
```

<!-- replay: add practice/chapter09/test_resolution.py -->
```python
def test_欠席した株主は賛成できない() -> None:
    with pytest.raises(ValueError, match="欠席"):
        Ballot(votes=10, present=False, in_favor=True)


def test_出席が過半数で賛成が出席の過半数なら普通決議は成立する() -> None:
    ballots = [Ballot(300, True, True), Ballot(300, True), Ballot(400, False)]
    assert is_passed(ORDINARY, ballots) is False
    ballots = [Ballot(301, True, True), Ballot(299, True), Ballot(400, False)]
    assert is_passed(ORDINARY, ballots) is True


def test_出席がちょうど半分なら定足数に足りない() -> None:
    ballots = [Ballot(500, True, True), Ballot(500, False)]
    assert is_passed(ORDINARY, ballots) is False
    assert is_passed(SPECIAL, ballots) is False


def test_特別決議は出席の3分の2以上の賛成が要る() -> None:
    ballots = [Ballot(400, True, True), Ballot(200, True), Ballot(400, False)]
    assert is_passed(ORDINARY, ballots) is True
    assert is_passed(SPECIAL, ballots) is True
    ballots = [Ballot(399, True, True), Ballot(201, True), Ballot(400, False)]
    assert is_passed(SPECIAL, ballots) is False
```

<!-- replay: run -->
```text
ImportError: cannot import name 'Ballot'
```

### Green: 決議の種類に基準を持たせる

決議の種類を、値が組の列挙型（第 3 章）にし、定足数・賛成・頭数の 3 つの基準を持たせます。末尾に足します。

<!-- replay: add practice/chapter09/resolution.py -->
```python
class ResolutionKind(Enum):
    """決議の種類"""

    ORDINARY = ("普通決議", MAJORITY, MAJORITY, None)
    SPECIAL = ("特別決議", MAJORITY, TWO_THIRDS, None)
    EXTRA_SPECIAL = ("特殊決議", None, TWO_THIRDS, HALF_OR_MORE)

    def __init__(
        self,
        label: str,
        quorum: Threshold | None,
        approval: Threshold,
        heads: Threshold | None,
    ) -> None:
        self.label = label
        self.quorum = quorum  # 出席した議決権 / 全体の議決権
        self.approval = approval  # 賛成の議決権 / 出席（特殊決議は全体）の議決権
        self.heads = heads  # 賛成した株主の数 / 議決権のある株主の数


@dataclass(frozen=True)
class Ballot:
    """議決権の行使"""

    votes: int
    present: bool
    in_favor: bool = False

    def __post_init__(self) -> None:
        if self.in_favor and not self.present:
            raise ValueError("欠席した株主は賛成できない")


def is_passed(kind: ResolutionKind, ballots: list[Ballot]) -> bool:
    """株主総会の決議が成立するか。"""
    total = sum(b.votes for b in ballots)
    if total == 0:
        raise ValueError("議決権のある株主がいない")
    favor = sum(b.votes for b in ballots if b.in_favor)
    if kind.heads is not None:
        voters = [b for b in ballots if b.votes > 0]
        heads = sum(1 for b in voters if b.in_favor)
        return kind.heads.is_met(heads, len(voters)) and kind.approval.is_met(
            favor, total
        )
    assert kind.quorum is not None
    present = sum(b.votes for b in ballots if b.present)
    return kind.quorum.is_met(present, total) and kind.approval.is_met(favor, present)
```

<!-- replay: run -->
```text
7 passed
```

- **規則の違いを、値の違いにする**: 普通決議と特別決議は、`approval` が `MAJORITY` か `TWO_THIRDS` かだけが違います。判定の関数は 1 つで、決議の種類が持つ基準を使い分けます
- **特殊決議は、別の数え方**: `heads` を持つ決議は、賛成した株主の頭数を数え、賛成の議決権を **全体** で割ります。議決権が 0 個の株主（単元未満株式だけを持つ株主）は、頭数に入れません
- `assert kind.quorum is not None` は、型の検査（mypy）に「ここでは定足数がある」と伝える行です。`heads` を持たない決議は、必ず定足数を持ちます

完成形のテストには、ここまでの 7 件に加えて、特殊決議の頭数と全体の割合、決議事項の表、少数株主権（全体が 0 ならエラー）のテストがあります。この 2 つは、第 3 章と同じ「列挙型 + 表」と、ここまでと同じ「割合の比較」なので、完成形（`lib/chapter09/resolution.py`）を読みます。

- 決議事項は列挙型 `Matter` にし、9.3 節の表を `dict` の `RESOLUTION_FOR`（決議事項 → 決議の種類）にしました
- 少数株主権は列挙型 `MinorityRight` の値に割合と個数の基準を持たせ、`has_right` で、公開会社なら保有の期間（`HOLDING_MONTHS` = 6 か月）を先に調べてから、個数、割合の順に調べます。議題の提案は「100 分の 1 以上 **か** 300 個以上」なので、どちらかに当たれば使えます

## 9.5 データモデル

### リポジトリ

第 8 章では、表から株式の数を取り出して、議決権の数を計算しました。決議の判定には、株主ごとの議決権の並び（**株主名簿**）が要ります。株主名簿を、表の形を知らない値オブジェクトにし、表から組み立てる役目を **リポジトリ** に任せます。

リポジトリの **インターフェース**（`ShareholderRepository`。Python では `typing.Protocol` で書く）は、「会社の名前を渡すと、株主名簿を返す」ことだけを決めます。実装は、テストや例で使う **メモリ** の実装と、SQLite の表から組み立てる実装の 2 つです。ドメインモデル（`ShareholderRegister`）は、表の名前も SQL も知りません。

### JOIN で表をつなぐ

株主名簿には、株主の記号（`shareholder` の表）、株式の数（`shareholding` の表）、単元株式数（`company` の表）が要ります。3 つの表を **`JOIN`** でつなぎます。`JOIN 表 ON 条件` は、条件に合う行どうしを横につないだ行を作ります。外部キー（`shareholding.company_id`）と、指される主キー（`company.id`）が等しいことを条件にします（下の `FIND_HOLDINGS`）。

### Red: 株主名簿とリポジトリのテストを書く

`practice/chapter09/test_repository.py` に書きます。第 8 章の表と共通データは、完成形の `lib/chapter08/` を使います。

<!-- replay: set practice/chapter09/test_repository.py -->
```python
import pytest

from lib.chapter08.shareholders import connect, load_sample
from practice.chapter09.repository import (
    Holding,
    InMemoryShareholderRepository,
    ShareholderRegister,
    ShareholderRepository,
    SqliteShareholderRepository,
    votes_by_kind,
)
from practice.chapter09.resolution import Ballot, ResolutionKind, is_passed

REGISTER = ShareholderRegister(
    "架空技研", (Holding("S1", 300), Holding("S2", 200), Holding("S3", 500))
)


def test_株主名簿は議決権の合計を求める() -> None:
    assert REGISTER.total_votes() == 1000


def test_株主名簿から出席と賛成の株主を選んで議決権の行使を作る() -> None:
    ballots = REGISTER.ballots(present={"S1", "S2"}, in_favor={"S1"})
    assert ballots == [Ballot(300, True, True), Ballot(200, True), Ballot(500, False)]


def test_SQLiteのリポジトリは表を結合して株主名簿を作る() -> None:
    connection = connect()
    load_sample(connection)
    repository: ShareholderRepository = SqliteShareholderRepository(connection)
    register = repository.find("架空技研")
    assert register.holdings[0] == Holding("S1", 300)
    assert register.holdings[-1] == Holding("S8", 30)
    assert register.total_votes() == 1000
    ballots = register.ballots(present={"S1", "S2", "S3"}, in_favor={"S1", "S3"})
    assert is_passed(ResolutionKind.ORDINARY, ballots) is True


def test_個人と法人ごとの議決権の合計を集計する() -> None:
    connection = connect()
    load_sample(connection)
    assert votes_by_kind(connection, company_id=1) == {"個人": 630, "法人": 370}
```

<!-- replay: run -->
```text
ModuleNotFoundError
```

### Green: 株主名簿と 2 つのリポジトリ

<!-- replay: set practice/chapter09/repository.py -->
```python
import sqlite3
from dataclasses import dataclass
from typing import Protocol

from lib.chapter08.shareholders import voting_rights
from practice.chapter09.resolution import Ballot


@dataclass(frozen=True)
class Holding:
    """株主の議決権"""

    shareholder: str
    votes: int


@dataclass(frozen=True)
class ShareholderRegister:
    """株主名簿"""

    company: str
    holdings: tuple[Holding, ...]

    def total_votes(self) -> int:
        return sum(h.votes for h in self.holdings)

    def ballots(self, present: set[str], in_favor: set[str]) -> list[Ballot]:
        unknown = sorted((present | in_favor) - {h.shareholder for h in self.holdings})
        if unknown:
            raise ValueError(f"名簿にない株主: {', '.join(unknown)}")
        return [
            Ballot(h.votes, h.shareholder in present, h.shareholder in in_favor)
            for h in self.holdings
        ]


class ShareholderRepository(Protocol):
    """株主名簿のリポジトリ"""

    def find(self, company: str) -> ShareholderRegister: ...


class InMemoryShareholderRepository(ShareholderRepository):
    """株主名簿のリポジトリ（メモリ）"""

    def __init__(self, registers: list[ShareholderRegister]) -> None:
        self._registers = {r.company: r for r in registers}

    def find(self, company: str) -> ShareholderRegister:
        if company not in self._registers:
            raise LookupError(f"会社 {company} はない")
        return self._registers[company]


FIND_HOLDINGS = """
SELECT shareholder.code, shareholding.shares, company.share_unit
FROM company
JOIN shareholding ON shareholding.company_id = company.id
JOIN shareholder ON shareholder.id = shareholding.shareholder_id
WHERE company.name = ?
ORDER BY shareholder.code
"""


class SqliteShareholderRepository(ShareholderRepository):
    """株主名簿のリポジトリ（SQLite）"""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection

    def find(self, company: str) -> ShareholderRegister:
        found = self._connection.execute(
            "SELECT id FROM company WHERE name = ?", (company,)
        ).fetchone()
        if found is None:
            raise LookupError(f"会社 {company} はない")
        rows = self._connection.execute(FIND_HOLDINGS, (company,)).fetchall()
        holdings = tuple(
            Holding(code, voting_rights(shares, unit)) for code, shares, unit in rows
        )
        return ShareholderRegister(company, holdings)


VOTES_BY_KIND = """
SELECT shareholder.kind, SUM(shareholding.shares / company.share_unit)
FROM shareholding
JOIN shareholder ON shareholder.id = shareholding.shareholder_id
JOIN company ON company.id = shareholding.company_id
WHERE shareholding.company_id = ?
GROUP BY shareholder.kind
ORDER BY shareholder.kind
"""


def votes_by_kind(connection: sqlite3.Connection, company_id: int) -> dict[str, int]:
    """株主の種類（個人・法人）ごとの議決権の合計を、SQL の集計で求める。"""
    return dict(connection.execute(VOTES_BY_KIND, (company_id,)).fetchall())
```

<!-- replay: run -->
```text
11 passed
```

読みどころは、次の 4 つです。

- **`Protocol` を明示して継承する**: `class SqliteShareholderRepository(ShareholderRepository)` と書くと、メソッドの名前や型を間違えたときに、mypy が教えてくれます。テストでは、変数を `ShareholderRepository` 型にして、どちらの実装も同じ窓口で使えることを確かめています
- **議決権の計算は、ここでもドメインモデル**: SQL は株式の数と単元株式数を取り出すだけで、議決権の数は第 8 章の `voting_rights` で求めます
- **ない会社と、株主のいない会社を分ける**: `JOIN` の結果が空なのは、会社がないときも、株主がいないときもあります。先に会社の表を調べて、ない会社だけをエラーにします
- **`GROUP BY` で集計する**: `votes_by_kind` は、株主の種類ごとに行をまとめ、`SUM` で議決権を合計します。何人の株主がいても、データベースが返すのは種類の数（2 行）だけです。集計のクエリは数を求めるところまでにし、「過半数か」のような判定はドメインモデルの `Threshold` に任せます

`votes_by_kind` の `shares / company.share_unit` は、SQL の整数どうしの割り算（商）で、`voting_rights` と同じ計算を SQL に書いています。集計を 1 回の問い合わせで済ませるための重複で、規則を変えるときは 2 か所を直します（第 8 章の練習問題の交互）。

完成形のテストには、ここまでの 4 件に加えて、メモリのリポジトリ、名簿にない株主の出席と賛成、ない会社と株主のいない会社のテストがあります。章全体のテストは次のとおりです。

```bash
uv run pytest test/chapter09
```

```text
24 passed
```

### 予想の答え合わせ

次の内容を `practice/chapter09/answer.py` に保存して、`uv run python -m practice.chapter09.answer` で実行します。

```python
from lib.chapter08.shareholders import connect, load_sample
from lib.chapter09.repository import SqliteShareholderRepository, votes_by_kind
from lib.chapter09.resolution import MinorityRight, ResolutionKind, has_right, is_passed

ORDINARY = ResolutionKind.ORDINARY
SPECIAL = ResolutionKind.SPECIAL
EXTRA = ResolutionKind.EXTRA_SPECIAL
connection = connect()
load_sample(connection)
register = SqliteShareholderRepository(connection).find("架空技研")
q1 = register.ballots(present={"S1", "S2", "S3", "S5"}, in_favor={"S1", "S3"})
print(is_passed(ORDINARY, q1), is_passed(SPECIAL, q1))
q2 = register.ballots(present={"S1", "S2"}, in_favor={"S1", "S2"})
print(is_passed(ORDINARY, q2))
four = {"S1", "S2", "S3", "S4"}
three = {"S1", "S2", "S3"}
print(
    is_passed(EXTRA, register.ballots(four, four)),
    is_passed(EXTRA, register.ballots(three, three)),
)
call = MinorityRight.CALL_MEETING
print(
    has_right(call, 30, 1000, months_held=2, public=False),
    has_right(call, 30, 1000, months_held=2, public=True),
)
print(votes_by_kind(connection, company_id=1))
```

```text
True False
False
True False
True False
{'個人': 630, '法人': 370}
```

- 1 つ目の問い: 出席は 730 個で、過半数（500 を超える）です。賛成は 450 個で、出席の 450/730 ≒ 61.6% です。普通決議は成立し、特別決議（2/3 以上）は成立しません
- 2 つ目の問い: 出席は 500 個で、ちょうど半分です。過半数ではないので、定足数に足りず、全員が賛成しても成立しません
- 3 つ目の問い: 4 人なら、頭数は 4/8 でちょうど半数（半数 **以上** なので足りる）、議決権は 770/1000 で 2/3 以上です。成立します。3 人なら、頭数が 3/8 で足りません
- 4 つ目の問い: 30/1000 はちょうど 3% で、100 分の 3 **以上** に当たります。公開会社でない架空技研では保有の期間を問わないので、請求できます。公開会社なら、6 か月に足りないので、できません

クラス図は、完成した実装から生成したものです。手で描いた図と見比べてください。

<!-- diagram: ch09-resolution -->
```plantuml
@startuml
title 株主総会の決議（第 9 章）
hide empty members
enum "ResolutionKind「決議の種類」" as ResolutionKind {
  ORDINARY「普通決議」
  SPECIAL「特別決議」
  EXTRA_SPECIAL「特殊決議」
}
class "Threshold「割合の基準」" as Threshold {
  + ratio: Fraction
  + inclusive: bool
  + is_met(part: int, whole: int): bool
}
class "Ballot「議決権の行使」" as Ballot {
  + votes: int
  + present: bool
  + in_favor: bool
}
enum "Matter「決議事項」" as Matter {
  ELECT_DIRECTOR「取締役の選任」
  DISMISS_DIRECTOR「取締役の解任」
  DISMISS_AUDITOR「監査役の解任」
  APPROVE_STATEMENTS「計算書類の承認」
  AMEND_ARTICLES「定款の変更」
  MERGER「合併契約の承認」
  RESTRICT_TRANSFER「株式の譲渡制限を設ける定款の変更」
}
enum "MinorityRight「少数株主権」" as MinorityRight {
  CALL_MEETING「株主総会の招集の請求」
  PROPOSE_AGENDA「議題の提案」
}
@enduml
```

見比べる観点です。

- **決議の種類は、基準を属性に持つ**: 図の列挙型には値の名前だけが出ますが、それぞれの値が `quorum`・`approval`・`heads` の 3 つの基準を持ちます（コードの `__init__`）。決議を足すときは、値を 1 つ足し、判定の関数を変えずに済むかを考えます
- **議決権の行使は、株主を知らない**: `Ballot` は、議決権の数と出席・賛成だけを持ちます。誰の行使かは、株主名簿が知っています

リポジトリの図です。

<!-- diagram: ch09-repository -->
```plantuml
@startuml
title 株主名簿のリポジトリ（第 9 章）
hide empty members
interface "ShareholderRepository「株主名簿のリポジトリ」" as ShareholderRepository {
  + find(company: str): ShareholderRegister
}
class "InMemoryShareholderRepository「株主名簿のリポジトリ（メモリ）」" as InMemoryShareholderRepository {
  + find(company: str): ShareholderRegister
}
class "SqliteShareholderRepository「株主名簿のリポジトリ（SQLite）」" as SqliteShareholderRepository {
  + find(company: str): ShareholderRegister
}
class "ShareholderRegister「株主名簿」" as ShareholderRegister {
  + company: str
  + total_votes(): int
  + ballots(present: set[str], in_favor: set[str]): list[Ballot]
}
class "Holding「株主の議決権」" as Holding {
  + shareholder: str
  + votes: int
}
ShareholderRepository <|.. InMemoryShareholderRepository
ShareholderRepository <|.. SqliteShareholderRepository
ShareholderRegister --> "*" Holding : holdings
@enduml
```

- **実現の矢印（点線の白抜きの三角）**: 2 つのリポジトリが、同じインターフェースを実現しています
- **株主名簿は、議決権の並びを持つ**: 名簿は `Holding` を 0 個以上持ちます。表の `shareholding` の行が、名簿では `Holding` になります。表の 3 つ（会社・株主・保有）が、ドメインモデルでは 1 つの名簿にまとまっています

## 9.6 規則で言うと

1. **割合は分数で比べ、「以上」と「を超える」を値で区別する。** 境界ちょうどのテストを、最初から書く
2. **規則の違いが値だけなら、列挙型の値に持たせる。** 判定の関数は 1 つにする
3. **表とドメインモデルのあいだに、リポジトリを置く。** ドメインモデルは、表の形を知らない
4. **集計のクエリは数までを求め、判定はドメインモデルでする。**

| 混同しやすい点 | モデルの違い |
| :--- | :--- |
| 普通決議と特別決議 | 同じ判定の関数で、賛成の基準が違うだけです（過半数か、3 分の 2 以上か）。定足数は同じです |
| 特別決議と特殊決議 | 特別決議は出席した議決権で割り、特殊決議は全体の議決権で割り、頭数も数えます（`heads` の有無） |
| 過半数と半数以上 | ちょうど半分を含まないか、含むか（`inclusive` が `False` か `True` か） |
| 招集の請求と議題の提案 | 割合の基準（3% と 1%）と、個数の基準（なしと 300 個）が違います |
| リポジトリとテーブル | リポジトリはドメインモデルのオブジェクト（株主名簿）を返し、テーブルは行を返します |

**このモデルが成り立たない場面**: 定款で定足数を変えた会社（普通決議の定足数を外すのは、よくある定め方です）、第 309 条 第 4 項の決議、書面や電磁的方法による議決権の行使、議決権の不統一行使、種類株主総会、累積投票は扱いません。役員の選任の定足数の下限（3 分の 1）も、判定に入れていません。少数株主権は、このほかにも多くあり、権利ごとに割合と期間が違います。

## 9.7 練習問題

| 種類 | 問題 |
| :--- | :--- |
| 想起 | 本文を閉じて、`ResolutionKind` の 3 つの値の基準を書いてください |
| 生成 | 第 309 条 第 4 項の決議（総株主の半数以上で、総株主の議決権の 4 分の 3 以上）の基準 `THREE_QUARTERS` を作り、`Threshold` のテストで、ちょうど 3/4 が当てはまることを確かめてください |
| 交互 | 普通決議の定足数を、定款で「なし」にした会社があります。`ResolutionKind` の値を変えずに、この会社の判定をするには、どこを変えますか |
| 図 | 予想の問い 2（S1 と S2 だけが出席）の名簿のうち、S1 と S2 の `Holding` を、株主名簿のオブジェクト図に描いてください |

??? note "解答（先に自分で取り組んでから、開いてください）"

    **想起**: 普通決議は（過半数, 過半数, なし）、特別決議は（過半数, 3 分の 2 以上, なし）、特殊決議は（なし, 3 分の 2 以上, 半数以上）です。

    **生成**:

    ```python
    THREE_QUARTERS = Threshold(Fraction(3, 4), inclusive=True)


    def test_4分の3以上() -> None:
        assert THREE_QUARTERS.is_met(750, 1000) is True
        assert THREE_QUARTERS.is_met(749, 1000) is False
    ```

    **交互**: `is_passed` に、定足数を差し替える引数（既定値は決議の種類が持つ基準）を足すのが、変更の小さい方法です。会社ごとの定款の定めは、決議の種類（法律の規則）ではなく、会社の属性なので、列挙型の値を変えずに、呼び出す側から渡します。

    **図**: 株主名簿の箱から、`Holding` の箱に矢印を引きます（S3〜S8 は省きます）。

    <!-- diagram: manual -->
    ```plantuml
    @startuml
    object ":ShareholderRegister「株主名簿」" as r {
      company = '架空技研'
    }
    object ":Holding「株主の議決権」" as h1 {
      shareholder = 'S1'
      votes = 300
    }
    object ":Holding「株主の議決権」" as h2 {
      shareholder = 'S2'
      votes = 200
    }
    r --> h1 : holdings
    r --> h2 : holdings
    @enduml
    ```

## 9.8 振り返り

- 予想の 2 で、「全員が賛成したから成立する」と答えませんでしたか。定足数は、賛成の割合より先に調べる条件です
- 「過半数」と「半数以上」を、言葉だけで区別できましたか。テストの境界ちょうどの値を、もう一度読んでください

## 9.9 まとめ

- 決議の 3 つの種類を、定足数・賛成・頭数の基準を持つ列挙型にし、判定の関数を 1 つにした
- 割合を `Fraction` で比べ、「以上」と「を超える」を `Threshold` の `inclusive` で区別した
- 表を `JOIN` でつないで株主名簿を組み立てるリポジトリと、`GROUP BY` で集計するクエリを作った

第 10 章では、会社の分類（公開会社か・大会社か）で必要な機関が決まる **機関設計** を、**制約** と **決定表** で表します。
