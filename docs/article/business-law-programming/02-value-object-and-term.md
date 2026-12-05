---
type: Article
title: "第 2 章: 値オブジェクトと存続期間"
description: "特許権・実用新案権・意匠権・商標権の存続期間と満了日を題材に、変えられない値のまとまり（値オブジェクト）と日付の計算を、テストで境界を確かめながら作る。"
tags: [article,business-law-programming,python]
status: draft
generated: { by: claude-code, at: 2026-12-05T00:00:00Z }
---

# 第 2 章: 値オブジェクトと存続期間

## 2.1 この章の地図

第 1 章では、知的財産権を 1 つのクラスにしました。けれども、そのクラスは「権利がいつまで続くか」を答えられませんでした。この章では、産業財産権の **存続期間**（権利が続く期間）と **満了日**（期間が終わる日）を計算します。

この章で新しく学ぶのは、**値オブジェクト** です。「20 年・出願日から数える・更新できない」のような値の組を 1 つにまとめ、作った後は変えられないようにします。2 つの値オブジェクトは、中身が同じなら同じものとして扱います。

| 項目 | 内容 |
| :--- | :--- |
| 経営法務の題材 | 産業財産権の存続期間（起算点が出願日か登録日か、期間の長さ、更新の有無）と、期間の計算（初日を数えない、暦で数える） |
| 新しく使う Python | `@dataclass(frozen=True)`、`datetime.date` と `timedelta`、`try` と `except` |
| 新しく使うモデリング | 値オブジェクト、オブジェクト図 |
| 完成形 | 満了日を計算する関数 `expiry_date`、値オブジェクト `Term`「存続期間」と `Filing`「出願」、`RegisteredRight`「登録された権利」 |
| ファイル | 実装: `lib/chapter02/term.py`／テスト: `test/chapter02/test_term.py`（自分で書くときは `practice/chapter02/`） |
| 前提 | 第 1 章（テストの書き方、`@dataclass`） |

### 用語とコードの対応

| 経営法務の言葉 | 意味 | コードの名前 |
| :--- | :--- | :--- |
| 存続期間 | 権利が続く期間 | `Term` クラス |
| 起算日 | 期間を数え始める基準の日（出願日か登録日） | `counted_from` |
| 満了日 | 期間が終わる日（この日まで権利がある） | `expiry_date`、`expiry` |
| 更新 | 期間が終わる前に申請して、期間を延ばすこと（商標権だけ） | `renewable`、`renewals` |
| 出願日・登録日 | 特許庁に申し込んだ日、権利が登録された日 | `Filing` クラスの `filed_on`、`registered_on` |

記号: この章の `T` は存続期間を表します（第 11 章の任期とは別です）。

## 2.2 予想する

架空技研は、次の 4 つの権利を持っています。

| 名前 | 権利の種類 | 出願日 | 登録日 |
| :--- | :--- | :--- | :--- |
| 畳める傘 | 特許権 | 2024 年 2 月 29 日 | 2026 年 7 月 1 日 |
| 傘の骨の留め具 | 実用新案権 | 2024 年 2 月 29 日 | 2024 年 6 月 3 日 |
| 傘の柄のデザイン | 意匠権 | 2025 年 4 月 1 日 | 2025 年 12 月 10 日 |
| ロゴ | 商標権 | 2015 年 11 月 2 日 | 2016 年 5 月 20 日 |

1. 畳める傘の特許権の満了日はいつですか。存続期間は「出願の日から 20 年」です
2. 同じ日に出願した傘の骨の留め具の実用新案権（出願の日から 10 年）の満了日はいつですか。1 の答えと、日にちが同じになりますか
3. 傘の柄のデザインの意匠権（出願の日から 25 年）の満了日はいつですか。登録日から数えると、どれだけずれますか
4. ロゴの商標権（登録の日から 10 年、更新できる）を 2 回更新すると、満了日はいつになりますか
5. 「20 年・出願日から・更新できない」という存続期間を 2 回作ったら、2 つは同じものですか、別のものですか
6. **図を描く**: 畳める傘を表す「登録された権利」が、「出願」（出願日・登録日）と「存続期間」（年数・起算日の種類・更新できるか）を持つクラス図を描いてください。どれが属性で、どれが別のクラスへの関連かを考えます

図の枠の例です。

<!-- diagram: manual -->
```plantuml
@startuml
hide empty members
class "?「登録された権利」" as Right
class "?「出願」" as Filing
class "?「存続期間」" as Term
Right --> Filing
Right --> Term
note bottom of Right
  関連の線の端に、多重度（いくつ持つか）を書き入れる
end note
@enduml
```

## 2.3 期間の数え方

### 産業財産権の存続期間

4 つの権利の存続期間は、次のとおりです（2026 年 12 月 5 日に、財務省 税関「知的財産侵害物品の取締り」の権利の一覧と、特許庁「産業財産権について」で確かめました）。

| 権利 | 始まり | 終わり | 更新 | 条文 |
| :--- | :--- | :--- | :--- | :--- |
| 特許権 | 登録 | 出願の日から 20 年 | できない（医薬品などの延長の制度はある） | 特許法 第 67 条 |
| 実用新案権 | 登録 | 出願の日から 10 年 | できない | 実用新案法 第 15 条 |
| 意匠権 | 登録 | 出願の日から 25 年 | できない | 意匠法 第 21 条 |
| 商標権 | 登録 | 登録の日から 10 年 | 何回でもできる | 商標法 第 19 条 |

権利は、どれも **登録で始まります**（第 1 章）。違うのは、**終わりを数える基準の日（起算日）** です。特許権・実用新案権・意匠権は出願日から数えるので、審査に時間がかかるほど、権利のある期間は短くなります。商標権だけは登録日から数え、更新を続ければ、権利は終わりません。マークは使い続けるほど、信用がたまるからです。

意匠権は、2020 年 4 月 1 日より前の出願では「登録の日から 20 年」でした。法令は改正されるので、年数と起算日の種類は、コードの中で書き換えられる値にします。

### 期間の計算の決まり

「出願の日から 20 年」の最後の日は、何日でしょうか。特許法 第 3 条（民法 第 140〜143 条と同じ考え方）は、次のように決めています。

1. **初日は数えない**: 出願日の当日は数えず、翌日から数える（初日不算入）
2. **暦で数える**: 年や月は、日数ではなく暦で数える。期間は、最後の年の、起算日（数え始めた日）に **応当する日**（同じ月・同じ日）の **前日** に満了する
3. **応当する日がない** ときは、その月の末日に満了する

2025 年 4 月 1 日に出願した特許権なら、数え始めは翌日の 4 月 2 日、20 年後の応当日は 2045 年 4 月 2 日、その前日の **2045 年 4 月 1 日** が満了日です。結果として、出願日と同じ月・同じ日になります。

違いが出るのは、**うるう日** です。2 月 29 日は 4 年に 1 度しかないので、「応当する日」がない年があります。これが、予想の 1・2 の問いです。

### 値オブジェクト

存続期間は「20 年・出願日から・更新できない」という **値の組** です。この組には、次の性質があります。

- **中身が同じなら、同じもの**: 特許権の存続期間は、どの特許でも「20 年・出願日から・更新できない」です。別々に作っても、区別する意味がありません
- **作った後は変えない**: 法律が改正されたら、組の一部を書き換えるのではなく、新しい組を作って置き換えます。一部を書き換えると、同じ組を使っているすべての権利の期間が、知らないうちに変わってしまうからです
- **作る時に正しさを確かめる**: 年数が 0 の期間や、「公開日から」のような決まりにない起算日は、作らせません

このような値を、**値オブジェクト** と呼びます。出願（出願日と登録日の組）も、値オブジェクトにします。登録日が出願日より前の出願は、作らせません。

## 2.4 ドメインモデル

### コードの読み方（この章で増えるもの）

| 書き方 | 意味 |
| :--- | :--- |
| `from datetime import date, timedelta` | 日付の `date` と、日数の差の `timedelta` を読み込む |
| `date(2025, 4, 1)` | 2025 年 4 月 1 日を表す値 |
| `day + timedelta(days=1)` | 1 日後の日付 |
| `day.replace(year=2045)` | 年だけを変えた日付。その日付がなければ `ValueError` になる |
| `try:` と `except ValueError:` | `try` の中で `ValueError` が起きたら、`except` の中を実行する |
| `@dataclass(frozen=True)` | 作った後に属性を変えられないクラスを作る。中身が同じなら `==` で等しい |
| `def __post_init__(self)` | `@dataclass` のクラスで、インスタンスを作った直後に実行される。正しさを確かめるのに使う |
| `renewals: int = 0` | 引数の既定値。省略すると 0 になる |

### Red: 満了日のテストを書く

`practice/chapter02/test_term.py` を作って、次の内容を書きます。

<!-- replay: set practice/chapter02/test_term.py -->
```python
from datetime import date

from practice.chapter02.term import expiry_date


def test_満了日は起算日の応当日() -> None:
    assert expiry_date(date(2025, 4, 1), 20) == date(2045, 4, 1)
```

`uv run pytest practice/chapter02` を実行して、失敗することを確かめます（`practice/chapter02/` は、先に作っておきます）。

<!-- replay: run -->
```text
ModuleNotFoundError: No module named 'practice.chapter02.term'
```

### Green: 年を足すだけの実装

満了日は、出願日と同じ月・同じ日になりそうです。そこで、年だけを足します。`practice/chapter02/term.py` を作ります。

<!-- replay: set practice/chapter02/term.py -->
```python
from datetime import date


def expiry_date(origin: date, years: int) -> date:
    return origin.replace(year=origin.year + years)
```

<!-- replay: run -->
```text
1 passed
```

### うるう日のテストを足す

予想の 1・2 の問いを、テストにします。2024 年 2 月 29 日から 10 年後の 2034 年には、2 月 29 日がありません。比べるために、2 月 28 日から数える場合と、20 年後のうるう年に終わる場合も書きます。

<!-- replay: add practice/chapter02/test_term.py -->
```python
def test_うるう日が起算日なら応当日の前日の2月28日まで() -> None:
    assert expiry_date(date(2024, 2, 29), 10) == date(2034, 2, 28)


def test_2月28日が起算日で応当日がないときはその月の末日() -> None:
    assert expiry_date(date(2024, 2, 28), 10) == date(2034, 2, 28)


def test_うるう年に終わるならうるう日まで() -> None:
    assert expiry_date(date(2024, 2, 29), 20) == date(2044, 2, 29)
```

<!-- replay: run -->
```text
1 failed, 3 passed
```

失敗したのは、1 つ目です。2034 年 2 月 29 日という日付は作れないので、`replace` が `ValueError` を起こします。年を足すだけの実装は、ほとんどの日付で正しい答えを返すので、うるう日のテストがなければ、誤りに気づきません。

### Green: 期間の計算の決まりのとおりに書く

2.3 の決まりを、そのまま順に書きます。

1. 初日を数えないので、数え始めは翌日（`first`）
2. `first` の、`years` 年後の応当日を作る
3. 応当日がなければ（`ValueError`）、その月の末日。応当日がないのは 2 月 29 日だけなので、2 月 28 日
4. 応当日があれば、その前日

<!-- replay: set practice/chapter02/term.py -->
```python
from datetime import date, timedelta


def expiry_date(origin: date, years: int) -> date:
    """起算日 origin から years 年の期間が満了する日。初日は数えず、暦で数える。"""
    first = origin + timedelta(days=1)
    try:
        anniversary = first.replace(year=first.year + years)
    except ValueError:
        return date(first.year + years, 2, 28)
    return anniversary - timedelta(days=1)
```

<!-- replay: run -->
```text
4 passed
```

2 月 28 日に出願した場合、数え始めは 2 月 29 日です。10 年後の 2034 年には 2 月 29 日がないので、3 番目の決まりで 2 月 28 日に満了します。結果として、2 月 28 日の出願と 2 月 29 日の出願は、同じ日に満了します。

### Red: 存続期間と出願を値オブジェクトにする

次に、存続期間 `Term` と出願 `Filing` を作ります。テストの `import` を書き換えます。

<!-- replay: imports practice/chapter02/test_term.py -->
```python
import dataclasses
from datetime import date

import pytest

from practice.chapter02.term import (
    PATENT_TERM,
    TRADEMARK_TERM,
    Filing,
    Term,
    expiry_date,
)
```

末尾に、値オブジェクトの 3 つの性質（同じ中身なら等しい、変えられない、作る時に確かめる）と、満了日のテストを足します。

<!-- replay: add practice/chapter02/test_term.py -->
```python
def test_同じ値の存続期間は等しい() -> None:
    assert Term(years=20, counted_from="出願日", renewable=False) == PATENT_TERM


def test_存続期間は作った後に変えられない() -> None:
    with pytest.raises(dataclasses.FrozenInstanceError):
        PATENT_TERM.years = 25  # type: ignore[misc]


def test_年数が0以下の存続期間は作れない() -> None:
    with pytest.raises(ValueError, match="正の数: 0"):
        Term(years=0, counted_from="出願日", renewable=False)


def test_登録日が出願日より前の出願は作れない() -> None:
    with pytest.raises(ValueError, match="登録日が出願日より前"):
        Filing(filed_on=date(2025, 4, 1), registered_on=date(2025, 3, 31))


def test_特許権は出願日から20年() -> None:
    filing = Filing(filed_on=date(2025, 4, 1), registered_on=date(2027, 9, 10))
    assert PATENT_TERM.expiry(filing) == date(2045, 4, 1)


def test_商標権は登録日から10年() -> None:
    filing = Filing(filed_on=date(2015, 11, 2), registered_on=date(2016, 5, 20))
    assert TRADEMARK_TERM.expiry(filing) == date(2026, 5, 20)


def test_商標権は更新すると10年ずつ延びる() -> None:
    filing = Filing(filed_on=date(2015, 11, 2), registered_on=date(2016, 5, 20))
    assert TRADEMARK_TERM.expiry(filing, renewals=2) == date(2046, 5, 20)


def test_特許権は更新できない() -> None:
    filing = Filing(filed_on=date(2025, 4, 1), registered_on=date(2027, 9, 10))
    with pytest.raises(ValueError, match="更新できない権利"):
        PATENT_TERM.expiry(filing, renewals=1)
```

`PATENT_TERM.years = 25` の行の末尾の `# type: ignore[misc]` は、型の検査（mypy）に「この行がエラーになるのは、わざとです」と伝える印です。

<!-- replay: run -->
```text
ImportError: cannot import name 'PATENT_TERM'
```

### Green: 完成した実装

`term.py` を、次の内容に書き換えます。ここまでの `expiry_date` は、そのまま残します。

<!-- replay: set practice/chapter02/term.py -->
```python
from dataclasses import dataclass
from datetime import date, timedelta

# 存続期間を数え始める日（起算日）の種類
COUNTED_FROM = ("出願日", "登録日")


def expiry_date(origin: date, years: int) -> date:
    """起算日 origin から years 年の期間が満了する日。初日は数えず、暦で数える。"""
    first = origin + timedelta(days=1)
    try:
        anniversary = first.replace(year=first.year + years)
    except ValueError:
        return date(first.year + years, 2, 28)
    return anniversary - timedelta(days=1)


@dataclass(frozen=True)
class Filing:
    """出願"""

    filed_on: date
    registered_on: date

    def __post_init__(self) -> None:
        if self.registered_on < self.filed_on:
            raise ValueError("登録日が出願日より前になっている")


@dataclass(frozen=True)
class Term:
    """存続期間"""

    years: int
    counted_from: str
    renewable: bool

    def __post_init__(self) -> None:
        if self.years <= 0:
            raise ValueError(f"存続期間の年数は正の数: {self.years}")
        if self.counted_from not in COUNTED_FROM:
            raise ValueError(f"起算日の種類が違う: {self.counted_from}")

    def expiry(self, filing: Filing, renewals: int = 0) -> date:
        if renewals and not self.renewable:
            raise ValueError("更新できない権利")
        origin = filing.filed_on
        if self.counted_from == "登録日":
            origin = filing.registered_on
        return expiry_date(origin, self.years * (renewals + 1))


PATENT_TERM = Term(years=20, counted_from="出願日", renewable=False)
UTILITY_MODEL_TERM = Term(years=10, counted_from="出願日", renewable=False)
DESIGN_TERM = Term(years=25, counted_from="出願日", renewable=False)
TRADEMARK_TERM = Term(years=10, counted_from="登録日", renewable=True)


def term_for(kind: str) -> Term:
    """産業財産権の種類から、存続期間を返す。"""
    if kind == "特許権":
        return PATENT_TERM
    if kind == "実用新案権":
        return UTILITY_MODEL_TERM
    if kind == "意匠権":
        return DESIGN_TERM
    if kind == "商標権":
        return TRADEMARK_TERM
    raise ValueError(f"存続期間を扱わない権利: {kind}")


@dataclass(frozen=True)
class RegisteredRight:
    """登録された権利"""

    name: str
    kind: str
    filing: Filing
    term: Term

    def expiry(self, renewals: int = 0) -> date:
        return self.term.expiry(self.filing, renewals)
```

<!-- replay: run -->
```text
12 passed
```

読みどころは、次の 4 つです。

- **満了日の計算は 1 か所だけ**: `Term.expiry` は、起算日を選び、年数を掛けて、`expiry_date` に任せます。うるう日の扱いを、ほかの場所に書きません。第 4 章（新規性喪失の例外の 1 年）と第 5 章（審査請求の 3 年）でも、この関数を使います
- **更新は、年数を延ばすこと**: 更新すると、前の期間が終わった時から、また 10 年続きます。2 回更新すれば、登録日から 30 年です。`renewals` の既定値は 0 なので、更新しないときは書かずに済みます
- **作る時に確かめる**: `__post_init__` が、誤った組を作らせません。作った後は変えられないので、一度確かめれば、ずっと正しいままです
- **登録された権利は、2 つの値オブジェクトを持つ**: `RegisteredRight` は、出願と存続期間を属性に持ち、満了日の計算をそれらに頼みます。権利の名前を変えたいときも、値オブジェクトなので、新しく作り直します（変更を追いかける「エンティティ」は、第 6 章で学びます）

完成形のテストには、ここまでの 12 件に加えて、年数が 1 の存続期間（0 との境界）、出願が変えられないこと、起算日の種類の確かめ、出願日と登録日が同じ日の出願、権利の種類から存続期間を引く `term_for`、`RegisteredRight` のテストがあります。

```bash
uv run pytest test/chapter02
```

```text
19 passed
```

### 予想の答え合わせ

まず、図です。次のクラス図は、完成した実装から生成したものです。

<!-- diagram: ch02-term -->
```plantuml
@startuml
title 存続期間（第 2 章）
hide empty members
class "RegisteredRight「登録された権利」" as RegisteredRight {
  + name: str
  + kind: str
  + expiry(renewals: int): date
}
class "Filing「出願」" as Filing {
  + filed_on: date
  + registered_on: date
}
class "Term「存続期間」" as Term {
  + years: int
  + counted_from: str
  + renewable: bool
  + expiry(filing: Filing, renewals: int): date
}
RegisteredRight --> "1" Filing : filing
RegisteredRight --> "1" Term : term
@enduml
```

見比べる観点です。

- **出願と存続期間を、属性ではなく関連にしたか**: 「登録された権利」の箱には、名前と種類だけがあります。出願日・登録日・年数は、それぞれの値オブジェクトの箱にあり、矢印でつながっています。関連の先の名前（`filing`、`term`）が、コードの属性の名前です
- **多重度を書いたか**: 1 つの権利は、出願を 1 つ、存続期間を 1 つ持ちます（矢印の先の `1`）。1 つの存続期間（特許権の 20 年）は、多くの権利から共有されます
- **満了日を属性にしなかったか**: 満了日は、出願と存続期間から決まるので、操作 `expiry` です。属性にすると、出願日を直したのに満了日が古いまま、という食い違いが起こりえます

次の図は、畳める傘の特許権を、具体的な値で描いた **オブジェクト図** です。クラス図が「どんな値を持てるか」の型紙なのに対し、オブジェクト図は「この権利は、実際にこの値を持っている」という 1 つの例です。箱の名前の `:RegisteredRight` は、「`RegisteredRight` クラスの、名前のないインスタンス」という意味です。

<!-- diagram: ch02-umbrella -->
```plantuml
@startuml
title 畳める傘の特許権（第 2 章）
object ":RegisteredRight「登録された権利」" as o1 {
  name = '畳める傘'
  kind = '特許権'
}
object ":Filing「出願」" as o2 {
  filed_on = datetime.date(2024, 2, 29)
  registered_on = datetime.date(2026, 7, 1)
}
object ":Term「存続期間」" as o3 {
  years = 20
  counted_from = '出願日'
  renewable = False
}
o1 --> o2 : filing
o1 --> o3 : term
@enduml
```

次に、問いの答えです。次の内容を `practice/chapter02/answer.py` に保存して、`uv run python -m practice.chapter02.answer` で実行します。

```python
from datetime import date

from lib.chapter02.term import PATENT_TERM, Filing, RegisteredRight, Term, term_for


def right(name: str, kind: str, filed_on: date, registered_on: date) -> RegisteredRight:
    return RegisteredRight(name, kind, Filing(filed_on, registered_on), term_for(kind))


umbrella = right("畳める傘", "特許権", date(2024, 2, 29), date(2026, 7, 1))
clip = right("傘の骨の留め具", "実用新案権", date(2024, 2, 29), date(2024, 6, 3))
handle = right("傘の柄のデザイン", "意匠権", date(2025, 4, 1), date(2025, 12, 10))
logo = right("ロゴ", "商標権", date(2015, 11, 2), date(2016, 5, 20))
print(umbrella.name, umbrella.expiry())
print(clip.name, clip.expiry())
print(handle.name, handle.expiry(), "登録日から数えると", Term(25, "登録日", False).expiry(handle.filing))
print(logo.name, logo.expiry(), "2 回更新すると", logo.expiry(renewals=2))
print(Term(20, "出願日", False) == PATENT_TERM)
```

```text
畳める傘 2044-02-29
傘の骨の留め具 2034-02-28
傘の柄のデザイン 2050-04-01 登録日から数えると 2050-12-10
ロゴ 2026-05-20 2 回更新すると 2046-05-20
True
```

- 1 つ目の問い: 2044 年 2 月 29 日です。2044 年はうるう年なので、出願日と同じ月・同じ日に満了します
- 2 つ目の問い: 2034 年 2 月 28 日です。2034 年には 2 月 29 日がないので、日にちが 1 の答えと違います
- 3 つ目の問い: 2050 年 4 月 1 日です。登録日から数えた場合（2050 年 12 月 10 日）より、約 8 か月短くなります。出願から登録までにかかった期間の分だけ、権利のある期間が短くなります
- 4 つ目の問い: 最初の満了日は 2026 年 5 月 20 日で、2 回更新すると 2046 年 5 月 20 日です
- 5 つ目の問い: 同じものとして扱います（`True`）。値オブジェクトは、中身が同じなら等しくなります

## 2.5 規則で言うと

1. **値の組は、値オブジェクトにする。** 中身で等しさを決め、作った後は変えない
2. **正しくない組は、作らせない。** 作る時に確かめれば、使う側で毎回確かめずに済む
3. **期間の計算は、1 つの関数にまとめる。** 境界（うるう日・月末）のテストを、その関数に集める
4. **計算で決まる値は、持たずに計算する。** 満了日を属性にしない

| 混同しやすい点 | 違い |
| :--- | :--- |
| 権利の始まりと、存続期間の起算日 | 4 つの権利は、どれも登録で始まります。起算日は、終わりを数える基準の日で、特許権・実用新案権・意匠権は出願日、商標権は登録日です。モデルでは、`Filing` の 2 つの日付のどちらを `Term` が選ぶかの違いです |
| 更新と延長 | 商標権の更新は、申請すれば何回でも 10 年ずつ延びます。特許権の延長は、審査の遅れや、医薬品の承認の手続きで実施できなかった期間を補うための、別の制度です（この章では扱いません） |
| 値オブジェクトと、ただのクラス | 第 1 章の `IntellectualProperty` は、作った後に属性を書き換えられました。`Term` は書き換えられず、書き換えようとすると `FrozenInstanceError` になります |

**このモデルが成り立たない場面**: 特許権の存続期間の延長（特許法 第 67 条 第 2 項・第 4 項）は扱いません。存続期間の途中でも、特許料・登録料を納めなければ、権利は消えます（第 5 章で状態として扱います）。2020 年 3 月 31 日以前に出願した意匠権は、登録の日から 20 年です。手続きの期限（第 5 章）は、末日が休日なら翌日に延びますが（特許法 第 3 条 第 2 項）、存続期間の満了日は延びません。この連載のモデルは学習用です。実際の満了日は、特許庁の登録の記録で確かめてください。

## 2.6 練習問題

| 種類 | 問題 |
| :--- | :--- |
| 想起 | 本文を閉じて、`expiry_date` を書いてください。うるう日のテストから先に書きます |
| 生成 | 意匠権を、2020 年 3 月 31 日以前の出願の決まり（登録の日から 20 年）で表す存続期間を作り、傘の柄のデザインの満了日を計算するテストを書いてください |
| 多様 | 次の満了日を、手で答えてから確かめてください。(a) 2023 年 3 月 1 日に出願した特許権、(b) 2028 年 2 月 29 日に登録した商標権（更新なし）、(c) (b) を 1 回更新したとき |
| 図 | 傘の骨の留め具の実用新案権のオブジェクト図を描いてください |

??? note "解答（先に自分で取り組んでから、開いてください）"

    **想起**: 本文の完成形と見比べます。初日を数えないこと（翌日から数える）と、応当日がないときに `ValueError` を受け止めていることを確かめてください。

    **生成**: 改正前の決まりも、同じ `Term` の値を変えるだけで表せます。

    ```python
    def test_改正前の意匠権は登録日から20年() -> None:
        old_design = Term(years=20, counted_from="登録日", renewable=False)
        filing = Filing(filed_on=date(2019, 4, 1), registered_on=date(2019, 12, 10))
        assert old_design.expiry(filing) == date(2039, 12, 10)
    ```

    **多様**: (a) 2043 年 3 月 1 日、(b) 2038 年 2 月 28 日（2038 年に 2 月 29 日はない）、(c) 2048 年 2 月 29 日（2048 年はうるう年）。

    ```python
    def test_多様の解答() -> None:
        patent = Filing(filed_on=date(2023, 3, 1), registered_on=date(2025, 1, 6))
        mark = Filing(filed_on=date(2027, 9, 1), registered_on=date(2028, 2, 29))
        assert PATENT_TERM.expiry(patent) == date(2043, 3, 1)
        assert TRADEMARK_TERM.expiry(mark) == date(2038, 2, 28)
        assert TRADEMARK_TERM.expiry(mark, renewals=1) == date(2048, 2, 29)
    ```

    (b) と (c) の満了日は、更新の 1 回目の後で日にちが変わります。更新の後の期間も、最初の登録日から数えるからです。

    **図**: 畳める傘の図と同じ形で、値だけが違います。

    <!-- diagram: manual -->
    ```plantuml
    @startuml
    object ":RegisteredRight「登録された権利」" as o1 {
      name = '傘の骨の留め具'
      kind = '実用新案権'
    }
    object ":Filing「出願」" as o2 {
      filed_on = 2024-02-29
      registered_on = 2024-06-03
    }
    object ":Term「存続期間」" as o3 {
      years = 10
      counted_from = '出願日'
      renewable = False
    }
    o1 --> o2 : filing
    o1 --> o3 : term
    @enduml
    ```

## 2.7 振り返り

- 予想の 1・2 の答えは、一致しましたか。年を足すだけの計算で答えていませんでしたか
- 「満了日を属性にしない」理由を、自分の言葉で説明できますか
- 身の回りで、「中身が同じなら同じもの」として扱っている値（金額、住所、色など）を 3 つ挙げてみてください

## 2.8 まとめ

- 存続期間を、年数・起算日の種類・更新できるかの組の値オブジェクト `Term` にした。出願日と登録日も、値オブジェクト `Filing` にした
- 値オブジェクトは、中身が同じなら等しく、作った後は変えられない。作る時に正しさを確かめる
- 期間の計算（初日を数えない、暦で数える、応当日がなければ月の末日）を `expiry_date` にまとめ、うるう日の境界をテストで確かめた
- オブジェクト図で、具体的な権利の値を描いた

第 3 章では、4 つの産業財産権の違い（審査の有無、出願公開の有無、争う制度）を、列挙型と辞書で比べられるようにします。
