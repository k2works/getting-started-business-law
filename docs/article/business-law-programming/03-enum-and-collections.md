---
type: Article
title: "第 3 章: 列挙型とコレクションで権利を比べる"
description: "特許権・実用新案権・意匠権・商標権の違い（審査・出願公開・当然対抗・過失の推定）と、権利を争う制度（異議申立て・無効審判・不使用取消審判）を、列挙型と辞書の表にして比べる。"
tags: [article,business-law-programming,python]
status: draft
generated: { by: claude-code, at: 2026-12-05T00:00:00Z }
---

# 第 3 章: 列挙型とコレクションで権利を比べる

## 3.1 この章の地図

第 1・2 章では、権利の種類を `"特許権"` のような文字列で持ちました。文字列は、`"特許"` と書き間違えても、そのまま通ってしまいます。この章では、決まった選択肢だけを持つ **列挙型** で、権利の種類を表します。

そのうえで、4 つの産業財産権の違いと、権利を争う制度を、**辞書** の表にします。法律の教科書によくある「比較表」を、プログラムで引ける形にするのが、この章の目標です。

| 項目 | 内容 |
| :--- | :--- |
| 経営法務の題材 | 産業財産権 4 つの比較（保護対象・審査の有無・出願公開の有無・当然対抗・過失の推定）、争う制度（異議申立て・無効審判・不使用取消審判）の請求できる人と期間 |
| 新しく使う Python | `Enum`、`dict`（辞書）、リスト内包表記 |
| 新しく使うモデリング | 列挙型、表を辞書で表すコレクション |
| 完成形 | 列挙型 `RightKind`「産業財産権の種類」と `Challenge`「権利を争う制度」、表 `RIGHT_PROFILES` と `CHALLENGE_RULES`、表を引く関数 |
| ファイル | 実装: `lib/chapter03/rights.py`／テスト: `test/chapter03/test_rights.py`（自分で書くときは `practice/chapter03/`） |
| 前提 | 第 2 章（`@dataclass(frozen=True)`） |

### 用語とコードの対応

| 経営法務の言葉 | 意味 | コードの名前 |
| :--- | :--- | :--- |
| 実体審査 | 審査官が、登録の要件（第 4 章）を満たすかを調べること | `examined` |
| 出願公開 | 審査の結果を待たずに、出願の内容を公報で公開すること | `laid_open` |
| 当然対抗 | 実施許諾を受けた人が、登録しなくても、権利を後から譲り受けた人に、実施を続けられると主張できること | `licence_survives_transfer` |
| 過失の推定 | 権利を侵害した人に、過失（不注意）があったと推定されること | `negligence_presumed` |
| 異議申立て | 登録の後の一定の期間に、誰でも、登録の見直しを求められる制度 | `Challenge.OPPOSITION` |
| 無効審判 | 登録を初めからなかったことにするよう求める審判 | `Challenge.INVALIDATION` |
| 不使用取消審判 | 使われていない商標の登録を取り消すよう求める審判 | `Challenge.NON_USE_CANCELLATION` |
| 請求人・申立人 | 制度を使える人（「何人も」は誰でも、「利害関係人」は権利と利害のある人） | `ChallengeRule.who` |

## 3.2 予想する

1. 4 つの産業財産権のうち、審査官による実体審査を受けずに登録されるのは、どれですか
2. 審査の結果を待たずに、出願の内容が公開されるのは、どれですか
3. 架空技研のロゴ（商標権）の登録が公報に載ってから 3 か月後に、ライバル会社が異議申立てをしようとしています。できますか。できないなら、ほかにどの制度を使えますか
4. 畳める傘（特許権）の登録が公報に載ってから 1 か月後に、架空技研と取引のない個人が、登録の見直しを求めようとしています。どの制度を使えますか
5. 傘の柄のデザイン（意匠権）に、異議申立てはできますか
6. **図を描く**: 「産業財産権の種類」と「権利を争う制度」を列挙型（選択肢の一覧）で、「権利の特徴」と「争う制度の決まり」をクラスで描いてください。列挙型の箱には、選択肢を並べます

図の枠の例です。列挙型は、クラスと同じ箱に `enum` と書いて描きます。

<!-- diagram: manual -->
```plantuml
@startuml
hide empty members
enum "?「産業財産権の種類」" as Kind {
  ?
}
enum "?「権利を争う制度」" as Challenge {
  ?
}
class "?「権利の特徴」" as Profile
class "?「争う制度の決まり」" as Rule
@enduml
```

## 3.3 4 つの権利の違い

### 比較表

4 つの権利の違いを、表にします。この章のモデルは、この表を、そのままプログラムにします。

| 特徴 | 特許権 | 実用新案権 | 意匠権 | 商標権 |
| :--- | :--- | :--- | :--- | :--- |
| 保護対象 | 発明 | 考案 | 意匠 | 商標 |
| 実体審査 | ある | **ない** | ある | ある |
| 出願公開 | ある | ない | ない | ある |
| 当然対抗 | ある | ある | ある | **ない** |
| 過失の推定 | ある | **ない** | ある | ある |

- **実用新案権は、実体審査をしない**: 形式の審査（基礎的要件）だけで登録されます。早く権利になる代わりに、権利を行使する時には、特許庁が作る「実用新案技術評価書」を相手に示して警告する必要があります（実用新案法 第 12 条・第 29 条の 2）
- **出願公開**: 特許と商標は、出願の内容が公開されます（特許は出願から 1 年 6 か月後）。意匠は、デザインが真似されないよう、出願公開をしません
- **当然対抗**: 特許・実用新案・意匠の通常実施権（第 6 章）は、登録しなくても、権利の譲受人に対抗できます（特許法 第 99 条）。商標の通常使用権には、この制度がありません
- **過失の推定**: 特許・意匠・商標の侵害者は、過失があったと推定されます（特許法 第 103 条）。実用新案権は、審査をしていない権利なので、推定されません

### 権利を争う制度

登録された権利に誤りがあると思う人は、特許庁の制度で争えます。制度ごとに、使える人と期間が違います（2026 年 12 月 5 日に、特許庁「特許異議の申立て制度の概要」「審判便覧」「不使用取消審判の使用の立証」で確かめました）。

| 権利 | 制度 | 使える人 | 期間 | 条文 |
| :--- | :--- | :--- | :--- | :--- |
| 特許権 | 異議申立て | 何人も | 特許掲載公報の発行の日から 6 月以内 | 特許法 第 113 条 |
| 特許権 | 無効審判 | 利害関係人 | 登録の後いつでも（権利が消えた後も） | 特許法 第 123 条 |
| 実用新案権 | 無効審判 | 何人も | いつでも | 実用新案法 第 37 条 |
| 意匠権 | 無効審判 | 何人も | いつでも | 意匠法 第 48 条 |
| 商標権 | 異議申立て | 何人も | 商標掲載公報の発行の日から 2 月以内 | 商標法 第 43 条の 2 |
| 商標権 | 無効審判 | 利害関係人 | いつでも（一部の理由は登録から 5 年まで） | 商標法 第 46 条・第 47 条 |
| 商標権 | 不使用取消審判 | 何人も | 日本国内で継続して 3 年以上使われていないとき | 商標法 第 50 条 |

この表には、**空いている組み合わせ** があります。実用新案権と意匠権には、異議申立てがありません。不使用取消審判は、商標権にしかありません。表をプログラムにするときは、「ない組み合わせを聞かれたらエラーにする」ことも決めておきます。

### 列挙型と辞書

**列挙型**（`Enum`）は、決まった選択肢の一覧です。権利の種類を列挙型にすると、選択肢にない名前は、作る時にエラーになります。

**辞書**（`dict`）は、「キー → 値」の対応の表です。比較表は「権利の種類 → 特徴」、争う制度の表は「（権利の種類, 制度）→ 決まり」の辞書にします。キーに 2 つの値の組を使うと、2 つの軸を持つ表を、1 つの辞書で表せます。

## 3.4 ドメインモデル

### コードの読み方（この章で増えるもの）

| 書き方 | 意味 |
| :--- | :--- |
| `class RightKind(Enum):` と `PATENT = "特許権"` | 列挙型を作る。`RightKind.PATENT` が選択肢の 1 つで、`.value` が `"特許権"` |
| `RightKind("特許権")` | 値から選択肢を引く。ない値なら `ValueError` |
| `{キー: 値, ...}` | 辞書を作る |
| `辞書[キー]`、`辞書.get(キー)` | 値を引く。`get` は、キーがなければ `None` を返す |
| `(a, b)` をキーにする | 2 つの値の組（タプル）をキーにする |
| `[式 for x in 一覧 if 条件]` | 一覧のうち条件を満たすものから、新しいリストを作る（リスト内包表記） |
| `int \| None` | 整数か `None` のどちらか（期限がないことを `None` で表す） |
| `getattr(値, "名前")` | 属性を、名前の文字列で読む |

### Red: 権利の種類を列挙型にする

`practice/chapter03/test_rights.py` を作ります。

<!-- replay: set practice/chapter03/test_rights.py -->
```python
import pytest

from practice.chapter03.rights import RightKind


def test_権利の種類は名前の文字列から引ける() -> None:
    assert RightKind("特許権") is RightKind.PATENT


def test_書き間違えた種類はエラーになる() -> None:
    with pytest.raises(ValueError, match="'特許' is not a valid RightKind"):
        RightKind("特許")
```

<!-- replay: run -->
```text
ModuleNotFoundError: No module named 'practice.chapter03.rights'
```

### Green: 列挙型

`practice/chapter03/rights.py` を作ります。

<!-- replay: set practice/chapter03/rights.py -->
```python
from enum import Enum


class RightKind(Enum):
    """産業財産権の種類"""

    PATENT = "特許権"
    UTILITY_MODEL = "実用新案権"
    DESIGN = "意匠権"
    TRADEMARK = "商標権"
```

<!-- replay: run -->
```text
2 passed
```

書き間違いを防ぐテストは、実装を書かずに通りました。`Enum` が、ない値を自動で拒むからです。第 1 章では、同じことを `if` と `raise` で書きました。

選択肢どうしは `is` で比べます。列挙型の選択肢は、プログラムの中に 1 つずつしかないからです。

### Red: 比較表のテストを書く

`import` を書き換えて、比較表のテストを足します。

<!-- replay: imports practice/chapter03/test_rights.py -->
```python
import pytest

from practice.chapter03.rights import RIGHT_PROFILES, RightKind, kinds_where
```

<!-- replay: add practice/chapter03/test_rights.py -->
```python
def test_4つの権利すべてに特徴がある() -> None:
    assert set(RIGHT_PROFILES) == set(RightKind)


def test_実体審査がないのは実用新案権だけ() -> None:
    assert RIGHT_PROFILES[RightKind.UTILITY_MODEL].examined is False
    assert kinds_where("examined") == [
        RightKind.PATENT,
        RightKind.DESIGN,
        RightKind.TRADEMARK,
    ]


def test_出願公開があるのは特許と商標() -> None:
    assert kinds_where("laid_open") == [RightKind.PATENT, RightKind.TRADEMARK]
```

1 つ目のテストの `set(...)` は、重なりのない集まりを作ります。辞書の `set` はキーの集まりなので、「表のキーが、列挙型の選択肢と過不足なく一致する」ことを確かめます。権利の種類を足したのに、表に行を足し忘れると、このテストが失敗します。

<!-- replay: run -->
```text
ImportError: cannot import name 'RIGHT_PROFILES'
```

### Green: 比較表を辞書にする

`import` に `dataclass` を足し、末尾に特徴のクラスと表を足します。

<!-- replay: imports practice/chapter03/rights.py -->
```python
from dataclasses import dataclass
from enum import Enum
```

<!-- replay: add practice/chapter03/rights.py -->
```python
@dataclass(frozen=True)
class RightProfile:
    """権利の特徴"""

    subject: str
    examined: bool
    laid_open: bool
    licence_survives_transfer: bool
    negligence_presumed: bool


RIGHT_PROFILES: dict[RightKind, RightProfile] = {
    RightKind.PATENT: RightProfile("発明", True, True, True, True),
    RightKind.UTILITY_MODEL: RightProfile("考案", False, False, True, False),
    RightKind.DESIGN: RightProfile("意匠", True, False, True, True),
    RightKind.TRADEMARK: RightProfile("商標", True, True, False, True),
}


def kinds_where(attribute: str) -> list[RightKind]:
    """特徴（RightProfile の属性の名前）が True の権利を返す。"""
    return [k for k, p in RIGHT_PROFILES.items() if getattr(p, attribute) is True]
```

<!-- replay: run -->
```text
5 passed
```

`RightProfile("発明", True, True, True, True)` は、属性の名前を省いて、定義の順に値を渡す書き方です。比較表の 1 列が、1 行のコードになります。`RIGHT_PROFILES.items()` は、辞書の「キーと値の組」を順に返します。`kinds_where` は、その中から、指定した特徴が `True` の権利だけを、表の順に集めます。

### Red: 争う制度のテストを書く

`import` を書き換えて、争う制度のテストを足します。

<!-- replay: imports practice/chapter03/test_rights.py -->
```python
import pytest

from practice.chapter03.rights import (
    CHALLENGE_RULES,
    RIGHT_PROFILES,
    Challenge,
    RightKind,
    challenges_for,
    kinds_where,
    who_can_challenge,
)
```

<!-- replay: add practice/chapter03/test_rights.py -->
```python
def test_特許異議は誰でも6月以内() -> None:
    rule = CHALLENGE_RULES[(RightKind.PATENT, Challenge.OPPOSITION)]
    assert rule.who == "何人も"
    assert rule.months == 6


def test_ない制度を聞くとエラーになる() -> None:
    with pytest.raises(ValueError, match="意匠権には異議申立てがない"):
        who_can_challenge(RightKind.DESIGN, Challenge.OPPOSITION)


def test_争う制度は権利ごとに違う() -> None:
    assert challenges_for(RightKind.PATENT) == [
        Challenge.OPPOSITION,
        Challenge.INVALIDATION,
    ]
    assert challenges_for(RightKind.DESIGN) == [Challenge.INVALIDATION]
    assert challenges_for(RightKind.TRADEMARK) == list(Challenge)
```

<!-- replay: run -->
```text
ImportError: cannot import name 'CHALLENGE_RULES'
```

### Green: 完成した実装

`rights.py` を、次の内容に書き換えます。

<!-- replay: set practice/chapter03/rights.py -->
```python
from dataclasses import dataclass
from enum import Enum


class RightKind(Enum):
    """産業財産権の種類"""

    PATENT = "特許権"
    UTILITY_MODEL = "実用新案権"
    DESIGN = "意匠権"
    TRADEMARK = "商標権"


class Challenge(Enum):
    """権利を争う制度"""

    OPPOSITION = "異議申立て"
    INVALIDATION = "無効審判"
    NON_USE_CANCELLATION = "不使用取消審判"


@dataclass(frozen=True)
class RightProfile:
    """権利の特徴"""

    subject: str
    examined: bool
    laid_open: bool
    licence_survives_transfer: bool
    negligence_presumed: bool


@dataclass(frozen=True)
class ChallengeRule:
    """争う制度の決まり"""

    who: str
    months: int | None


RIGHT_PROFILES: dict[RightKind, RightProfile] = {
    RightKind.PATENT: RightProfile("発明", True, True, True, True),
    RightKind.UTILITY_MODEL: RightProfile("考案", False, False, True, False),
    RightKind.DESIGN: RightProfile("意匠", True, False, True, True),
    RightKind.TRADEMARK: RightProfile("商標", True, True, False, True),
}

CHALLENGE_RULES: dict[tuple[RightKind, Challenge], ChallengeRule] = {
    (RightKind.PATENT, Challenge.OPPOSITION): ChallengeRule("何人も", 6),
    (RightKind.PATENT, Challenge.INVALIDATION): ChallengeRule("利害関係人", None),
    (RightKind.UTILITY_MODEL, Challenge.INVALIDATION): ChallengeRule("何人も", None),
    (RightKind.DESIGN, Challenge.INVALIDATION): ChallengeRule("何人も", None),
    (RightKind.TRADEMARK, Challenge.OPPOSITION): ChallengeRule("何人も", 2),
    (RightKind.TRADEMARK, Challenge.INVALIDATION): ChallengeRule("利害関係人", None),
    (RightKind.TRADEMARK, Challenge.NON_USE_CANCELLATION): ChallengeRule(
        "何人も", None
    ),
}


def challenges_for(kind: RightKind) -> list[Challenge]:
    """その権利を争える制度を、列挙型の定義の順に返す。"""
    return [c for c in Challenge if (kind, c) in CHALLENGE_RULES]


def who_can_challenge(kind: RightKind, challenge: Challenge) -> str:
    """その制度を請求・申し立てできる人。制度がなければエラー。"""
    rule = CHALLENGE_RULES.get((kind, challenge))
    if rule is None:
        raise ValueError(f"{kind.value}には{challenge.value}がない")
    return rule.who


def kinds_where(attribute: str) -> list[RightKind]:
    """特徴（RightProfile の属性の名前）が True の権利を返す。"""
    return [k for k, p in RIGHT_PROFILES.items() if getattr(p, attribute) is True]
```

<!-- replay: run -->
```text
8 passed
```

読みどころは、次の 3 つです。

- **2 つの軸の表を、組のキーで引く**: `CHALLENGE_RULES` のキーは「（権利の種類, 制度）」の組です。表の空いている組み合わせ（意匠権の異議申立てなど）は、辞書にキーがないことで表します。`get` で引き、`None` ならエラーにします
- **期限がないことを `None` で表す**: 無効審判はいつでも請求できるので、`months` は `None` です。0 にすると「0 か月以内（もう請求できない）」と読めてしまいます
- **一覧は列挙型の順に返す**: `challenges_for` は、`Challenge` の選択肢を定義の順に調べるので、結果の順が決まります。辞書の順に頼るより、テストが書きやすくなります

完成形のテストには、ここまでの 8 件に加えて、過失の推定・当然対抗の表を引くテスト、特許無効審判・商標の異議・実用新案と意匠の無効審判の決まりのテストがあります。

```bash
uv run pytest test/chapter03
```

```text
13 passed
```

### 予想の答え合わせ

次のクラス図は、完成した実装から生成したものです。

<!-- diagram: ch03-rights -->
```plantuml
@startuml
title 産業財産権の比較（第 3 章）
hide empty members
enum "RightKind「産業財産権の種類」" as RightKind {
  PATENT「特許権」
  UTILITY_MODEL「実用新案権」
  DESIGN「意匠権」
  TRADEMARK「商標権」
}
class "RightProfile「権利の特徴」" as RightProfile {
  + subject: str
  + examined: bool
  + laid_open: bool
  + licence_survives_transfer: bool
  + negligence_presumed: bool
}
enum "Challenge「権利を争う制度」" as Challenge {
  OPPOSITION「異議申立て」
  INVALIDATION「無効審判」
  NON_USE_CANCELLATION「不使用取消審判」
}
class "ChallengeRule「争う制度の決まり」" as ChallengeRule {
  + who: str
  + months: int | None
}
@enduml
```

見比べる観点です。

- **選択肢を、列挙型の箱に並べたか**: 列挙型の箱には、属性ではなく、選択肢が並びます
- **箱どうしを線で結んだか**: 生成した図には、線がありません。`RightProfile` は「どの権利の特徴か」を属性に持たず、辞書 `RIGHT_PROFILES` のキーが、権利の種類と特徴を結んでいるからです。手で描いた図で線を引いたなら、その線は、コードでは辞書が担っています。この「表で結ぶ」形は、第 8 章でデータベースの表どうしを結ぶ形につながります
- **期間を属性にしたか**: 期限の月数は、`ChallengeRule` の `months` です。期限のない制度があるので、型は `int | None` です

次に、問いの答えです。次の内容を `practice/chapter03/answer.py` に保存して、`uv run python -m practice.chapter03.answer` で実行します。

```python
from lib.chapter03.rights import (
    CHALLENGE_RULES,
    Challenge,
    RightKind,
    challenges_for,
    kinds_where,
)

print("実体審査なし", [k.value for k in RightKind if k not in kinds_where("examined")])
print("出願公開あり", [k.value for k in kinds_where("laid_open")])
opposition = CHALLENGE_RULES[(RightKind.TRADEMARK, Challenge.OPPOSITION)]
print("商標の異議の期限", opposition.months, "か月")
print("商標の制度", [c.value for c in challenges_for(RightKind.TRADEMARK)])
patent = CHALLENGE_RULES[(RightKind.PATENT, Challenge.OPPOSITION)]
print("特許の異議", patent.who, patent.months, "か月")
print("意匠の制度", [c.value for c in challenges_for(RightKind.DESIGN)])
```

```text
実体審査なし ['実用新案権']
出願公開あり ['特許権', '商標権']
商標の異議の期限 2 か月
商標の制度 ['異議申立て', '無効審判', '不使用取消審判']
特許の異議 何人も 6 か月
意匠の制度 ['無効審判']
```

- 1 つ目の問い: 実用新案権です
- 2 つ目の問い: 特許権と商標権です
- 3 つ目の問い: できません。商標の異議申立ては、公報の発行から 2 か月以内です。ライバル会社が利害関係人なら無効審判を、ロゴが 3 年以上使われていなければ不使用取消審判（誰でも請求できる）を使えます
- 4 つ目の問い: 異議申立てです。公報の発行から 6 か月以内なら、誰でも申し立てられます。無効審判は利害関係人に限られるので、取引のない個人は、利害関係がなければ使えません
- 5 つ目の問い: できません。意匠権を争う制度は、無効審判だけです（誰でも請求できます）

## 3.5 規則で言うと

1. **決まった選択肢は、列挙型にする。** 書き間違いを、作る時に止める
2. **比較表は、辞書にする。** 表の 1 行を、辞書の 1 つの組にする
3. **2 つの軸の表は、組をキーにする。** 空いている組み合わせは、キーがないことで表し、聞かれたらエラーにする
4. **表と選択肢の過不足を、テストで確かめる。** 選択肢を足したら、表の行の足し忘れが分かるようにする

| 混同しやすい点 | 違い |
| :--- | :--- |
| 異議申立てと無効審判 | 使える人と期間の、2 つの属性の違いです。特許の異議申立ては誰でも・公報から 6 か月以内、無効審判は利害関係人・いつでも。モデルでは、同じ `ChallengeRule` の `who` と `months` の値が違います |
| 当然対抗と過失の推定 | どちらも権利の種類ごとの「ある・ない」ですが、ない権利が違います。当然対抗がないのは商標権、過失の推定がないのは実用新案権です。モデルでは、`RightProfile` の別々の真偽の属性です |
| 実体審査と出願公開 | 実体審査は「登録してよいかを調べるか」、出願公開は「登録の前に内容を公開するか」です。意匠は審査をしますが、公開はしません |
| 列挙型と文字列の定数 | 第 1 章の `INDUSTRIAL_PROPERTY_RIGHTS` は文字列の組で、`"特許"` を渡すと、知らない種類としてエラーにするのに `if` が要りました。列挙型は、選択肢にない値を作れません |

**このモデルが成り立たない場面**: 特許の異議申立ての理由は、新規性・進歩性などに限られ、権利の帰属（発明者でない人の出願など）は無効審判でしか争えません（特許法 第 113 条・第 123 条）。帰属を理由とする無効審判は、特許を受ける権利を持つ人だけが請求できます。商標の無効審判には、登録から 5 年を過ぎると請求できない理由があります（商標法 第 47 条）。このモデルは、使える人と期間の大筋だけを表します。

## 3.6 練習問題

| 種類 | 問題 |
| :--- | :--- |
| 想起 | 本文を閉じて、比較表の 5 つの特徴を、4 つの権利について書き出してください。その後、`RIGHT_PROFILES` と見比べます |
| 生成 | 期限のある制度（`months` が `None` でない）だけを、「（権利の種類, 制度）」の組のリストで返す関数 `deadlined_challenges` を、テストから書いてください |
| 多様 | 次の場面で使える制度を、手で答えてから `challenges_for` と `CHALLENGE_RULES` で確かめてください。(a) 実用新案権の登録から 2 年後に、取引のない会社が争う、(b) 特許権の公報から 8 か月後に、取引のない個人が争う |
| 図 | `RightProfile` に「どの権利の特徴か」（`kind: RightKind`）を属性として持たせたときのクラス図を描き、辞書で結ぶ形と比べてください |

??? note "解答（先に自分で取り組んでから、開いてください）"

    **想起**: 本文の比較表と見比べます。「ない」に当たるのは、実用新案権の実体審査・出願公開・過失の推定、意匠権の出願公開、商標権の当然対抗です。

    **生成**: 辞書の `items()` から、`months` が `None` でないものを集めます。

    ```python
    def deadlined_challenges() -> list[tuple[RightKind, Challenge]]:
        return [key for key, rule in CHALLENGE_RULES.items() if rule.months is not None]


    def test_期限のある制度は特許と商標の異議申立て() -> None:
        assert deadlined_challenges() == [
            (RightKind.PATENT, Challenge.OPPOSITION),
            (RightKind.TRADEMARK, Challenge.OPPOSITION),
        ]
    ```

    **多様**: (a) 無効審判だけです。実用新案の無効審判は誰でも請求できます。(b) 異議申立ての 6 か月を過ぎているので、無効審判だけです。ただし利害関係人に限られます。

    ```python
    def test_多様の解答() -> None:
        assert challenges_for(RightKind.UTILITY_MODEL) == [Challenge.INVALIDATION]
        assert who_can_challenge(RightKind.UTILITY_MODEL, Challenge.INVALIDATION) == "何人も"
        assert CHALLENGE_RULES[(RightKind.PATENT, Challenge.OPPOSITION)].months == 6
        assert who_can_challenge(RightKind.PATENT, Challenge.INVALIDATION) == "利害関係人"
    ```

    **図**: `RightProfile` から `RightKind` へ、多重度 1 の関連が引けます。こうすると、特徴の値から権利の種類が分かりますが、表の中で「キーの種類」と「値の中の種類」が食い違う誤りが起こりえます。辞書のキーだけで結ぶ形は、その食い違いが起こりません。

    <!-- diagram: manual -->
    ```plantuml
    @startuml
    hide empty members
    enum "RightKind「産業財産権の種類」" as RightKind {
      PATENT「特許権」
      UTILITY_MODEL「実用新案権」
      DESIGN「意匠権」
      TRADEMARK「商標権」
    }
    class "RightProfile「権利の特徴」" as RightProfile {
      + subject: str
      + examined: bool
      + laid_open: bool
      + licence_survives_transfer: bool
      + negligence_presumed: bool
    }
    RightProfile --> "1" RightKind : kind
    @enduml
    ```

## 3.7 振り返り

- 予想の 3・4 の答えで、使える人と期間の、どちらを見落としましたか
- 比較表の「ない」を、どうやって覚えますか。モデルの属性の名前と結び付けて説明してみてください
- 身の回りの「比較表」（料金プラン、乗り換え案内など）を 1 つ選び、キーと値を決めて、辞書にするならどうなるか考えてみてください

## 3.8 まとめ

- 権利の種類と争う制度を、列挙型 `RightKind` と `Challenge` にした。選択肢にない値は作れない
- 4 つの権利の比較表を `RIGHT_PROFILES` に、争う制度の表を「（権利の種類, 制度）」をキーにした `CHALLENGE_RULES` にした
- 表の空いている組み合わせは、キーがないことで表し、聞かれたらエラーにした
- 生成したクラス図には線がない。表で結ぶ形は、データモデル（第 8 章）につながる

第 4 章では、特許の登録の要件（産業上の利用可能性・新規性・進歩性・先願・公序良俗）を、順に調べる判定にします。
