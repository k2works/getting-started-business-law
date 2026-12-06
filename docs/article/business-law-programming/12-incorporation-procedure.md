---
type: Article
title: "第 12 章: 例外とアクティビティ図で株式会社の設立の手続きを進める"
description: "発起設立と募集設立、定款の絶対的記載事項、検査役の調査、定款の認証から設立の登記までを題材に、手続きの順序をアクティビティ図と状態機械図で表し、前提を満たさない手続きを独自の例外で止める。"
tags: [article,business-law-programming,python]
status: draft
generated: { by: claude-code, at: 2026-12-06T00:00:00Z }
---

# 第 12 章: 例外とアクティビティ図で株式会社の設立の手続きを進める

## 12.1 この章の地図

第 3 部では、会社が生まれ、お金を集め、組み替えられる場面を扱います。最初は、株式会社の **設立** です。設立は、定款を作り、公証人の認証を受け、出資を払い込み、役員を選び、登記をする、という **順序のある手続き** です。順序を飛ばしたり、前提を欠いたまま進めたりはできません。

第 5 章では、特許の出願を状態機械にしました。この章では、同じ形に **前提の検査** を足します。表にない遷移だけでなく、「定款に欠けている事項がある」「検査役の調査が済んでいない」といった前提を満たさない遷移を、**独自の例外** で止めます。

| 項目 | 内容 |
| :--- | :--- |
| 経営法務の題材 | 発起設立と募集設立、定款の記載事項（絶対的・相対的・任意的）、変態設立事項と検査役の調査、定款の認証 → 出資の履行 → 役員の選任 → 設立の登記、発行可能株式総数 |
| 新しく使う Python | 独自の例外クラス（`class IncorporationError(Exception)`）、`raise`、`pytest.raises(..., match=...)` |
| 新しく使うモデリング | アクティビティ図（手続きの順と分岐）、前提（ガード）を持つ状態機械 |
| 完成形 | 列挙型 `MandatoryItem`「絶対的記載事項」・`IncorporationMethod`「設立の方法」、値オブジェクト `ArticlesOfIncorporation`「定款」、`IncorporationProcess`「設立の手続き」、`missing_mandatory_items`・`needs_inspection` |
| ファイル | 実装: `lib/chapter12/incorporation.py`／テスト: `test/chapter12/`（自分で書くときは `practice/chapter12/`） |
| 前提 | 第 5 章（状態機械）、第 9 章（決議）、第 10 章（違反の一覧） |

### 用語とコードの対応

| 経営法務の言葉 | 意味 | コードの名前 |
| :--- | :--- | :--- |
| 発起人 | 定款を作り、設立の手続きを進める人 | — |
| 発起設立 | 設立時に発行する株式の全部を、発起人が引き受ける設立 | `IncorporationMethod.PROMOTERS` |
| 募集設立 | 発起人のほかに、株式を引き受ける人を募る設立 | `IncorporationMethod.SUBSCRIPTION` |
| 定款 | 会社の根本の決まり。発起人が作り、全員が署名する | `ArticlesOfIncorporation` |
| 絶対的記載事項 | 定款に書かなければ定款そのものが効力を持たない事項 | `MandatoryItem`、`missing_mandatory_items` |
| 変態設立事項 | 現物出資など、定款に書かなければ効力を生じない事項 | `in_kind_total` |
| 検査役 | 変態設立事項が不当でないかを調べる、裁判所が選ぶ人 | `needs_inspection` |
| 発行可能株式総数 | 会社が発行できる株式の数の上限 | `authorized_shares` |

## 12.2 予想する

1. 発起人が、定款に目的・商号・本店の所在地・発起人の氏名と住所を書きました。設立に際して出資される財産の価額は書き忘れました。この定款は、公証人の認証を受けられますか
2. 発起人の 1 人が、評価額 600 万円の機械を出資します（現物出資）。発起設立の手続きに、どの段階が加わりますか。400 万円の機械ならどうですか
3. 発行可能株式総数を書かないまま、定款の認証を受けました。いつまでに定めればよいですか
4. 公開会社として設立し、発行可能株式総数を 4,000 株、設立時に発行する株式を 999 株にできますか。公開会社でなければどうですか
5. 募集設立で、発起人が出資を払い込んだ後、発起人だけで設立時の取締役を選べますか
6. **図を描く**: 発起設立の手続きを、状態機械図に描いてください。状態は「定款の作成」から「成立」まで、遷移には出来事の名前を付けます

図の枠の例です。

<!-- diagram: manual -->
```plantuml
@startuml
state "定款の作成" as DRAFTED
state "成立" as INCORPORATED
[*] --> DRAFTED
DRAFTED --> INCORPORATED : ?
@enduml
```

## 12.3 設立の手続き

### 発起設立と募集設立

株式会社の設立には、2 つの方法があります（2026 年 12 月 6 日に、会社法の条文で確かめました。以下同じ）。

| 方法 | 株式を引き受ける人 | 役員を選ぶ場 | 条文 |
| :--- | :--- | :--- | :--- |
| 発起設立 | 発起人だけ | 発起人（出資の履行の後） | 第 25 条 第 1 項 第 1 号、第 38 条 |
| 募集設立 | 発起人と、募集に応じた引受人 | 創立総会（引受人も議決権を持つ） | 第 25 条 第 1 項 第 2 号、第 88 条 |

募集設立は、発起人の出資の後に、引受人の払込みと、**創立総会**（引受人も加わる、設立時の株主総会にあたる会議）が入ります。役員の選任は、創立総会で行います。

### 定款の記載事項

定款に書く事項は、効力の違いで 3 つに分かれます。

| 区分 | 書かなかったとき | 例 | 条文 |
| :--- | :--- | :--- | :--- |
| 絶対的記載事項 | 定款そのものが効力を持たない | 目的、商号、本店の所在地、設立に際して出資される財産の価額又はその最低額、発起人の氏名又は名称及び住所 | 第 27 条 |
| 相対的記載事項 | その事項だけが効力を生じない | 変態設立事項（現物出資、財産引受け、発起人の報酬・特別の利益、設立の費用） | 第 28 条 |
| 任意的記載事項 | 定款の外で決めても効力がある | 定時株主総会の時期、事業年度 | 第 29 条 |

- **発行可能株式総数** は、認証の時に書いていなくてもかまいません。会社の成立の時までに、発起人全員の同意で定款を変えて定めます（第 37 条 第 1 項）。この章では、設立の登記の前提にします
- 公開会社は、設立時に発行する株式の総数が、発行可能株式総数の **4 分の 1 を下れません**（第 37 条 第 3 項）。公開会社でなければ、この制限はありません

### 検査役の調査

現物出資などの変態設立事項があると、発起人は、定款の認証の後、裁判所に **検査役** の選任を申し立てます（第 33 条 第 1 項）。財産を高く見積もると、ほかの株主や債権者が損をするからです。

ただし、次の場合は、検査役の調査が要りません（第 33 条 第 10 項）。

1. 現物出資などの財産の価額の総額が **500 万円を超えない** 場合
2. 市場価格のある有価証券で、定款の価額が市場価格を超えない場合
3. 弁護士・公認会計士・税理士などの証明を受けた場合（不動産は、不動産鑑定士の鑑定評価も要る）

この章のモデルでは、1 つ目だけを扱います。500 万円ちょうどは「超えない」ので、調査が要りません。

### 手続きの順序

発起設立の手続きを、アクティビティ図にします。ひし形は分岐、太い棒は前提の検査です。

<!-- diagram: manual -->
```plantuml
@startuml
start
:発起人が定款を作成する（第 26 条）;
if (絶対的記載事項がそろっている？) then (はい)
  :公証人の認証を受ける（第 30 条）;
else (いいえ)
  stop
endif
if (現物出資などが 500 万円を超える？) then (はい)
  :検査役の調査を受ける（第 33 条）;
endif
:発起人が出資を履行する（第 34 条）;
:設立時役員を選任する（第 38 条）;
if (発行可能株式総数を定めた？) then (はい)
  :設立の登記をする;
  :会社の成立（第 49 条）;
else (いいえ)
  stop
endif
stop
@enduml
```

- **定款は、公証人の認証を受けなければ効力を持ちません**（第 30 条 第 1 項）。認証の後は、検査役の調査の結果などの場合を除き、成立の前に変えられません（同条 第 2 項）
- **会社は、本店の所在地で設立の登記をすることで成立します**（第 49 条）。登記の前に、会社は生まれていません
- 成立の後には、税務署などへの届出がありますが、この章では扱いません

アクティビティ図は「どの順に、何をするか」を描き、状態機械図は「今どこにいて、どの出来事で次に進めるか」を描きます。同じ手続きを、コードでは状態機械にして、図の分岐（前提）を遷移の前の検査にします。

## 12.4 ドメインモデル

### Red: 絶対的記載事項のテストを書く

`practice/chapter12/test_incorporation.py` に書きます。

<!-- replay: set practice/chapter12/test_incorporation.py -->
```python
from practice.chapter12.incorporation import (
    ArticlesOfIncorporation,
    MandatoryItem,
    missing_mandatory_items,
)

ALL_ITEMS = frozenset(MandatoryItem)


def test_全部の絶対的記載事項があれば欠けていない() -> None:
    assert missing_mandatory_items(ArticlesOfIncorporation(ALL_ITEMS)) == []


def test_欠けている絶対的記載事項を定義の順に返す() -> None:
    articles = ArticlesOfIncorporation(
        items=ALL_ITEMS - {MandatoryItem.PROMOTERS, MandatoryItem.PURPOSE}
    )
    assert missing_mandatory_items(articles) == [
        MandatoryItem.PURPOSE,
        MandatoryItem.PROMOTERS,
    ]
```

<!-- replay: run -->
```text
ModuleNotFoundError
```

### Green: 定款と絶対的記載事項

<!-- replay: set practice/chapter12/incorporation.py -->
```python
from dataclasses import dataclass, field
from enum import Enum


INSPECTION_EXEMPT_LIMIT = 5_000_000
MIN_ISSUED_RATIO_DENOMINATOR = 4


class MandatoryItem(Enum):
    """絶対的記載事項"""

    PURPOSE = "目的"
    TRADE_NAME = "商号"
    HEAD_OFFICE = "本店の所在地"
    CONTRIBUTION = "設立に際して出資される財産の価額又はその最低額"
    PROMOTERS = "発起人の氏名又は名称及び住所"


@dataclass(frozen=True)
class ArticlesOfIncorporation:
    """定款"""

    items: frozenset[MandatoryItem]
    in_kind_total: int = 0  # 現物出資・財産引受けの財産の価額の総額
    authorized_shares: int | None = None  # 発行可能株式総数
    issued_shares: int = 0  # 設立時発行株式の総数
    public: bool = False


def missing_mandatory_items(articles: ArticlesOfIncorporation) -> list[MandatoryItem]:
    """定款に欠けている絶対的記載事項（定義の順）。"""
    return [item for item in MandatoryItem if item not in articles.items]
```

<!-- replay: run -->
```text
2 passed
```

- **定款は、書かれた事項の集合と、手続きに要る数値を持つ値オブジェクト**: 事項の中身（目的の文言など）は、この章では扱いません。書かれているかどうかだけを持ちます
- **欠けている事項は、列挙型の定義の順に返す**: `for item in MandatoryItem` は、定義の順に値を返します。集合の差（`-`）では順がそろわないので、使いません
- 数値の定数は、後の Green で使います。条文の番号をコメントに残します

### Red: 手続きのテストを書く

`import` の行を書き換えて、テストを足します。

<!-- replay: imports practice/chapter12/test_incorporation.py -->
```python
import pytest

from practice.chapter12.incorporation import (
    ArticlesOfIncorporation,
    IncorporationError,
    IncorporationEvent,
    IncorporationMethod,
    IncorporationProcess,
    IncorporationState,
    MandatoryItem,
    missing_mandatory_items,
    needs_inspection,
)

E = IncorporationEvent
S = IncorporationState
ALL_ITEMS = frozenset(MandatoryItem)
COMPLETE = ArticlesOfIncorporation(
    items=ALL_ITEMS, authorized_shares=4000, issued_shares=1000
)
```

<!-- replay: add practice/chapter12/test_incorporation.py -->
```python
def test_発起設立は認証から登記まで進んで成立する() -> None:
    process = IncorporationProcess(IncorporationMethod.PROMOTERS, COMPLETE)
    for event in [E.NOTARIZE, E.PAY_IN, E.ELECT_OFFICERS, E.REGISTER]:
        process.fire(event)
    assert process.state is S.INCORPORATED
    assert process.history == [E.NOTARIZE, E.PAY_IN, E.ELECT_OFFICERS, E.REGISTER]


def test_絶対的記載事項が欠けた定款は認証できない() -> None:
    articles = ArticlesOfIncorporation(items=ALL_ITEMS - {MandatoryItem.TRADE_NAME})
    process = IncorporationProcess(IncorporationMethod.PROMOTERS, articles)
    with pytest.raises(IncorporationError, match="絶対的記載事項がない: 商号"):
        process.fire(E.NOTARIZE)
    assert process.state is S.DRAFTED
    assert process.history == []


def test_検査役の調査の前に出資の履行はできない() -> None:
    articles = ArticlesOfIncorporation(
        ALL_ITEMS, 6_000_000, authorized_shares=4000, issued_shares=1000
    )
    process = IncorporationProcess(IncorporationMethod.PROMOTERS, articles)
    process.fire(E.NOTARIZE)
    with pytest.raises(IncorporationError, match="検査役の調査が済んでいない"):
        process.fire(E.PAY_IN)
    process.fire(E.INSPECT)
    assert process.fire(E.PAY_IN) is S.PAID_IN
```

<!-- replay: run -->
```text
ImportError: cannot import name 'IncorporationError'
```

### Green: 前提を検査する状態機械

末尾に足します。

<!-- replay: add practice/chapter12/incorporation.py -->
```python
class IncorporationState(Enum):
    """設立の手続きの状態"""

    DRAFTED = "定款の作成"
    NOTARIZED = "認証済み"
    INSPECTED = "調査済み"
    PAID_IN = "出資済み"
    SUBSCRIBED = "払込み済み"
    OFFICERS_ELECTED = "役員の選任済み"
    INCORPORATED = "成立"


class IncorporationEvent(Enum):
    """設立の手続きの出来事"""

    NOTARIZE = "定款の認証"
    INSPECT = "検査役の調査"
    PAY_IN = "発起人の出資の履行"
    SUBSCRIBE = "引受人の払込み"
    ELECT_OFFICERS = "設立時役員の選任"
    ORGANIZATIONAL_MEETING = "創立総会"
    REGISTER = "設立の登記"


_S = IncorporationState
_E = IncorporationEvent
PROMOTER_TRANSITIONS: dict[_S, dict[_E, _S]] = {
    _S.DRAFTED: {_E.NOTARIZE: _S.NOTARIZED},
    _S.NOTARIZED: {_E.INSPECT: _S.INSPECTED, _E.PAY_IN: _S.PAID_IN},
    _S.INSPECTED: {_E.PAY_IN: _S.PAID_IN},
    _S.PAID_IN: {_E.ELECT_OFFICERS: _S.OFFICERS_ELECTED},
    _S.OFFICERS_ELECTED: {_E.REGISTER: _S.INCORPORATED},
}
SUBSCRIPTION_TRANSITIONS: dict[_S, dict[_E, _S]] = {
    **PROMOTER_TRANSITIONS,
    _S.PAID_IN: {_E.SUBSCRIBE: _S.SUBSCRIBED},
    _S.SUBSCRIBED: {_E.ORGANIZATIONAL_MEETING: _S.OFFICERS_ELECTED},
}


class IncorporationMethod(Enum):
    """設立の方法"""

    PROMOTERS = ("発起設立", PROMOTER_TRANSITIONS)
    SUBSCRIPTION = ("募集設立", SUBSCRIPTION_TRANSITIONS)

    def __init__(self, label: str, transitions: dict[_S, dict[_E, _S]]) -> None:
        self.label = label
        self.transitions = transitions


class IncorporationError(Exception):
    """設立の手続きの前提を満たさない"""


def needs_inspection(articles: ArticlesOfIncorporation) -> bool:
    """検査役の調査が要るか（専門家の証明などの例外は扱わない）。"""
    return articles.in_kind_total > INSPECTION_EXEMPT_LIMIT


@dataclass
class IncorporationProcess:
    """設立の手続き"""

    method: IncorporationMethod
    articles: ArticlesOfIncorporation
    state: IncorporationState = IncorporationState.DRAFTED
    history: list[IncorporationEvent] = field(default_factory=list)

    def fire(self, event: IncorporationEvent) -> IncorporationState:
        next_state = self.method.transitions.get(self.state, {}).get(event)
        if next_state is None:
            raise IncorporationError(f"{self.state.value}で{event.value}はできない")
        self._check(event)
        self.history.append(event)
        self.state = next_state
        return next_state

    def _check(self, event: IncorporationEvent) -> None:
        if event is _E.NOTARIZE:
            missing = missing_mandatory_items(self.articles)
            if missing:
                names = "、".join(item.value for item in missing)
                raise IncorporationError(f"絶対的記載事項がない: {names}")
        if event is _E.PAY_IN and self.state is _S.NOTARIZED:
            if needs_inspection(self.articles):
                raise IncorporationError("検査役の調査が済んでいない")
        if event is _E.REGISTER:
            self._check_authorized_shares()

    def _check_authorized_shares(self) -> None:
        authorized = self.articles.authorized_shares
        if authorized is None:
            raise IncorporationError("発行可能株式総数を定めていない")
        issued = self.articles.issued_shares
        if self.articles.public and issued * MIN_ISSUED_RATIO_DENOMINATOR < authorized:
            raise IncorporationError("設立時発行株式が発行可能株式総数の 4 分の 1 未満")
```

<!-- replay: run -->
```text
5 passed
```

- **遷移の表は、第 5 章と同じ形**: `{状態: {出来事: 次の状態}}` です。募集設立の表は、発起設立の表を `**` で写し、出資済みからの行を置き換え、払込み済みの行を足して作ります
- **設立の方法が、遷移の表を持つ**: 値が組の列挙型（第 9 章）で、名前と表を持たせます。手続きは、方法の表だけを見て進みます
- **独自の例外 `IncorporationError`**: `Exception` を継承した、中身のないクラスです。docstring が、例外の意味を表します。呼び出す側は、`except IncorporationError` で、設立の手続きの失敗だけを受け取れます。`ValueError`（値がおかしい）とは、意味が違います
- **前提の検査は、状態を変える前に行う**: `fire` は、表を引き、`_check` で前提を確かめ、通ったときだけ、履歴と状態を変えます。例外が出たら、状態は元のままです
- **`raise` は、関数をそこで終わらせる**: `_check` は、前提を満たさなければ例外を投げ、満たせば何も返さずに終わります
- `_S` と `_E` は、表を短く書くための別名です。名前の頭の `_` は、「このファイルの中だけで使う」という印です

完成形のテストには、ここまでの 5 件に加えて、募集設立の手続き、募集設立で発起人だけでは役員を選べないこと、500 万円ちょうどの境界、発行可能株式総数がない場合、公開会社の 4 分の 1 の境界と公開会社でない場合、成立した後の手続き、設立の方法の属性のテストがあります。章全体のテストは次のとおりです。

```bash
uv run pytest test/chapter12
```

```text
13 passed
```

## 12.5 データモデル

この章では、表を足しません。設立の手続きは、会社が成立する前の出来事で、成立した会社の表（第 8 章の `company`）の行は、登記の後に生まれます。

手続きを記録するなら、第 11 章の就任と同じく、**出来事の履歴** の表にします。状態を 1 つの列に上書きせず、「いつ、どの出来事が起きたか」を行として足していきます。今の状態は、最後の出来事から導けます。練習問題で、この表を考えます。

## 12.6 予想の答え合わせ

次の内容を `practice/chapter12/answer.py` に保存して、`uv run python -m practice.chapter12.answer` で実行します。

```python
from lib.chapter12.incorporation import (
    ArticlesOfIncorporation,
    IncorporationError,
    IncorporationEvent,
    IncorporationMethod,
    IncorporationProcess,
    MandatoryItem,
    missing_mandatory_items,
    needs_inspection,
)

E = IncorporationEvent
items = frozenset(MandatoryItem) - {MandatoryItem.CONTRIBUTION}
print([item.value for item in missing_mandatory_items(ArticlesOfIncorporation(items))])
everything = frozenset(MandatoryItem)
print(
    needs_inspection(ArticlesOfIncorporation(everything, 6_000_000)),
    needs_inspection(ArticlesOfIncorporation(everything, 4_000_000)),
)
for public in [True, False]:
    articles = ArticlesOfIncorporation(everything, 0, 4000, 999, public)
    process = IncorporationProcess(IncorporationMethod.PROMOTERS, articles)
    try:
        for event in [E.NOTARIZE, E.PAY_IN, E.ELECT_OFFICERS, E.REGISTER]:
            process.fire(event)
        print(process.state.value)
    except IncorporationError as error:
        print(error)
articles = ArticlesOfIncorporation(everything, 0, 4000, 1000)
process = IncorporationProcess(IncorporationMethod.SUBSCRIPTION, articles)
process.fire(E.NOTARIZE)
process.fire(E.PAY_IN)
try:
    process.fire(E.ELECT_OFFICERS)
except IncorporationError as error:
    print(error)
```

```text
['設立に際して出資される財産の価額又はその最低額']
True False
設立時発行株式が発行可能株式総数の 4 分の 1 未満
成立
出資済みで設立時役員の選任はできない
```

- 1 つ目の問い: 受けられません。設立に際して出資される財産の価額又はその最低額は絶対的記載事項で、欠けた定款は効力を持ちません。コードでは、認証の出来事が `IncorporationError` で止まります
- 2 つ目の問い: 600 万円なら、認証の後に検査役の調査が加わります。400 万円なら、500 万円を超えないので、調査は要りません
- 3 つ目の問い: 会社の成立の時（設立の登記）までに、発起人全員の同意で定款を変えて定めます
- 4 つ目の問い: 公開会社では、999 株は 4,000 株の 4 分の 1（1,000 株）を下るので、できません。公開会社でなければできます
- 5 つ目の問い: 選べません。募集設立では、引受人の払込みの後に、創立総会で選びます

状態機械図とクラス図は、遷移の表と実装から生成したものです。

<!-- diagram: ch12-promoters -->
```plantuml
@startuml
title 発起設立の手続き（第 12 章）
state "DRAFTED「定款の作成」" as DRAFTED
state "NOTARIZED「認証済み」" as NOTARIZED
state "INSPECTED「調査済み」" as INSPECTED
state "PAID_IN「出資済み」" as PAID_IN
state "SUBSCRIBED「払込み済み」" as SUBSCRIBED
state "OFFICERS_ELECTED「役員の選任済み」" as OFFICERS_ELECTED
state "INCORPORATED「成立」" as INCORPORATED
[*] --> DRAFTED
DRAFTED --> NOTARIZED : 定款の認証
NOTARIZED --> INSPECTED : 検査役の調査
NOTARIZED --> PAID_IN : 発起人の出資の履行
INSPECTED --> PAID_IN : 発起人の出資の履行
PAID_IN --> OFFICERS_ELECTED : 設立時役員の選任
OFFICERS_ELECTED --> INCORPORATED : 設立の登記
@enduml
```

<!-- diagram: ch12-subscription -->
```plantuml
@startuml
title 募集設立の手続き（第 12 章）
state "DRAFTED「定款の作成」" as DRAFTED
state "NOTARIZED「認証済み」" as NOTARIZED
state "INSPECTED「調査済み」" as INSPECTED
state "PAID_IN「出資済み」" as PAID_IN
state "SUBSCRIBED「払込み済み」" as SUBSCRIBED
state "OFFICERS_ELECTED「役員の選任済み」" as OFFICERS_ELECTED
state "INCORPORATED「成立」" as INCORPORATED
[*] --> DRAFTED
DRAFTED --> NOTARIZED : 定款の認証
NOTARIZED --> INSPECTED : 検査役の調査
NOTARIZED --> PAID_IN : 発起人の出資の履行
INSPECTED --> PAID_IN : 発起人の出資の履行
PAID_IN --> SUBSCRIBED : 引受人の払込み
OFFICERS_ELECTED --> INCORPORATED : 設立の登記
SUBSCRIBED --> OFFICERS_ELECTED : 創立総会
@enduml
```

<!-- diagram: ch12-incorporation -->
```plantuml
@startuml
title 設立の手続きと定款（第 12 章）
hide empty members
class "IncorporationProcess「設立の手続き」" as IncorporationProcess {
  + state: IncorporationState
  + history: list[IncorporationEvent]
  + fire(event: IncorporationEvent): IncorporationState
}
enum "IncorporationMethod「設立の方法」" as IncorporationMethod {
  PROMOTERS「発起設立」
  SUBSCRIPTION「募集設立」
}
class "ArticlesOfIncorporation「定款」" as ArticlesOfIncorporation {
  + in_kind_total: int
  + authorized_shares: int | None
  + issued_shares: int
  + public: bool
}
enum "MandatoryItem「絶対的記載事項」" as MandatoryItem {
  PURPOSE「目的」
  TRADE_NAME「商号」
  HEAD_OFFICE「本店の所在地」
  CONTRIBUTION「設立に際して出資される財産の価額又はその最低額」
  PROMOTERS「発起人の氏名又は名称及び住所」
}
IncorporationProcess --> "1" IncorporationMethod : method
IncorporationProcess --> "1" ArticlesOfIncorporation : articles
ArticlesOfIncorporation --> "*" MandatoryItem : items
@enduml
```

見比べる観点です。

- **検査役の調査は、寄り道の状態**: 認証済みから出資済みへは、直接の矢印と、調査済みを通る矢印の 2 本があります。どちらを通れるかは、図には書かれていない前提（500 万円を超えるか）で決まります。状態機械図は「通れる道」を描き、前提の検査はコードが受け持ちます
- **2 つの図の違いは、出資済みの後だけ**: 募集設立には、払込み済みの状態と、創立総会の出来事があります。表を写して一部を置き換えた、コードの作り方がそのまま図に出ています
- **定款は、手続きから見て 1 つ**: クラス図の `IncorporationProcess` は、方法と定款を 1 つずつ持ちます。手続きの途中で定款を変える場面（第 33 条 第 7 項の変更の決定など）は、このモデルにはありません

## 12.7 規則で言うと

1. **手続きの順序は、遷移の表で決める。** 表にない遷移は、どの前提を満たしていても起こらない
2. **前提を満たさない遷移は、独自の例外で止め、状態を変えない。** 例外の文に、満たしていない前提を書く
3. **前提は、出来事ごとに 1 か所で検査する。** 状態の数だけ検査を書かない

| 混同しやすい点 | モデルの違い |
| :--- | :--- |
| 発起設立と募集設立 | 遷移の表の違いです。出資済みの後に、引受人の払込みと創立総会の 2 つの段階があるかどうかです |
| 絶対的記載事項と相対的記載事項 | 欠けたときに止まる範囲の違いです。絶対的は定款の全体（認証できない）、相対的はその事項だけ（現物出資などができないだけ）です |
| 定款の認証と設立の登記 | 認証は定款が効力を持つ時、登記は会社が成立する時です。2 つの間に、出資と役員の選任があります |
| 発行可能株式総数と設立時発行株式の数 | 上限と、実際に発行する数です。公開会社では、実際の数が上限の 4 分の 1 以上でなければなりません |

**このモデルが成り立たない場面**: 検査役の調査が要らない例外のうち、有価証券と専門家の証明は扱いません。検査役の報告による定款の変更、発起人の責任（財産の価額が著しく不足する場合など）、設立の無効の訴え、設立の費用の扱いも扱いません。定款の中身（目的の文言が適法かなど）は確かめません。電子定款と紙の定款の違いも扱いません。

## 12.8 練習問題

| 種類 | 問題 |
| :--- | :--- |
| 想起 | 本文を閉じて、発起設立の遷移の表を書いてください |
| 生成 | 検査役の調査が要るかを、専門家の証明があれば要らないとする `needs_inspection_with(articles: ArticlesOfIncorporation, certified: bool) -> bool` を、テストから書いてください |
| 交互 | 第 5 章の `transition` は、表にない遷移を `ValueError` にしました。この章では `IncorporationError` にしました。独自の例外にする利点を 1 つ挙げてください |
| 図 | 設立の手続きの出来事を記録する表（`incorporation_event`）の ER 図を描いてください。どの手続きの、何番目の、どの出来事か、を持たせます |

??? note "解答（先に自分で取り組んでから、開いてください）"

    **想起**: `PROMOTER_TRANSITIONS` と見比べてください。認証済みから出る矢印が 2 本あるかを確かめます。

    **生成**:

    ```python
    from lib.chapter12.incorporation import (
        ArticlesOfIncorporation,
        MandatoryItem,
        needs_inspection,
    )


    def needs_inspection_with(articles: ArticlesOfIncorporation, certified: bool) -> bool:
        return needs_inspection(articles) and not certified


    def test_専門家の証明があれば検査役の調査は要らない() -> None:
        articles = ArticlesOfIncorporation(frozenset(MandatoryItem), 6_000_000)
        assert needs_inspection_with(articles, certified=False) is True
        assert needs_inspection_with(articles, certified=True) is False
    ```

    **交互**: 呼び出す側が、設立の手続きの失敗だけを `except IncorporationError` で受け取れます。`ValueError` で受けると、手続きと関係のない値の誤り（プログラムの誤り）まで、手続きの失敗として扱ってしまいます。

    **図**:

    <!-- diagram: manual -->
    ```plantuml
    @startuml
    hide circle
    entity "incorporation「設立の手続き」" as incorporation {
      * id : INTEGER <<PK>>
      --
      * method : TEXT
    }
    entity "incorporation_event「設立の手続きの出来事」" as incorporation_event {
      * incorporation_id : INTEGER <<PK>> <<FK>>
      * seq : INTEGER <<PK>>
      --
      * event : TEXT
      * occurred_on : TEXT
    }
    incorporation ||--o{ incorporation_event : incorporation_id
    @enduml
    ```

## 12.9 振り返り・まとめ

- 予想の 2 で、500 万円ちょうどの扱いを確かめましたか。条文の「超えない」は、「以下」と同じです
- 予想の 5 は、状態機械図の矢印をたどるだけで答えが出ました。手続きの順序を表にしておくと、「できるか」の問いは表を引く問いになります

この章では、次のことをしました。

- 設立の手続きの順序を、アクティビティ図に描き、遷移の表（状態機械）にした
- 定款の絶対的記載事項の欠けを、列挙型の定義の順に報告した
- 前提を満たさない手続きを、独自の例外で止め、状態を変えないようにした

次の第 13 章では、株式の **種類** を扱います。1 つの種類株式は、配当・議決権・取得請求権などの内容をいくつも組み合わせて持ちます。この「組み合わせ」を、多対多の関連と中間の表にします。
