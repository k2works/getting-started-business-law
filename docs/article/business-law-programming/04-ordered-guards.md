---
type: Article
title: "第 4 章: 順序のある判定で登録の要件を調べる"
description: "特許の登録の要件（産業上の利用可能性・新規性と例外・進歩性・先願・公序良俗）を題材に、条件を順に調べて最初に満たさない理由を返す判定を、早期リターンとアクティビティ図で作る。"
tags: [article,business-law-programming,python]
status: draft
generated: { by: claude-code, at: 2026-12-05T00:00:00Z }
---

# 第 4 章: 順序のある判定で登録の要件を調べる

## 4.1 この章の地図

特許を受けるには、発明がいくつかの **要件** を満たす必要があります。この章では、特許の要件を順に調べ、満たさない要件があれば、その **拒絶の理由** を返す判定を作ります。

法律の条文の多くは、「この要件をすべて満たせば、この効果が生じる」という形をしています。要件を 1 つずつ調べ、満たさないものが見つかったら、そこで答えを返す。この形は、契約の成立（第 17 章）やクーリング・オフ（第 20 章）でも使います。

| 項目 | 内容 |
| :--- | :--- |
| 経営法務の題材 | 特許の要件（産業上の利用可能性・新規性・進歩性・先願・公序良俗）、新規性喪失の例外（公開から 1 年以内の出願）、意匠・商標の要件との対比 |
| 新しく使う Python | 条件分岐の並び、早期リターン、引数の既定値つきの `dataclass` |
| 新しく使うモデリング | 順序のある判定（ガード）、アクティビティ図 |
| 完成形 | 列挙型 `RejectionReason`「拒絶の理由」、値オブジェクト `PatentClaim`「特許出願の発明」、判定 `assess_patentability` と `is_novel` |
| ファイル | 実装: `lib/chapter04/patentability.py`／テスト: `test/chapter04/test_patentability.py`（自分で書くときは `practice/chapter04/`） |
| 前提 | 第 2 章（`expiry_date`）、第 3 章（`Enum`） |

### 用語とコードの対応

| 経営法務の言葉 | 意味 | コードの名前 |
| :--- | :--- | :--- |
| 産業上の利用可能性 | 産業（業として）で使える発明であること | `industrially_applicable` |
| 新規性 | 出願の前に、世の中に知られていないこと | `is_novel`、`disclosed_on` |
| 新規性喪失の例外 | 自分で公開しても、公開から 1 年以内に出願すれば、新規性を失わなかったものとみなす制度 | `within_grace_period`、`disclosed_by_applicant` |
| 進歩性 | その分野の普通の技術者が、容易に考え出せないこと | `easily_made` |
| 先願 | 同じ発明の出願が 2 つ以上あれば、先に出願した人が特許を受けること | `earlier_application_exists` |
| 公序良俗 | 公の秩序・善良の風俗・公衆の衛生を害さないこと | `against_public_order` |
| 拒絶の理由 | 特許を受けられない理由 | `RejectionReason` |

## 4.2 予想する

架空技研は、2025 年 4 月 1 日に、4 つの発明を特許出願しました（例のために作った場面です）。

| 発明 | 事情 |
| :--- | :--- |
| 畳める傘 | 架空技研の開発者が、2024 年 4 月 1 日の展示会で、自分で発表していた |
| 畳める傘（出願が 1 日遅れた場合） | 上と同じ発表。出願が 2025 年 4 月 2 日だったとする |
| 光る傘 | 他社が 2025 年 3 月 1 日に論文で公開していた。しかも、普通の技術者なら容易に思いつく |
| 雨量を数える傘 | 同じ発明を、他社が先に出願していた |

1. 4 つの発明は、それぞれ特許を受けられますか。受けられないなら、拒絶の理由は何ですか
2. 光る傘には、満たさない要件が 2 つあります。この章の判定は、どちらの理由を返すとよいですか
3. 展示会で自分で発表した日から数えて、「1 年以内」の最後の日はいつですか
4. **図を描く**: 特許の要件を調べる順を、アクティビティ図（処理の流れの図）で描いてください。各要件を「ひし形の分かれ道」にし、満たさなければ拒絶の理由へ、満たせば次の要件へ進みます

図の枠の例です。

<!-- diagram: manual -->
```plantuml
@startuml
start
if (1 つ目の要件を満たす?) then (はい)
  :?;
else (いいえ)
  :?（拒絶の理由）;
  stop
endif
:特許を受けられる;
stop
@enduml
```

## 4.3 特許の要件

### 5 つの要件

特許法は、特許を受けられる発明の要件を、いくつかの条文に分けて書いています（2026 年 12 月 5 日に、特許法の条文で確かめました）。

| 要件 | 満たさないと | 条文 |
| :--- | :--- | :--- |
| 産業上の利用可能性 | 「産業上利用することができる発明」でない（永久機関のような、実現できないものも含む） | 特許法 第 29 条 第 1 項 柱書 |
| 新規性 | 出願の前に、公然知られた・公然実施された・刊行物などで公開された | 特許法 第 29 条 第 1 項 各号 |
| 進歩性 | その分野の普通の技術者が、公開された発明に基づいて容易に発明できた | 特許法 第 29 条 第 2 項 |
| 先願 | 同じ発明について、先に別の出願がある | 特許法 第 39 条 第 1 項（同じ日の出願は第 2 項。ほかに第 29 条の 2 の拡大先願もある） |
| 公序良俗 | 公の秩序・善良の風俗・公衆の衛生を害するおそれがある | 特許法 第 32 条 |

新規性は「出願の前」かどうかで決まります。前後は、日付ではなく時刻で比べます。同じ日の朝に他人が公開し、午後に出願したら、新規性はありません。

### 新規性喪失の例外

発明者が、展示会や論文で自分の発明を先に公開してしまうことは、よくあります。そのたびに新規性がなくなるのは酷なので、**公開した日から 1 年以内に出願すれば、新規性を失わなかったものとみなす** 制度があります（特許法 第 30 条。2018 年の改正で、6 か月から 1 年に延びました）。

「1 年以内」の最後の日は、第 2 章の期間の計算で求めます。公開の日は数えず、翌日から 1 年を数えるので、2024 年 4 月 1 日の公開なら、2025 年 4 月 1 日まで（`expiry_date(date(2024, 4, 1), 1)`）です。

### 順に調べる

この章の判定は、要件を **決まった順** に調べ、最初に満たさない要件の理由を返します。

1. 産業上の利用可能性 → 2. 新規性 → 3. 進歩性 → 4. 先願 → 5. 公序良俗

順に意味があるのは、新規性と進歩性です。進歩性は「公開された発明から、容易に考え出せたか」なので、まず「同じものが公開されていないか」（新規性）を調べ、同じものがなければ「似たものから容易か」（進歩性）を調べます。

このように、条件を 1 つずつ調べて、満たさなければすぐに答えを返す書き方を、**ガード**（見張り）や **早期リターン** と呼びます。条件を入れ子にせずに済むので、要件が増えても読みやすいままです。

### 意匠と商標の要件

意匠と商標にも、同じ形の要件があります。

| 権利 | 主な要件 | 条文 |
| :--- | :--- | :--- |
| 意匠 | 工業上の利用可能性、新規性（例外は公開から 1 年以内）、創作非容易性 | 意匠法 第 3 条・第 4 条 |
| 商標 | 自己の業務に使うこと、識別力（普通名称・品質表示などでないこと）、不登録事由に当たらないこと、先願 | 商標法 第 3 条・第 4 条・第 8 条 |

意匠の「創作非容易性」は、特許の進歩性に当たります。商標は「新しいか」を問わず、「他人の商品と区別できるか（識別力）」を問います。マークは、新しさではなく、目印として働くかが大切だからです。

## 4.4 ドメインモデル

### コードの読み方（この章で増えるもの）

| 書き方 | 意味 |
| :--- | :--- |
| `industrially_applicable: bool = True` | 属性の既定値。省略すると `True` になる。既定値のある属性は、ない属性の後に並べる |
| `PatentClaim("畳める傘", FILED, easily_made=True)` | 定義の順に渡す値と、名前を付けて渡す値を混ぜる |
| `date \| None = None` | 日付か `None`。既定値は `None`（公開されていない） |
| `-> RejectionReason \| None` | 拒絶の理由か、理由がない（`None`）かを返す |
| `A and B` | A も B も成り立つ。A が成り立たなければ、B を調べずに `False` 側の値を返す |

### Red: 最初の要件のテスト

`practice/chapter04/test_patentability.py` を作ります。テストで何度も使う出願日は、定数 `FILED` にします。

<!-- replay: set practice/chapter04/test_patentability.py -->
```python
from datetime import date

from practice.chapter04.patentability import (
    PatentClaim,
    RejectionReason,
    assess_patentability,
)

FILED = date(2025, 4, 1)


def test_要件をすべて満たせば拒絶の理由はない() -> None:
    assert assess_patentability(PatentClaim("畳める傘", FILED)) is None


def test_産業上利用できない発明は拒絶される() -> None:
    claim = PatentClaim("永久機関", FILED, industrially_applicable=False)
    assert assess_patentability(claim) is RejectionReason.NOT_INDUSTRIAL
```

<!-- replay: run -->
```text
ModuleNotFoundError: No module named 'practice.chapter04.patentability'
```

### Green: 1 つ目のガード

拒絶の理由の列挙型と、発明の値オブジェクトを作り、判定は 1 つ目の要件だけを調べます。発明の事情は、ほとんどが「問題なし」なので、既定値で「問題なし」の側にしておきます。テストでは、問題のある事情だけを書けば済みます。

<!-- replay: set practice/chapter04/patentability.py -->
```python
from dataclasses import dataclass
from datetime import date
from enum import Enum


class RejectionReason(Enum):
    """拒絶の理由"""

    NOT_INDUSTRIAL = "産業上利用できない"
    NOT_NOVEL = "新規性がない"
    OBVIOUS = "進歩性がない"
    NOT_FIRST = "先願ではない"
    PUBLIC_ORDER = "公序良俗に反する"


@dataclass(frozen=True)
class PatentClaim:
    """特許出願の発明"""

    title: str
    filed_on: date
    industrially_applicable: bool = True
    disclosed_on: date | None = None
    disclosed_by_applicant: bool = False
    easily_made: bool = False
    earlier_application_exists: bool = False
    against_public_order: bool = False


def assess_patentability(claim: PatentClaim) -> RejectionReason | None:
    if not claim.industrially_applicable:
        return RejectionReason.NOT_INDUSTRIAL
    return None
```

<!-- replay: run -->
```text
2 passed
```

### Red: 新規性と残りの要件のテスト

`import` を書き換えて、新規性のテストを足します。他人の公開、出願と同じ日の公開、自分の公開（1 年以内と、1 年を過ぎたとき）の 4 つです。

<!-- replay: imports practice/chapter04/test_patentability.py -->
```python
from datetime import date

from practice.chapter04.patentability import (
    PatentClaim,
    RejectionReason,
    assess_patentability,
    is_novel,
)
```

<!-- replay: add practice/chapter04/test_patentability.py -->
```python
def test_出願の前に他人が公開した発明は新規性がない() -> None:
    claim = PatentClaim("畳める傘", FILED, disclosed_on=date(2025, 3, 1))
    assert is_novel(claim) is False
    assert assess_patentability(claim) is RejectionReason.NOT_NOVEL


def test_出願と同じ日の他人の公開は出願の前として扱う() -> None:
    claim = PatentClaim("畳める傘", FILED, disclosed_on=FILED)
    assert is_novel(claim) is False


def test_自分で公開して1年以内に出願すれば新規性を失わない() -> None:
    claim = PatentClaim(
        "畳める傘", FILED, disclosed_on=date(2024, 4, 1), disclosed_by_applicant=True
    )
    assert is_novel(claim) is True


def test_自分で公開しても1年を過ぎて出願すれば新規性がない() -> None:
    claim = PatentClaim(
        "畳める傘", FILED, disclosed_on=date(2024, 3, 31), disclosed_by_applicant=True
    )
    assert is_novel(claim) is False
```

続けて、残りの 3 つの要件と、理由が 2 つあるときのテストを足します。

<!-- replay: add practice/chapter04/test_patentability.py -->
```python
def test_新規性があっても容易に発明できれば進歩性がない() -> None:
    claim = PatentClaim("畳める傘", FILED, easily_made=True)
    assert assess_patentability(claim) is RejectionReason.OBVIOUS


def test_先に同じ発明の出願があれば拒絶される() -> None:
    claim = PatentClaim("畳める傘", FILED, earlier_application_exists=True)
    assert assess_patentability(claim) is RejectionReason.NOT_FIRST


def test_公序良俗に反する発明は拒絶される() -> None:
    claim = PatentClaim("偽札の印刷機", FILED, against_public_order=True)
    assert assess_patentability(claim) is RejectionReason.PUBLIC_ORDER


def test_満たさない要件が2つあれば先に調べる要件の理由を返す() -> None:
    claim = PatentClaim(
        "畳める傘", FILED, disclosed_on=date(2025, 3, 1), easily_made=True
    )
    assert assess_patentability(claim) is RejectionReason.NOT_NOVEL
```

<!-- replay: run -->
```text
ImportError: cannot import name 'is_novel'
```

### Green: 完成した実装

`patentability.py` を、次の内容に書き換えます。新規性喪失の例外の期間は、第 2 章の `expiry_date` で求めます。

<!-- replay: set practice/chapter04/patentability.py -->
```python
from dataclasses import dataclass
from datetime import date
from enum import Enum

from lib.chapter02.term import expiry_date

# 新規性喪失の例外: 公開した日から何年以内に出願すればよいか
GRACE_PERIOD_YEARS = 1


class RejectionReason(Enum):
    """拒絶の理由"""

    NOT_INDUSTRIAL = "産業上利用できない"
    NOT_NOVEL = "新規性がない"
    OBVIOUS = "進歩性がない"
    NOT_FIRST = "先願ではない"
    PUBLIC_ORDER = "公序良俗に反する"


@dataclass(frozen=True)
class PatentClaim:
    """特許出願の発明"""

    title: str
    filed_on: date
    industrially_applicable: bool = True
    disclosed_on: date | None = None
    disclosed_by_applicant: bool = False
    easily_made: bool = False
    earlier_application_exists: bool = False
    against_public_order: bool = False


def within_grace_period(
    disclosed_on: date, filed_on: date, years: int = GRACE_PERIOD_YEARS
) -> bool:
    """公開した日から years 年以内に出願したか。"""
    return filed_on <= expiry_date(disclosed_on, years)


def is_novel(claim: PatentClaim) -> bool:
    """出願の前に公開されていないか、公開が新規性喪失の例外に当たるか。

    前後は時刻で決まるが、日付しか持たないので、出願と同じ日の公開は前として扱う。
    """
    if claim.disclosed_on is None or claim.disclosed_on > claim.filed_on:
        return True
    return claim.disclosed_by_applicant and within_grace_period(
        claim.disclosed_on, claim.filed_on
    )


def assess_patentability(claim: PatentClaim) -> RejectionReason | None:
    """要件を順に調べ、最初に満たさない要件の拒絶の理由を返す。満たせば None。"""
    if not claim.industrially_applicable:
        return RejectionReason.NOT_INDUSTRIAL
    if not is_novel(claim):
        return RejectionReason.NOT_NOVEL
    if claim.easily_made:
        return RejectionReason.OBVIOUS
    if claim.earlier_application_exists:
        return RejectionReason.NOT_FIRST
    if claim.against_public_order:
        return RejectionReason.PUBLIC_ORDER
    return None
```

<!-- replay: run -->
```text
10 passed
```

読みどころは、次の 3 つです。

- **ガードが、要件の表の順に並ぶ**: `assess_patentability` の `if` の並びは、4.3 の表の行の順と同じです。入れ子がないので、要件を 1 つ足すときは、`if` を 1 つ挟むだけです
- **新規性は、別の関数にした**: 新規性は「公開されていない」か「例外に当たる」かの 2 つの道があり、1 行の条件では読みにくくなります。名前の付いた関数 `is_novel` にすると、判定の本体は要件の名前だけで読めます
- **日付しかないことを、安全側に倒す**: 出願と同じ日の公開は、時刻が分からないので「出願の前」として扱い、新規性がないとします。分からないときに「特許を受けられる」と答える方が、誤りの害が大きいからです

完成形のテストには、ここまでの 10 件に加えて、出願の後の公開が新規性に関係しないこと、例外の期間の最後の日（公開の 1 年後の同じ日まで通り、その翌日は通らない）のテストがあります。

```bash
uv run pytest test/chapter04
```

```text
12 passed
```

### 予想の答え合わせ

まず、要件を調べる順のアクティビティ図です。この図は、コードから生成していません。判定の関数の `if` の並びと、図の分かれ道の並びが同じであることを、自分の目で確かめてください。

<!-- diagram: manual -->
```plantuml
@startuml
title 特許の要件を調べる順（第 4 章）
start
if (産業上利用できる?) then (はい)
else (いいえ)
  :NOT_INDUSTRIAL「産業上利用できない」;
  stop
endif
if (出願の前に公開されていない?\nまたは自分で公開して 1 年以内?) then (はい)
else (いいえ)
  :NOT_NOVEL「新規性がない」;
  stop
endif
if (容易に発明できない?) then (はい)
else (いいえ)
  :OBVIOUS「進歩性がない」;
  stop
endif
if (先の出願がない?) then (はい)
else (いいえ)
  :NOT_FIRST「先願ではない」;
  stop
endif
if (公序良俗に反しない?) then (はい)
else (いいえ)
  :PUBLIC_ORDER「公序良俗に反する」;
  stop
endif
:特許を受けられる（None）;
stop
@enduml
```

次に、クラス図です。完成した実装から生成したものです。

<!-- diagram: ch04-patentability -->
```plantuml
@startuml
title 特許の要件（第 4 章）
hide empty members
class "PatentClaim「特許出願の発明」" as PatentClaim {
  + title: str
  + filed_on: date
  + industrially_applicable: bool
  + disclosed_on: date | None
  + disclosed_by_applicant: bool
  + easily_made: bool
  + earlier_application_exists: bool
  + against_public_order: bool
}
enum "RejectionReason「拒絶の理由」" as RejectionReason {
  NOT_INDUSTRIAL「産業上利用できない」
  NOT_NOVEL「新規性がない」
  OBVIOUS「進歩性がない」
  NOT_FIRST「先願ではない」
  PUBLIC_ORDER「公序良俗に反する」
}
@enduml
```

見比べる観点です。

- **図の分かれ道を、要件の順に並べたか**: 新規性を、進歩性より前に置きます
- **新規性の分かれ道に、例外の道を入れたか**: 「公開されていない」だけでは、展示会で自分で発表した畳める傘を拒絶してしまいます
- **どの分かれ道からも、拒絶の理由が 1 つ出ているか**: 拒絶の理由の列挙型の選択肢と、図の「いいえ」の行き先が、1 対 1 に対応します

次に、問いの答えです。次の内容を `practice/chapter04/answer.py` に保存して、`uv run python -m practice.chapter04.answer` で実行します。

```python
from datetime import date

from lib.chapter02.term import expiry_date
from lib.chapter04.patentability import PatentClaim, assess_patentability

shown = date(2024, 4, 1)
claims = [
    PatentClaim("畳める傘", date(2025, 4, 1), disclosed_on=shown, disclosed_by_applicant=True),
    PatentClaim("畳める傘（1 日遅れ）", date(2025, 4, 2), disclosed_on=shown, disclosed_by_applicant=True),
    PatentClaim("光る傘", date(2025, 4, 1), disclosed_on=date(2025, 3, 1), easily_made=True),
    PatentClaim("雨量を数える傘", date(2025, 4, 1), earlier_application_exists=True),
]
for claim in claims:
    reason = assess_patentability(claim)
    print(claim.title, reason.value if reason else "特許を受けられる")
print("1 年以内の最後の日", expiry_date(shown, 1))
```

```text
畳める傘 特許を受けられる
畳める傘（1 日遅れ） 新規性がない
光る傘 新規性がない
雨量を数える傘 先願ではない
1 年以内の最後の日 2025-04-01
```

- 1 つ目の問い: 畳める傘は、新規性喪失の例外に当たるので、特許を受けられます。出願が 1 日遅れると例外の期間を過ぎ、自分の発表のせいで新規性がなくなります。光る傘は新規性がなく、雨量を数える傘は先願ではありません
- 2 つ目の問い: 新規性です。この章の判定は、先に調べる要件の理由を返します
- 3 つ目の問い: 2025 年 4 月 1 日です。発表の日は数えないので、1 年後の同じ日まで出願できます

## 4.5 規則で言うと

1. **要件の判定は、ガードを並べる。** 満たさない要件が見つかったら、すぐに理由を返す
2. **ガードの順を、意味の順にする。** 前の要件が、後の要件の前提になるように並べる
3. **2 つの道がある要件は、名前の付いた関数にする。** 判定の本体を、要件の名前だけで読めるようにする
4. **分からないときは、害の小さい側に倒す。** 日付しか分からない公開は、出願の前として扱う

| 混同しやすい点 | 違い |
| :--- | :--- |
| 新規性と進歩性 | 新規性は「同じものが公開されていないか」、進歩性は「公開されたものから容易に考え出せないか」です。モデルでは、新規性を先に調べ、別の拒絶の理由を返します |
| 新規性喪失の例外と先願 | 例外は「自分の公開で、自分の出願の新規性を失わない」制度で、他人の出願より先になるわけではありません。発表の後に、他人が同じ発明を先に出願すれば、先願の要件で争いになります |
| 特許の進歩性と意匠の創作非容易性 | どちらも「容易に作れたか」を問う要件で、判定の形は同じです。対象が技術のアイデアか、デザインかが違います |
| 特許・意匠の新規性と商標の識別力 | 特許と意匠は「新しいか」を問い、商標は「区別できるか」を問います。商標は、昔からある言葉でも、商品と結び付いて目印になれば登録できます |

**このモデルが成り立たない場面**: 実際の審査では、要件を 1 つずつ止めずに調べ、拒絶の理由をまとめて通知します（拒絶理由通知。第 5 章）。新規性喪失の例外は、出願と同時にその旨を書いた書面を出し、証明書を 30 日以内に出す手続きも要ります（特許法 第 30 条 第 3 項）。発明者の意に反した公開にも例外があります（同条 第 1 項）。同じ日の出願どうし（第 39 条 第 2 項）や、出願の後に公開された先の出願との関係（第 29 条の 2）も扱いません。進歩性があるかは、モデルでは真偽の値ですが、実際には審査官と出願人の議論で決まります。

## 4.6 練習問題

| 種類 | 問題 |
| :--- | :--- |
| 想起 | 本文を閉じて、5 つの要件を調べる順に書き出し、`assess_patentability` を書いてください |
| 生成 | 意匠の登録の要件（工業上の利用可能性 → 新規性 → 創作非容易性）を調べる `assess_design` を、`DesignClaim`（`industrially_applicable`・`disclosed_before_filing`・`easily_created`）と、理由の列挙型 `DesignRejection` を作って、テストから書いてください |
| 多様 | 次の発明の判定を、手で答えてから確かめてください。(a) 2024 年 4 月 2 日に自分で発表し、2025 年 4 月 1 日に出願した、(b) 他人が 2025 年 4 月 2 日に公開し、2025 年 4 月 1 日に出願した、(c) 産業上利用できず、公序良俗にも反する |
| 図 | 生成で作った `assess_design` のアクティビティ図を描いてください |

??? note "解答（先に自分で取り組んでから、開いてください）"

    **想起**: 本文の完成形と見比べます。新規性の判定が、例外の道を含んでいるかを確かめてください。

    **生成**: 特許と同じ、ガードを並べる形です。

    ```python
    class DesignRejection(Enum):
        NOT_INDUSTRIAL = "工業上利用できない"
        NOT_NOVEL = "新規性がない"
        EASILY_CREATED = "創作非容易性がない"


    @dataclass(frozen=True)
    class DesignClaim:
        title: str
        industrially_applicable: bool = True
        disclosed_before_filing: bool = False
        easily_created: bool = False


    def assess_design(claim: DesignClaim) -> DesignRejection | None:
        if not claim.industrially_applicable:
            return DesignRejection.NOT_INDUSTRIAL
        if claim.disclosed_before_filing:
            return DesignRejection.NOT_NOVEL
        if claim.easily_created:
            return DesignRejection.EASILY_CREATED
        return None


    def test_意匠の要件を順に調べる() -> None:
        assert assess_design(DesignClaim("傘の柄")) is None
        both = DesignClaim("傘の柄", disclosed_before_filing=True, easily_created=True)
        assert assess_design(both) is DesignRejection.NOT_NOVEL
    ```

    **多様**: (a) 新規性を失いません（発表から 1 年以内）。(b) 出願の後の公開なので、新規性に関係しません。(c) 先に調べる産業上の利用可能性の理由を返します。

    ```python
    def test_多様の解答() -> None:
        filed = date(2025, 4, 1)
        own = PatentClaim("a", filed, disclosed_on=date(2024, 4, 2), disclosed_by_applicant=True)
        later = PatentClaim("b", filed, disclosed_on=date(2025, 4, 2))
        bad = PatentClaim("c", filed, industrially_applicable=False, against_public_order=True)
        assert assess_patentability(own) is None
        assert assess_patentability(later) is None
        assert assess_patentability(bad) is RejectionReason.NOT_INDUSTRIAL
    ```

    **図**: 分かれ道が 3 つの、特許と同じ形の図です。

    <!-- diagram: manual -->
    ```plantuml
    @startuml
    start
    if (工業上利用できる?) then (はい)
    else (いいえ)
      :NOT_INDUSTRIAL;
      stop
    endif
    if (出願の前に公開されていない?) then (はい)
    else (いいえ)
      :NOT_NOVEL;
      stop
    endif
    if (容易に創作できない?) then (はい)
    else (いいえ)
      :EASILY_CREATED;
      stop
    endif
    :登録を受けられる（None）;
    stop
    @enduml
    ```

## 4.7 振り返り

- 予想の 1 の「1 日遅れ」の答えは、一致しましたか。例外の期間の最後の日を、どう数えましたか
- ガードの順を入れ替えたら、どのテストが失敗するか、予想してから試してみてください
- 身の回りの「申し込みの条件」（ローンの審査、入会の条件など）を 1 つ選び、ガードの並びで書くならどの順にするか考えてみてください

## 4.8 まとめ

- 特許の要件を、決まった順に調べ、最初に満たさない要件の拒絶の理由を返す `assess_patentability` にした
- 条件を入れ子にせず、ガード（早期リターン）を並べた。並びは、要件の意味の順にした
- 新規性喪失の例外の「1 年以内」を、第 2 章の `expiry_date` で求めた
- 判定の順を、アクティビティ図で描いた

第 5 章では、出願から登録・消滅までの手続きを、状態と出来事の表（状態機械）にします。
