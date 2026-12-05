---
type: Article
title: "第 7 章: 仕様の組み合わせで著作権と不正競争を判定する"
description: "著作権（保護期間・職務著作）と不正競争防止法（営業秘密・限定提供データ・不正競争の類型）を題材に、小さな条件の関数を all・any・否定で組み合わせる「仕様」を作る。"
tags: [article,business-law-programming,python]
status: draft
generated: { by: claude-code, at: 2026-12-05T00:00:00Z }
---

# 第 7 章: 仕様の組み合わせで著作権と不正競争を判定する

## 7.1 この章の地図

第 1 部の最後の章です。登録のいらない 2 つの保護、**著作権** と **不正競争防止法** を扱います。

法律には、「次の要件を **すべて** 満たすもの」という定義がよく出てきます。営業秘密は 3 つの要件、職務著作は 4 つの要件です。この章では、要件 1 つを 1 つの小さな関数（条件）にし、それを **組み合わせて** 定義を作ります。組み合わせてできた条件を、**仕様**（Specification）と呼びます。

| 項目 | 内容 |
| :--- | :--- |
| 経営法務の題材 | 著作権（無方式主義、著作者人格権と著作財産権、保護期間、職務著作）、不正競争防止法（営業秘密の 3 要件、限定提供データの 3 要件、不正競争の類型） |
| 新しく使う Python | 関数を値として渡す・返す（`Callable`）、`lambda`、`all`・`any`、型引数つきの関数（`def all_of[T]`）、値が組の列挙型 |
| 新しく使うモデリング | 仕様の組み合わせ（Specification） |
| 完成形 | 組み合わせの関数 `all_of`・`any_of`・`negate`、仕様 `is_trade_secret`・`is_shared_data`・`is_work_for_hire`、`copyright_expiry`、列挙型 `UnfairCompetition`「不正競争の類型」 |
| ファイル | 実装: `lib/chapter07/copyright_and_competition.py`／テスト: `test/chapter07/test_copyright_and_competition.py`（自分で書くときは `practice/chapter07/`） |
| 前提 | 第 3 章（列挙型）、第 4 章（要件の判定） |

### 用語とコードの対応

| 経営法務の言葉 | 意味 | コードの名前 |
| :--- | :--- | :--- |
| 営業秘密 | 秘密として管理され、事業に役立ち、公然と知られていない情報 | `is_trade_secret` |
| 秘密管理性・有用性・非公知性 | 営業秘密の 3 要件 | `is_managed_as_secret`、`is_useful`、`is_publicly_known` の否定 |
| 限定提供データ | 特定の人に提供するために、電磁的に相当量を蓄積し、管理しているデータ | `is_shared_data` |
| 保護期間 | 著作権が続く期間 | `copyright_expiry` |
| 職務著作 | 会社の発意で、従業者が職務上作り、会社の名義で公表する著作物。会社が著作者になる | `is_work_for_hire` |
| 不正競争の類型 | 不正競争防止法が定める、禁止される行為の種類 | `UnfairCompetition` |

## 7.2 予想する

架空技研には、次のものがあります（例のために作ったものです）。

| もの | 事情 |
| :--- | :--- |
| 撥水加工のレシピ | 社内の限られた人だけが読め、「社外秘」と書いてある。製品の品質を支えている。外には知られていない |
| 傘の利用データ | 傘に付けたセンサーのデータ。会員の取引先 5 社に、契約を結んで提供している。サーバーに大量に蓄積し、ID とパスワードで管理している。秘密としては管理していない |
| 取扱説明書 | 会社の名義で 2025 年に公表した |
| 社史 | 創業者が実名で書いた。創業者は 2030 年に亡くなったとする |
| 販促のイラスト | 従業者 E1 が、会社の指示で、職務として描いた。会社の名義で公表した。契約や勤務規則に、別の定めはない |

1. 撥水加工のレシピは、営業秘密ですか。傘の利用データは、営業秘密ですか、限定提供データですか
2. 取扱説明書と社史の著作権は、それぞれ、いつまで続きますか
3. 販促のイラストの著作者は、誰ですか。第 6 章の職務発明（定めがなければ従業者）と、向きは同じですか
4. ライバル会社が、架空技研の新しい傘とそっくりの形の傘を売り出しました。この「商品形態模倣」を不正競争として訴えるのに、架空技研の傘が広く知られている（周知・著名）必要はありますか
5. **図を描く**: 営業秘密の 3 要件を「すべて満たす」ことを、条件を表す 3 つの箱と、それを組み合わせる箱の図で描いてください。限定提供データの「営業秘密を除く」も、図に入れます。次は図の枠の例です

<!-- diagram: manual -->
```plantuml
@startuml
rectangle "営業秘密" as Secret
rectangle "?" as A
rectangle "?" as B
rectangle "?" as C
Secret --> A : すべて
Secret --> B : すべて
Secret --> C : すべて
@enduml
```

## 7.3 登録のいらない 2 つの保護

### 著作権

著作権は、著作物（思想・感情を創作的に表現したもの）を **創作した時に** 生まれ、登録などの手続きは要りません（著作権法 第 17 条 第 2 項。**無方式主義**、第 1 章）。第 5 章のような、出願から登録までの状態機械がありません。

著作者が持つ権利は、2 つに分かれます。

| 権利 | 中身 | 譲渡・相続 |
| :--- | :--- | :--- |
| 著作者人格権 | 公表権・氏名表示権・同一性保持権（著作権法 第 18〜20 条） | できない（著作者だけのもの。第 59 条） |
| 著作権（著作財産権） | 複製権・上演権・公衆送信権・譲渡権・翻案権などの支分権（第 21〜28 条） | できる |

**保護期間** は、原則として **著作者の死後 70 年** です。無名・変名や団体名義の著作物、映画は、**公表後 70 年** です（第 51〜54 条）。期間は、死亡・公表の年の **翌年の 1 月 1 日** から数えます（第 57 条）。そのため、保護期間は **70 年後の年の 12 月 31 日** に終わります。たとえば 1989 年に亡くなった著作者の著作物は、1990 年 1 月 1 日から数えて、2059 年 12 月 31 日まで保護されます（2026 年 12 月 5 日に、文化庁「著作物等の保護期間の延長に関する Q&A」で確かめました。死後 70 年は 2018 年 12 月 30 日に施行され、それまでは 50 年でした）。

### 職務著作

会社の従業者が作った著作物は、次の要件を **すべて** 満たすと、**会社が著作者** になります（著作権法 第 15 条 第 1 項。**職務著作**）。

1. 会社（法人等）の **発意** に基づく
2. 会社の業務に従事する者が、**職務上** 作る
3. **会社の名義** で公表する（プログラムの著作物は、この要件が要りません。同条 第 2 項）
4. 作った時の契約・勤務規則に、**別段の定めがない**

第 6 章の職務発明は、定めがなければ **従業者** のものでした。職務著作は、定めがなければ **会社** のものです。向きが逆です。

### 不正競争防止法

不正競争防止法は、権利を登録しなくても、競争の中の **不正な行為** を禁止して、事業者を守ります。主な類型は、次のとおりです（不正競争防止法 第 2 条 第 1 項）。

| 類型 | 何を禁止するか | 表示が知られている必要 | 混同が要件か |
| :--- | :--- | :--- | :--- |
| 周知表示混同惹起 | 広く知られた他人の表示（商品名・マークなど）と同じ・似た表示を使い、混同させる | 周知（需要者の間で広く知られている） | 要件 |
| 著名表示冒用 | 著名な他人の表示を、自分の表示として使う | 著名（全国的に知られている） | 要件でない |
| 商品形態模倣 | 他人の商品の形態をまねた商品を売る（日本国内で最初に売られた日から 3 年まで） | 要らない | 要件でない |

**営業秘密** は、次の 3 要件を **すべて** 満たす情報です（第 2 条 第 6 項）。

1. **秘密管理性**: 秘密として管理されている
2. **有用性**: 生産・販売などの事業活動に役立つ技術上・営業上の情報である
3. **非公知性**: 公然と知られていない

**限定提供データ** は、次の 3 要件を **すべて** 満たすデータで、**営業秘密を除きます**（第 2 条 第 7 項。2026 年 12 月 5 日に、経済産業省「限定提供データと利活用」で確かめました）。

1. **限定提供性**: 業として特定の者に提供する
2. **相当蓄積性**: 電磁的方法で相当量蓄積されている
3. **電磁的管理性**: 電磁的方法で管理されている

営業秘密は「隠して守る」情報、限定提供データは「限られた相手と共有して使う」データです。同じ情報が、両方に当たることはありません。

### 仕様の組み合わせ

第 4 章では、要件を `if` の並びで調べ、満たさない理由を返しました。この章の定義は、理由ではなく「当たるか、当たらないか」だけを問います。そこで、要件 1 つを `True` か `False` を返す小さな関数にし、次の 3 つの組み合わせ方で、定義を作ります。

| 組み合わせ | 意味 | 関数 |
| :--- | :--- | :--- |
| すべて | どの条件も満たす | `all_of(条件, 条件, ...)` |
| どれか | 1 つでも満たす | `any_of(条件, 条件, ...)` |
| 否定 | 満たさない | `negate(条件)` |

組み合わせた結果も、同じ形（`True` か `False` を返す関数）なので、さらに組み合わせられます。「限定提供データ = 3 要件のすべて、かつ、営業秘密ではない」は、`all_of(3 つの要件, negate(is_trade_secret))` です。条文の言葉の並びが、そのままコードの並びになります。

## 7.4 ドメインモデル

### コードの読み方（この章で増えるもの）

| 書き方 | 意味 |
| :--- | :--- |
| `Callable[[T], bool]` | 「`T` を 1 つ受け取って、`bool` を返す関数」の型 |
| `def all_of[T](...)` | 型引数 `T` を持つ関数。`T` には、使う時の型（`Information` など）が入る |
| `*specs` | 引数を、いくつでも受け取る（組になって `specs` に入る） |
| `lambda x: 式` | 名前のない、1 行の関数を作る |
| `all(式 for x in 一覧)` | 一覧のすべてで式が成り立てば `True` |
| `CONFUSION = ("周知表示混同惹起", "周知", True)` と `def __init__(self, label, ...)` | 値が組の列挙型。組の値を、名前の付いた属性に分ける |

### Red: 組み合わせの関数のテスト

まず、題材と関係のない数で、組み合わせの関数を確かめます。`practice/chapter07/test_copyright_and_competition.py` を作ります。

<!-- replay: set practice/chapter07/test_copyright_and_competition.py -->
```python
from practice.chapter07.copyright_and_competition import all_of, any_of, negate


def is_even(n: int) -> bool:
    return n % 2 == 0


def is_positive(n: int) -> bool:
    return n > 0


def test_条件の組み合わせ() -> None:
    assert all_of(is_even, is_positive)(4) is True
    assert all_of(is_even, is_positive)(-4) is False
    assert any_of(is_even, is_positive)(-4) is True
    assert any_of(is_even, is_positive)(-3) is False
    assert negate(is_even)(3) is True
```

<!-- replay: run -->
```text
ModuleNotFoundError: No module named 'practice.chapter07.copyright_and_competition'
```

### Green: 組み合わせの関数

`practice/chapter07/copyright_and_competition.py` を作ります。3 つとも、条件を受け取って、**新しい条件（関数）を返す** 関数です。

<!-- replay: set practice/chapter07/copyright_and_competition.py -->
```python
from collections.abc import Callable


def all_of[T](*specs: Callable[[T], bool]) -> Callable[[T], bool]:
    """すべての条件を満たすか、を調べる条件を作る。"""
    return lambda x: all(spec(x) for spec in specs)


def any_of[T](*specs: Callable[[T], bool]) -> Callable[[T], bool]:
    """どれか 1 つの条件を満たすか、を調べる条件を作る。"""
    return lambda x: any(spec(x) for spec in specs)


def negate[T](spec: Callable[[T], bool]) -> Callable[[T], bool]:
    """条件を満たさないか、を調べる条件を作る。"""
    return lambda x: not spec(x)
```

<!-- replay: run -->
```text
1 passed
```

`all_of(is_even, is_positive)` は、まだ何も調べていません。「偶数で、かつ正か」を調べる関数を作って返すだけです。`(4)` を付けて呼んだ時に、初めて 2 つの条件を調べます。

### Red: 営業秘密のテスト

テストの `import` を書き換えて、営業秘密のテストを足します。3 要件を満たす情報を 1 つ定数 `RECIPE` にし、1 つずつ要件を外した情報が、営業秘密にならないことを確かめます。

<!-- replay: imports practice/chapter07/test_copyright_and_competition.py -->
```python
from practice.chapter07.copyright_and_competition import (
    Information,
    all_of,
    any_of,
    is_trade_secret,
    negate,
)
```

<!-- replay: add practice/chapter07/test_copyright_and_competition.py -->
```python
RECIPE = Information(managed_as_secret=True, useful=True, publicly_known=False)


def test_営業秘密は3つの要件をすべて満たす情報() -> None:
    assert is_trade_secret(RECIPE) is True


def test_秘密として管理していなければ営業秘密ではない() -> None:
    info = Information(managed_as_secret=False, useful=True, publicly_known=False)
    assert is_trade_secret(info) is False


def test_知られている情報は営業秘密ではない() -> None:
    info = Information(managed_as_secret=True, useful=True, publicly_known=True)
    assert is_trade_secret(info) is False


def test_役に立たない情報は営業秘密ではない() -> None:
    info = Information(managed_as_secret=True, useful=False, publicly_known=False)
    assert is_trade_secret(info) is False
```

<!-- replay: run -->
```text
ImportError: cannot import name 'Information'
```

### Green: 要件の関数と、営業秘密の仕様

情報の値オブジェクトと、要件を 1 つずつ読む小さな関数を作り、`all_of` と `negate` で組み合わせます。`import` を書き換えて、末尾に足します。

<!-- replay: imports practice/chapter07/copyright_and_competition.py -->
```python
from collections.abc import Callable
from dataclasses import dataclass
```

<!-- replay: add practice/chapter07/copyright_and_competition.py -->
```python
@dataclass(frozen=True)
class Information:
    """情報"""

    managed_as_secret: bool
    useful: bool
    publicly_known: bool
    provided_to_specific_parties: bool = False
    accumulated_in_quantity: bool = False
    managed_electronically: bool = False


def is_managed_as_secret(info: Information) -> bool:
    return info.managed_as_secret


def is_useful(info: Information) -> bool:
    return info.useful


def is_publicly_known(info: Information) -> bool:
    return info.publicly_known


# 営業秘密の 3 要件: 秘密管理性・有用性・非公知性
is_trade_secret = all_of(is_managed_as_secret, is_useful, negate(is_publicly_known))
```

<!-- replay: run -->
```text
5 passed
```

`is_trade_secret` は `def` で作った関数ではなく、`all_of` が返した関数を、名前に結び付けたものです。それでも、`is_trade_secret(RECIPE)` と、関数と同じように呼べます。

要件を読むだけの関数（`is_useful` など）は、短すぎるように見えます。それでも名前を付けるのは、仕様の行が **要件の名前だけで読める** ようにするためです。`lambda i: i.useful` と書くこともできますが、仕様の行に、属性を読む細かい書き方が混ざります。

### Red: 限定提供データ・著作権・職務著作・不正競争のテスト

`import` を書き換えて、残りのテストを足します。

<!-- replay: imports practice/chapter07/test_copyright_and_competition.py -->
```python
from datetime import date

import pytest

from practice.chapter07.copyright_and_competition import (
    Creation, Credit, Information, Work, all_of, any_of, copyright_expiry,
    is_shared_data, is_trade_secret, is_work_for_hire, negate,
)
```

<!-- replay: add practice/chapter07/test_copyright_and_competition.py -->
```python
SENSOR_DATA = Information(
    managed_as_secret=False,
    useful=True,
    publicly_known=False,
    provided_to_specific_parties=True,
    accumulated_in_quantity=True,
    managed_electronically=True,
)


def test_限定提供データは3つの要件をすべて満たすデータ() -> None:
    assert is_shared_data(SENSOR_DATA) is True


def test_営業秘密に当たるデータは限定提供データから除く() -> None:
    info = Information(True, True, False, True, True, True)
    assert is_trade_secret(info) is True
    assert is_shared_data(info) is False


def test_実名の著作物は著作者の死後70年の年末まで() -> None:
    history = Work("社史", Credit.REAL_NAME, published_in=2020, author_died_in=2030)
    assert copyright_expiry(history) == date(2100, 12, 31)


def test_団体名義の著作物は公表後70年の年末まで() -> None:
    manual = Work("取扱説明書", Credit.ORGANIZATION, published_in=2025)
    assert copyright_expiry(manual) == date(2095, 12, 31)



def test_会社の発意で職務上作り会社の名義で公表すれば職務著作() -> None:
    assert is_work_for_hire(Creation(True, True, True)) is True


def test_契約で従業者を著作者と定めれば職務著作ではない() -> None:
    assert is_work_for_hire(Creation(True, True, True, True)) is False

```

<!-- replay: run -->
```text
ImportError: cannot import name 'Creation'
```

### Green: 完成した実装

実装の `import` を書き換えて、残りの定義を末尾に足します。完成した `copyright_and_competition.py` は、ここまでの定義と、次の定義を合わせたものです（定数 `COPYRIGHT_YEARS` は、完成形ではファイルの先頭にあります）。

<!-- replay: imports practice/chapter07/copyright_and_competition.py -->
```python
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from enum import Enum
```

<!-- replay: add practice/chapter07/copyright_and_competition.py -->
```python
# 著作権の保護期間（年）。死亡・公表の年の翌年の 1 月 1 日から数える
COPYRIGHT_YEARS = 70


def is_provided_to_specific_parties(info: Information) -> bool:
    return info.provided_to_specific_parties


def is_accumulated_in_quantity(info: Information) -> bool:
    return info.accumulated_in_quantity


def is_managed_electronically(info: Information) -> bool:
    return info.managed_electronically


# 営業秘密の 3 要件: 秘密管理性・有用性・非公知性
is_trade_secret = all_of(is_managed_as_secret, is_useful, negate(is_publicly_known))

# 限定提供データの 3 要件: 限定提供性・相当蓄積性・電磁的管理性。営業秘密を除く
is_shared_data = all_of(
    is_provided_to_specific_parties,
    is_accumulated_in_quantity,
    is_managed_electronically,
    negate(is_trade_secret),
)


class Credit(Enum):
    """著作者の名義"""

    REAL_NAME = "実名"
    ANONYMOUS = "無名・変名"
    ORGANIZATION = "団体名義"


@dataclass(frozen=True)
class Work:
    """著作物"""

    title: str
    credit: Credit
    published_in: int | None = None
    author_died_in: int | None = None


def copyright_expiry(work: Work, years: int = COPYRIGHT_YEARS) -> date:
    """著作権が消える前の最後の日（その年の 12 月 31 日）。"""
    if work.credit is Credit.REAL_NAME:
        base = work.author_died_in
    else:
        base = work.published_in
    if base is None:
        raise ValueError(f"{work.title}: 期間を数え始める年が分からない")
    return date(base + years, 12, 31)


@dataclass(frozen=True)
class Creation:
    """従業者が作った著作物"""

    on_employer_initiative: bool
    in_course_of_duties: bool
    published_under_employer_name: bool
    contract_says_employee: bool = False


def is_on_employer_initiative(creation: Creation) -> bool:
    return creation.on_employer_initiative


def is_in_course_of_duties(creation: Creation) -> bool:
    return creation.in_course_of_duties


def is_published_under_employer_name(creation: Creation) -> bool:
    return creation.published_under_employer_name


def contract_says_employee(creation: Creation) -> bool:
    return creation.contract_says_employee


# 職務著作の要件: 法人等の発意・職務上の作成・法人等の名義での公表・別段の定めがない
is_work_for_hire = all_of(
    is_on_employer_initiative,
    is_in_course_of_duties,
    is_published_under_employer_name,
    negate(contract_says_employee),
)


class UnfairCompetition(Enum):
    """不正競争の類型"""

    CONFUSION = ("周知表示混同惹起", "周知", True)
    FAMOUS_MARK = ("著名表示冒用", "著名", False)
    IMITATION = ("商品形態模倣", None, False)

    def __init__(self, label: str, reputation: str | None, confusion: bool) -> None:
        self.label = label
        self.reputation = reputation
        self.confusion = confusion
```

<!-- replay: run -->
```text
11 passed
```

読みどころは、次の 4 つです。

- **仕様の行が、条文の要件の並びになる**: `is_work_for_hire` の 4 行は、7.3 の職務著作の 4 要件と、同じ順・同じ数です。要件が改正で増えたら、1 行足すだけです
- **仕様は、仕様の部品にもなる**: `is_shared_data` は、`negate(is_trade_secret)` で、営業秘密の仕様をそのまま部品にしています。「営業秘密を除く」の判定を、二度書きません
- **保護期間は、年から数える**: `copyright_expiry` は、基準の年（実名なら死亡の年、それ以外は公表の年）に 70 を足した年の 12 月 31 日を返します。基準の年が分からなければ、黙って誤った日付を返さず、エラーにします
- **類型ごとの違いは、列挙型の値に持たせる**: `UnfairCompetition` の各類型は、「表示が知られている必要（周知・著名・要らない）」と「混同が要件か」を、属性として持ちます。7.3 の表の 1 行が、列挙型の 1 つの選択肢です

完成形のテストには、ここまでの 11 件に加えて、基準の年が分からない著作物のエラー、不正競争の類型ごとの要件の違い、限定提供データの要件を 1 つずつ欠いた 3 つのデータ、相当量が蓄積されていないデータ、従業者の名義で公表した著作物のテストがあります。

```bash
uv run pytest test/chapter07
```

```text
16 passed
```

### 予想の答え合わせ

まず、仕様の組み合わせの図です。この図は、コードから生成していません。`is_trade_secret` と `is_shared_data` の行と見比べてください。

<!-- diagram: manual -->
```plantuml
@startuml
title 営業秘密と限定提供データの仕様（第 7 章）
rectangle "is_trade_secret「営業秘密」\nall_of" as Secret
rectangle "is_managed_as_secret「秘密管理性」" as A
rectangle "is_useful「有用性」" as B
rectangle "negate(is_publicly_known)「非公知性」" as C
Secret --> A
Secret --> B
Secret --> C
rectangle "is_shared_data「限定提供データ」\nall_of" as Shared
rectangle "is_provided_to_specific_parties「限定提供性」" as D
rectangle "is_accumulated_in_quantity「相当蓄積性」" as E
rectangle "is_managed_electronically「電磁的管理性」" as F
rectangle "negate「営業秘密を除く」" as N
Shared --> D
Shared --> E
Shared --> F
Shared --> N
N --> Secret
@enduml
```

次に、クラス図です。完成した実装から生成したものです。

<!-- diagram: ch07-copyright-and-competition -->
```plantuml
@startuml
title 著作権と不正競争防止法（第 7 章）
hide empty members
class "Work「著作物」" as Work {
  + title: str
  + published_in: int | None
  + author_died_in: int | None
}
enum "Credit「著作者の名義」" as Credit {
  REAL_NAME「実名」
  ANONYMOUS「無名・変名」
  ORGANIZATION「団体名義」
}
class "Creation「従業者が作った著作物」" as Creation {
  + on_employer_initiative: bool
  + in_course_of_duties: bool
  + published_under_employer_name: bool
  + contract_says_employee: bool
}
class "Information「情報」" as Information {
  + managed_as_secret: bool
  + useful: bool
  + publicly_known: bool
  + provided_to_specific_parties: bool
  + accumulated_in_quantity: bool
  + managed_electronically: bool
}
enum "UnfairCompetition「不正競争の類型」" as UnfairCompetition {
  CONFUSION「周知表示混同惹起」
  FAMOUS_MARK「著名表示冒用」
  IMITATION「商品形態模倣」
}
Work --> "1" Credit : credit
@enduml
```

見比べる観点です。

- **仕様を、組み合わせの箱で描いたか**: 営業秘密は 3 つの要件の「すべて」、限定提供データは 3 つの要件と「営業秘密ではない」の「すべて」です。限定提供データから営業秘密へ、否定の矢印が伸びます
- **仕様が、クラス図にないことに気づいたか**: 仕様は、クラスの操作ではなく、情報を受け取る関数です。そのためクラス図には出てきません。クラス図の `Information` は、判定に使う事実（属性）だけを持ちます。事実と、事実から判定する規則を分けておくと、規則を組み替えても、事実の形は変わりません

次に、問いの答えです。次の内容を `practice/chapter07/answer.py` に保存して、`uv run python -m practice.chapter07.answer` で実行します。

```python
from lib.chapter07.copyright_and_competition import (
    Creation, Credit, Information, UnfairCompetition, Work,
    copyright_expiry, is_shared_data, is_trade_secret, is_work_for_hire,
)

recipe = Information(managed_as_secret=True, useful=True, publicly_known=False)
usage = Information(False, True, False, provided_to_specific_parties=True, accumulated_in_quantity=True, managed_electronically=True)
print("レシピ", is_trade_secret(recipe), is_shared_data(recipe))
print("利用データ", is_trade_secret(usage), is_shared_data(usage))
print("取扱説明書", copyright_expiry(Work("取扱説明書", Credit.ORGANIZATION, published_in=2025)))
print("社史", copyright_expiry(Work("社史", Credit.REAL_NAME, author_died_in=2030)))
print("販促のイラスト", "会社" if is_work_for_hire(Creation(True, True, True)) else "従業者")
print("形態模倣", UnfairCompetition.IMITATION.reputation)
```

```text
レシピ True False
利用データ False True
取扱説明書 2095-12-31
社史 2100-12-31
販促のイラスト 会社
形態模倣 None
```

- 1 つ目の問い: レシピは営業秘密です。利用データは、秘密として管理していないので営業秘密ではなく、限定提供データです
- 2 つ目の問い: 取扱説明書は 2095 年 12 月 31 日まで（団体名義なので公表後 70 年）、社史は 2100 年 12 月 31 日まで（実名なので死後 70 年）です
- 3 つ目の問い: 会社（架空技研）です。職務著作の 4 要件をすべて満たします。職務発明とは向きが逆です
- 4 つ目の問い: 要りません（`None`）。商品形態模倣は、表示が知られていることを要件にしません。その代わり、日本国内で最初に売られた日から 3 年までしか守られません

## 7.5 規則で言うと

1. **要件 1 つを、名前の付いた小さな条件にする。** 定義は、要件の名前の並びで読めるようにする
2. **定義は、条件の組み合わせで作る。** すべて・どれか・否定の 3 つで足りる
3. **組み合わせた仕様も、部品にする。** 「〜を除く」は、既にある仕様の否定にする
4. **事実と規則を分ける。** 値オブジェクトは事実だけを持ち、判定は仕様に任せる

| 混同しやすい点 | 違い |
| :--- | :--- |
| 職務発明と職務著作 | 定めがないときの帰属の向きが逆です。職務発明は従業者に（第 6 章の `employee_invention_owner`）、職務著作は会社に帰属します（`is_work_for_hire` の 4 つ目の要件が「定めがない」） |
| 営業秘密と限定提供データ | 営業秘密は秘密として管理する情報、限定提供データは特定の相手に提供するデータです。限定提供データの定義は、営業秘密を除きます。モデルでは、`is_shared_data` が `negate(is_trade_secret)` を含みます |
| 周知表示混同惹起と著名表示冒用 | 表示が知られている程度（周知か著名か）と、混同が要件か、の 2 つの属性の違いです。著名な表示は、混同がなくても守られます |
| 著作権と産業財産権の期間 | 産業財産権は日付から数え（第 2 章）、著作権は年から数えて 12 月 31 日に終わります |
| 第 4 章の判定と、この章の仕様 | 第 4 章は「最初に満たさない理由」を返し、この章は「当たるかどうか」だけを返します。理由が要るときはガードの並び、組み合わせて再利用したいときは仕様を選びます |

**このモデルが成り立たない場面**: 秘密管理性・有用性・相当蓄積性は、モデルでは真偽の値ですが、実際には、管理の方法やデータの量・性質などの事情から判断されます。営業秘密の侵害には、取得・使用・開示のどの行為が不正かという、別の要件があります。著作権の保護期間には、2018 年 12 月 30 日より前に消えていた著作権が復活しないこと、戦時加算（一部の外国の著作物の期間の加算）、映画の著作物の扱いなど、このモデルにない決まりがあります。著作者人格権と支分権は、表で整理するだけにしました。

## 7.6 練習問題

| 種類 | 問題 |
| :--- | :--- |
| 想起 | 本文を閉じて、`all_of`・`negate` と、`is_trade_secret` の 1 行を書いてください |
| 生成 | プログラムの著作物は、会社の名義で公表しなくても職務著作になります（著作権法 第 15 条 第 2 項）。「プログラムなら 3 つ目の要件を問わない」職務著作の仕様を作る関数 `program_work_for_hire(is_program: bool)` を、`any_of` を使って、テストから書いてください。`Creation` には属性を足しません |
| 多様 | 次の情報・著作物を、手で判定してから確かめてください。(a) 社外秘だが、すでに業界誌に載った技術、(b) 1990 年に公表された、無名の著作物 |
| 図 | 練習問題の生成で作った仕様の、組み合わせの図を描いてください |

??? note "解答（先に自分で取り組んでから、開いてください）"

    **想起**: 本文の完成形と見比べます。`all_of` が関数を返していること、`is_trade_secret` が `negate(is_publicly_known)` を含むことを確かめてください。

    **生成**: 3 つ目の要件「会社の名義で公表する」を、「会社の名義で公表する、**または** プログラムである」に替えます。プログラムかどうかは、職務著作の事実ではないので、`Creation` に足さず、仕様を作る関数の引数にします。

    ```python
    def program_work_for_hire(is_program: bool) -> Callable[[Creation], bool]:
        return all_of(
            is_on_employer_initiative,
            is_in_course_of_duties,
            any_of(is_published_under_employer_name, lambda c: is_program),
            negate(contract_says_employee),
        )


    def test_プログラムは会社の名義で公表しなくても職務著作() -> None:
        unpublished = Creation(True, True, False)
        assert program_work_for_hire(True)(unpublished) is True
        assert program_work_for_hire(False)(unpublished) is False
    ```

    **多様**: (a) 公然と知られているので、営業秘密ではありません。(b) 無名の著作物は公表後 70 年なので、2060 年 12 月 31 日までです。

    ```python
    def test_多様の解答() -> None:
        published = Information(managed_as_secret=True, useful=True, publicly_known=True)
        assert is_trade_secret(published) is False
        anonymous = Work("無名の詩", Credit.ANONYMOUS, published_in=1990)
        assert copyright_expiry(anonymous) == date(2060, 12, 31)
    ```

    **図**: 3 つ目の要件の箱が、「どれか」の箱に替わります。

    <!-- diagram: manual -->
    ```plantuml
    @startuml
    rectangle "プログラムの職務著作\nall_of" as All
    rectangle "法人等の発意" as A
    rectangle "職務上の作成" as B
    rectangle "any_of" as Any
    rectangle "法人等の名義で公表" as C
    rectangle "プログラムである" as P
    rectangle "negate「別段の定めがない」" as D
    All --> A
    All --> B
    All --> Any
    All --> D
    Any --> C
    Any --> P
    @enduml
    ```

## 7.7 振り返り

- 予想の 1 で、利用データを営業秘密と答えませんでしたか。どの要件で分かれましたか
- 第 4 章のガードの並びと、この章の仕様の組み合わせを、どう使い分けますか。自分の言葉で書いてみてください
- 身の回りの「次の条件をすべて満たす方」（割引の条件、応募の資格など）を 1 つ選び、要件の関数と仕様に分けてみてください

## 7.8 まとめ

- 要件 1 つを小さな関数にし、`all_of`・`any_of`・`negate` で組み合わせて、営業秘密・限定提供データ・職務著作の仕様を作った
- 限定提供データの「営業秘密を除く」は、営業秘密の仕様の否定を部品にした
- 著作権の保護期間は、基準の年に 70 を足した年の 12 月 31 日にした。名義によって基準の年が変わる
- 不正競争の類型の違いを、値が組の列挙型の属性にした

第 1 部はここまでです。第 8 章からの第 2 部では、株式会社と株主を題材に、同じ概念をデータベースの表（**データモデル**）にします。
