---
type: Article
title: "第 11 章: 履歴と有効期間で役員の任期を追う"
description: "取締役・監査役・会計参与・会計監査人の任期と、就任と退任の履歴、兼任の禁止を題材に、有効期間（始まりと終わり）を持つ関連クラスと、ある日の状態や期間の重なりを問い合わせる SQL を作る。第 2 部の到達チェックつき。"
tags: [article,business-law-programming,python]
status: draft
generated: { by: claude-code, at: 2026-12-05T00:00:00Z }
---

# 第 11 章: 履歴と有効期間で役員の任期を追う

## 11.1 この章の地図

取締役や監査役は、株主総会で選ばれ、**任期** が終わると退任します。再び選ばれれば、また就任します。会社には、「いつ、誰が、どの役員だったか」の **履歴** が残ります。第 10 章の機関設計は「今」の 1 枚の写真でしたが、この章では、時間とともに変わる役員の顔ぶれを扱います。

この章では、就任を、始まりと終わりの日（**有効期間**）を持つ **関連クラス** にします。会社と役員等は多対多（1 人が何社の役員にも、1 社に何人の役員も）で、その関連そのものが、役割と期間という属性を持ちます。

| 項目 | 内容 |
| :--- | :--- |
| 経営法務の題材 | 役員等の任期（取締役・監査役・会計参与・会計監査人。伸長と短縮）、任期の終わりの数え方（事業年度と定時株主総会）、監査役の兼任の禁止、委員会型の会社の任期 |
| 新しく使う Python | `calendar.monthrange`（月の末日）、`itertools.combinations`（2 つずつの組） |
| 新しく使うモデリング | 履歴と有効期間（始まりを含み終わりを含まない）、関連クラス、期間の重なりを SQL で問い合わせる |
| 完成形 | 列挙型 `OfficerRole`「役員等の役割」、値オブジェクト `Appointment`「就任」、`term_years`・`term_end`・`active_on`・`concurrent_violations`、表 `officer`・`appointment` と `officers_as_of`・`conflicting_appointments` |
| ファイル | 実装: `lib/chapter11/officers.py`／共通データ: `data/officer.csv`・`data/appointment.csv`／テスト: `test/chapter11/`（自分で書くときは `practice/chapter11/`） |
| 前提 | 第 2 章（期間の計算）、第 8 章（表）、第 10 章（違反の一覧） |

### 用語とコードの対応

| 経営法務の言葉 | 意味 | コードの名前 |
| :--- | :--- | :--- |
| 役員等 | 取締役・会計参与・監査役（役員）と、会計監査人 | `officer` テーブル、`OfficerRole` |
| 任期 | 役員等が在任する期間。年数と、終わる時が条文で決まる | `term_years`、`term_end` |
| 事業年度 | 会社の会計の 1 年。架空技研は 4 月 1 日から 3 月 31 日 | `fiscal_year_end_month` |
| 定時株主総会 | 事業年度ごとに、決算の後に開く株主総会 | — |
| 就任・退任 | 役員等になること・やめること | `Appointment`、`appointment` テーブル |
| 兼任の禁止 | 監査役は、同じ会社の取締役を兼ねられない | `concurrent_violations` |

## 11.2 予想する

架空技研の事業年度は、4 月 1 日から 3 月 31 日です。定時株主総会は、毎年 6 月の下旬に開きます。役員等は O1〜O7 の記号で呼びます。

1. 2025 年 6 月 27 日の定時株主総会で選ばれた取締役の任期は、どの事業年度の定時株主総会で終わりますか
2. 臨時株主総会で、2024 年 3 月 30 日に選ばれた取締役と、3 月 31 日に選ばれた取締役の任期は、それぞれ何年の 3 月 31 日に終わる事業年度の定時株主総会までですか
3. 架空技研（公開会社ではない）は、定款で取締役の任期を 10 年にできますか。監査役の任期を 2 年に短くできますか
4. O5 は、2025 年 6 月 27 日の定時株主総会の終わりに監査役を退任し、同じ総会で取締役に選ばれて、その日に就任しました。監査役と取締役の兼任の禁止に反しますか
5. 2023 年 6 月 23 日（定時株主総会の日）の役員はだれですか。この日に、O3 が退任し、O4 が就任しました
6. **図を描く**: 会社・役員等・就任の 3 つの表の ER 図を描いてください。就任には、役割と、始まりの日と、終わりの日（在任中は空）を持たせます

図の枠の例です。

<!-- diagram: manual -->
```plantuml
@startuml
hide circle
entity "?「役員等」" as officer {
  * id : INTEGER <<PK>>
  --
  * code : TEXT
}
entity "?「就任」" as appointment {
  * id : INTEGER <<PK>>
  --
  ?
}
officer ||--o{ appointment : ?
@enduml
```

## 11.3 任期と兼任

### 任期の年数

任期の年数は、役員等ごとに決まっています（2026 年 12 月 5 日に、会社法の条文で確かめました）。

| 役員等 | 任期 | 短縮 | 伸長（公開会社でない会社） | 条文 |
| :--- | :--- | :--- | :--- | :--- |
| 取締役 | 2 年 | 定款・総会の決議でできる | 定款で 10 年まで | 第 332 条 第 1 項・第 2 項 |
| 監査役 | 4 年 | できない | 定款で 10 年まで | 第 336 条 第 1 項・第 2 項 |
| 会計参与 | 2 年 | 取締役と同じ | 取締役と同じ | 第 334 条（第 332 条を準用） |
| 会計監査人 | 1 年 | — | — | 第 338 条 第 1 項 |

- 監査役は、取締役を監査する役目なので、任期を短くして身分を不安定にすることができません
- 委員会型の会社（監査等委員会設置会社の監査等委員でない取締役、指名委員会等設置会社の取締役）の任期は 1 年です（第 332 条 第 3 項・第 6 項）。この章のモデルでは扱いません
- 会計監査人は、定時株主総会で別の決議がなければ、再任したものとみなされます（第 338 条 第 2 項）

### 任期の終わりの数え方

任期は、「選任後 2 年 **以内に終了する事業年度のうち最終のもの** に関する定時株主総会の終結の時まで」です（第 332 条 第 1 項）。日付で 2 年ちょうどではありません。

2025 年 6 月 27 日に選ばれた取締役の場合、2 年後の 2027 年 6 月 27 日までに終わる事業年度は、2026 年 3 月 31 日と 2027 年 3 月 31 日に終わる 2 つです。最後のものは、2027 年 3 月 31 日に終わる事業年度で、任期はその定時株主総会（2027 年 6 月）が終わる時までです。

この章のモデルでは、次のように数えます。

1. 選ばれた日から、任期の年数の期間が満了する日を求める（第 2 章の `expiry_date`。初日を数えないので、多くは年数後の応当日）
2. その日までに終わる事業年度の末日のうち、最後のものを求める
3. 任期は、その事業年度の定時株主総会が終わる時まで（総会の日は会社が決めるので、事業年度の末日を返す）

### 兼任の禁止

監査役は、その会社や子会社の取締役・支配人などの使用人を兼ねられません（第 335 条 第 2 項）。自分の仕事を自分で監査することになるからです。同じ人の、監査役の就任と取締役の就任の **期間が重なれば**、違反です。

### 有効期間は「始まりを含み、終わりを含まない」

就任の期間を、始まりの日（`valid_from`）と終わりの日（`valid_to`）の組で表します。この連載では、**始まりの日を含み、終わりの日を含まない** とします。在任中は、終わりの日を空（`None`、表では `NULL`）にします。

- 退任の日と、次の就任の日を同じ日にすると、期間がすき間なく、重ならずにつながります。O5 の監査役の終わりの日と、取締役の始まりの日は、どちらも 2025 年 6 月 27 日です
- ある日 `day` に在任しているかは、`valid_from <= day` かつ（`valid_to` が空か `day < valid_to`）で調べます
- 2 つの期間 A と B が重なるのは、「A の始まりが B の終わりより前」かつ「B の始まりが A の終わりより前」のときです

## 11.4 ドメインモデル

### Red: 任期のテストを書く

`practice/chapter11/test_officers.py` に書きます。

<!-- replay: set practice/chapter11/test_officers.py -->
```python
from datetime import date

import pytest

from practice.chapter11.officers import OfficerRole, term_end, term_years

R = OfficerRole


def test_任期の年数は役員ごとに決まっている() -> None:
    assert [term_years(role) for role in R] == [2, 4, 2, 1]


def test_公開会社でなければ定款で10年まで伸ばせる() -> None:
    assert term_years(R.DIRECTOR, public=False, articles_years=10) == 10
    assert term_years(R.AUDITOR, public=False, articles_years=10) == 10
    assert term_years(R.ACCOUNTING_ADVISOR, public=False, articles_years=10) == 10
    with pytest.raises(ValueError, match="10 年"):
        term_years(R.DIRECTOR, public=False, articles_years=11)


def test_公開会社と会計監査人は任期を伸ばせない() -> None:
    with pytest.raises(ValueError, match="取締役の任期は伸ばせない"):
        term_years(R.DIRECTOR, public=True, articles_years=3)
    with pytest.raises(ValueError, match="会計監査人の任期は伸ばせない"):
        term_years(R.ACCOUNTING_AUDITOR, public=False, articles_years=2)


def test_取締役は任期を短くできるが監査役はできない() -> None:
    assert term_years(R.DIRECTOR, articles_years=1) == 1
    assert term_years(R.DIRECTOR, articles_years=2) == 2
    assert term_years(R.ACCOUNTING_ADVISOR, articles_years=1) == 1
    with pytest.raises(ValueError, match="取締役の任期は伸ばせない"):
        term_years(R.DIRECTOR, articles_years=3)
    with pytest.raises(ValueError, match="監査役の任期は短くできない"):
        term_years(R.AUDITOR, articles_years=3)
    with pytest.raises(ValueError, match="1 年以上"):
        term_years(R.DIRECTOR, articles_years=0)


def test_任期は選任後の年数以内に終わる最後の事業年度の定時総会まで() -> None:
    assert term_end(date(2025, 6, 27), years=2) == date(2027, 3, 31)
    assert term_end(date(2024, 6, 28), years=2) == date(2026, 3, 31)
    assert term_end(date(2021, 6, 25), years=4) == date(2025, 3, 31)


def test_選任の日がちょうど事業年度の末日なら年数後の末日まで() -> None:
    assert term_end(date(2024, 3, 31), years=2) == date(2026, 3, 31)
    assert term_end(date(2024, 4, 1), years=2) == date(2026, 3, 31)
    assert term_end(date(2024, 3, 30), years=2) == date(2025, 3, 31)
```

<!-- replay: run -->
```text
ModuleNotFoundError
```

### Green: 役割に任期の規則を持たせる

<!-- replay: set practice/chapter11/officers.py -->
```python
import calendar
from datetime import date
from enum import Enum

from lib.chapter02.term import expiry_date

MAX_EXTENDED_YEARS = 10  # 公開会社でない会社が定款で伸ばせる任期の上限


class OfficerRole(Enum):
    """役員等の役割"""

    DIRECTOR = ("取締役", 2, True, True)
    AUDITOR = ("監査役", 4, False, True)
    ACCOUNTING_ADVISOR = ("会計参与", 2, True, True)
    ACCOUNTING_AUDITOR = ("会計監査人", 1, False, False)

    def __init__(
        self, label: str, years: int, can_shorten: bool, can_extend: bool
    ) -> None:
        self.label = label
        self.years = years  # 任期の年数
        self.can_shorten = can_shorten  # 定款や決議で短くできるか
        self.can_extend = can_extend  # 公開会社でなければ定款で伸ばせるか


def term_years(
    role: OfficerRole, public: bool = True, articles_years: int | None = None
) -> int:
    """任期の年数。定款で定めた年数（articles_years）が規則に合うかも確かめる。"""
    if articles_years is None or articles_years == role.years:
        return role.years
    if articles_years < 1:
        raise ValueError("任期は 1 年以上でなければならない")
    if articles_years < role.years:
        if not role.can_shorten:
            raise ValueError(f"{role.label}の任期は短くできない")
        return articles_years
    if public or not role.can_extend:
        raise ValueError(f"{role.label}の任期は伸ばせない")
    if articles_years > MAX_EXTENDED_YEARS:
        raise ValueError(f"任期は {MAX_EXTENDED_YEARS} 年までしか伸ばせない")
    return articles_years


def _month_end(year: int, month: int) -> date:
    return date(year, month, calendar.monthrange(year, month)[1])


def term_end(elected_on: date, years: int, fiscal_year_end_month: int = 3) -> date:
    """任期が終わる定時株主総会の、事業年度の末日。

    選任の日から years 年の期間が満了する日（第 2 章の expiry_date）までに終わる
    事業年度のうち、最後のもの。任期は、この事業年度の定時株主総会が終わる時に終わる。
    """
    limit = expiry_date(elected_on, years)
    end = _month_end(limit.year, fiscal_year_end_month)
    if end > limit:
        end = _month_end(limit.year - 1, fiscal_year_end_month)
    return end
```

<!-- replay: run -->
```text
6 passed
```

- **役割ごとの違いは、列挙型の値に持たせる**（第 9 章の決議の種類と同じ）。年数・短縮できるか・伸長できるかの 3 つです
- **`term_years` は、定款の年数を検査する**: 定款で定めなければ（`None`）既定の年数です。短くするなら、短縮できる役割か。長くするなら、公開会社でなく、伸長できる役割で、10 年以下か。この順にガードで調べます
- **`calendar.monthrange(年, 月)`** は、（その月の 1 日の曜日, その月の日数）の組を返します。日数が、その月の末日です
- **任期の終わりは、満了の日 `limit` 以前の、最後の事業年度の末日**: 満了の日は、第 2 章の `expiry_date` を使い回します（2023 年 2 月 28 日に 1 年なら、うるう年の 2024 年 2 月 29 日）。満了の日の年の事業年度の末日が、満了の日より後なら、1 年前の末日にします。予想の問い 2 は、この 1 行の境目です

### Red: 就任と兼任のテストを書く

`import` の行を書き換えて、テストを足します。

<!-- replay: imports practice/chapter11/test_officers.py -->
```python
from datetime import date

import pytest

from lib.chapter10.organ_design import Violation
from practice.chapter11.officers import (
    Appointment,
    OfficerRole,
    active_on,
    concurrent_violations,
    term_end,
    term_years,
)

R = OfficerRole
```

<!-- replay: add practice/chapter11/test_officers.py -->
```python
def test_就任は始まりを含み終わりを含まない() -> None:
    a = Appointment("O5", R.AUDITOR, date(2021, 6, 25), date(2025, 6, 27))
    assert a.is_active(date(2021, 6, 25)) is True
    assert a.is_active(date(2025, 6, 26)) is True
    assert a.is_active(date(2025, 6, 27)) is False
    assert a.is_active(date(2021, 6, 24)) is False
    assert (
        Appointment("O1", R.DIRECTOR, date(2025, 6, 27)).is_active(date(2099, 1, 1))
        is True
    )


APPOINTMENTS = [
    Appointment("O5", R.AUDITOR, date(2021, 6, 25), date(2025, 6, 27)),
    Appointment("O5", R.DIRECTOR, date(2025, 6, 27)),
    Appointment("O6", R.AUDITOR, date(2025, 6, 27)),
]


def test_ある日に在任している就任を選ぶ() -> None:
    assert active_on(APPOINTMENTS, date(2025, 6, 26)) == [APPOINTMENTS[0]]
    assert active_on(APPOINTMENTS, date(2025, 6, 27)) == APPOINTMENTS[1:]


def test_監査役を退いた日に取締役になるのは兼任でない() -> None:
    assert concurrent_violations(APPOINTMENTS) == []
    assert concurrent_violations(APPOINTMENTS[::-1]) == []


def test_監査役と取締役の期間が重なると兼任の違反() -> None:
    appointments = [
        Appointment("O5", R.AUDITOR, date(2021, 6, 25), date(2025, 6, 28)),
        Appointment("O5", R.DIRECTOR, date(2025, 6, 27)),
        Appointment("O6", R.DIRECTOR, date(2021, 6, 25)),
    ]
    assert concurrent_violations(appointments) == [
        Violation("第 335 条 第 2 項", "O5 は監査役と取締役を兼ねている")
    ]
```

<!-- replay: run -->
```text
ImportError: cannot import name 'Appointment'
```

### Green: 有効期間を持つ就任

`import` の行を書き換え、末尾に足します。

<!-- replay: imports practice/chapter11/officers.py -->
```python
import calendar
from dataclasses import dataclass
from datetime import date
from enum import Enum
from itertools import combinations

from lib.chapter02.term import expiry_date
from lib.chapter10.organ_design import Violation
```

<!-- replay: add practice/chapter11/officers.py -->
```python
@dataclass(frozen=True)
class Appointment:
    """就任"""

    officer: str
    role: OfficerRole
    valid_from: date
    valid_to: date | None = None  # None は在任中

    def __post_init__(self) -> None:
        if self.valid_to is not None and self.valid_to <= self.valid_from:
            raise ValueError("終わりは始まりより後でなければならない")

    def is_active(self, day: date) -> bool:
        """始まりを含み、終わりを含まない。"""
        return self.valid_from <= day and (self.valid_to is None or day < self.valid_to)

    def overlaps(self, other: "Appointment") -> bool:
        ends_after = self.valid_to is None or other.valid_from < self.valid_to
        other_ends_after = other.valid_to is None or self.valid_from < other.valid_to
        return ends_after and other_ends_after


def active_on(appointments: list[Appointment], day: date) -> list[Appointment]:
    """ある日に在任している就任。"""
    return [a for a in appointments if a.is_active(day)]


INCOMPATIBLE = frozenset({OfficerRole.AUDITOR, OfficerRole.DIRECTOR})


def concurrent_violations(appointments: list[Appointment]) -> list[Violation]:
    """同じ人が、監査役と取締役の期間を重ねて持っていれば違反。"""
    return [
        Violation("第 335 条 第 2 項", f"{a.officer} は監査役と取締役を兼ねている")
        for a, b in combinations(appointments, 2)
        if a.officer == b.officer and {a.role, b.role} == INCOMPATIBLE and a.overlaps(b)
    ]
```

<!-- replay: run -->
```text
10 passed
```

- **`is_active` と `overlaps` は、11.3 節の 2 つの条件をそのまま書いたもの**: 終わりが `None` なら、「終わりより前」はいつも成り立ちます
- **`combinations(appointments, 2)`** は、並びから 2 つずつの組を、重ならずにすべて作ります。同じ人で、役割の組が {監査役, 取締役} で、期間が重なる組を、第 10 章の `Violation` にします

完成形のテストには、ここまでの 10 件に加えて、事業年度の末日の月を変える場面（うるう年の 2 月末を含む）、終わりが始まりより後であること、並びの順を逆にしても兼任にならないこと、ほかの人の就任とは兼任にならないことのテストがあります。

## 11.5 データモデル

### 就任の表

会社と役員等のあいだの就任を、表にします。第 8 章の表のスキーマに、役員等と就任の表を足します。

```python
OFFICER_SCHEMA = """
CREATE TABLE officer (  -- 役員等
    id INTEGER PRIMARY KEY,
    code TEXT NOT NULL UNIQUE
);
CREATE TABLE appointment (  -- 就任
    id INTEGER PRIMARY KEY,
    company_id INTEGER NOT NULL REFERENCES company (id),
    officer_id INTEGER NOT NULL REFERENCES officer (id),
    role TEXT NOT NULL
        CHECK (role IN ('取締役', '監査役', '会計参与', '会計監査人')),
    valid_from TEXT NOT NULL,
    valid_to TEXT CHECK (valid_to IS NULL OR valid_from < valid_to)
);
"""
```

- **就任は、会社と役員等の関連クラス**: 2 つの外部キーで、会社と役員等を指します。同じ人が、同じ会社で、何度も（再任・役割の変更）就任するので、2 つの外部キーの組は主キーにできません。番号（`id`）を主キーにします
- **日付は文字列で持つ**: SQLite には日付の型がないので、`2025-06-27` の形（ISO 8601）の文字列で持ちます。この形の文字列は、辞書の順が日付の順と同じなので、`<` で比べられます
- **終わりは始まりより後**: `CHECK (valid_to IS NULL OR valid_from < valid_to)` は、同じ行の 2 つの列を比べる制約です（第 10 章）
- **役割は、列挙型の 4 つの値に限る**: `CHECK (role IN (...))` で、表に入る値を限ります

`data/appointment.csv` には、2021 年から 2026 年までの 14 件の就任があります。先頭と、O5 の 2 件は、次のとおりです。

```text
id,company_id,officer_id,role,valid_from,valid_to
1,1,1,取締役,2021-06-25,2023-06-23
4,1,5,監査役,2021-06-25,2025-06-27
12,1,5,取締役,2025-06-27,
```

終わりの日が空の行は、在任中です。`load_csv`（第 8 章）が、空の値を `NULL` にします。

### ある日の役員と、期間の重なりを問い合わせる

```python
def connect_officers() -> sqlite3.Connection:
    """第 8 章の表に、役員等と就任の表を足したデータベースを作る。"""
    connection = sqlite3.connect(":memory:")
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript(SCHEMA + OFFICER_SCHEMA)
    return connection


def load_officer_sample(connection: sqlite3.Connection) -> None:
    """共通データ（第 8 章の表と、役員等・就任）を入れる。"""
    load_sample(connection)
    for table in ["officer", "appointment"]:
        load_csv(connection, table, DATA_DIR / f"{table}.csv")


OFFICERS_AS_OF = """
SELECT officer.code, appointment.role
FROM appointment
JOIN officer ON officer.id = appointment.officer_id
WHERE appointment.company_id = :company
  AND appointment.valid_from <= :day
  AND (appointment.valid_to IS NULL OR :day < appointment.valid_to)
ORDER BY officer.code
"""


def officers_as_of(
    connection: sqlite3.Connection, company_id: int, day: date
) -> list[tuple[str, str]]:
    """ある日の役員等（記号, 役割）を、有効期間の条件で問い合わせる。"""
    params = {"company": company_id, "day": day.isoformat()}
    return connection.execute(OFFICERS_AS_OF, params).fetchall()


CONFLICTS = """
SELECT officer.code, a.valid_from, b.valid_from
FROM appointment AS a
JOIN appointment AS b
  ON b.officer_id = a.officer_id AND b.company_id = a.company_id
JOIN officer ON officer.id = a.officer_id
WHERE a.role = '監査役' AND b.role = '取締役'
  AND a.valid_from < COALESCE(b.valid_to, '9999-12-31')
  AND b.valid_from < COALESCE(a.valid_to, '9999-12-31')
ORDER BY officer.code, a.valid_from
"""


def conflicting_appointments(
    connection: sqlite3.Connection,
) -> list[tuple[str, str, str]]:
    """監査役と取締役の期間が重なる組（記号, 監査役の始まり, 取締役の始まり）。"""
    return connection.execute(CONFLICTS).fetchall()
```

- **`:company` と `:day`** は、名前の付いた値の置き場所です。同じ値を 2 回使うので、`?` の代わりに名前で渡します（`dict` で渡す）
- **同じ表を 2 回使う結合（自己結合）**: `CONFLICTS` は、就任の表に `a` と `b` の 2 つの別名を付け、同じ人・同じ会社の、監査役の行 `a` と取締役の行 `b` の組を作ります。期間が重なる組だけを残します
- **`COALESCE(valid_to, '9999-12-31')`** は、終わりが空（在任中）なら、遠い未来の日付に置き換えます。「終わりより前」の比較を、空の行にも同じ式で書けます

ドメインモデルの `concurrent_violations` と、SQL の `conflicting_appointments` は、同じ規則を 2 か所に書いています。何年分もの就任の表から重なりを探すのは、データベースの中で行う方が、取り出す行が少なくて済みます。共通データに兼任がないことは、`test/data/` のテストが、この問い合わせで確かめています。

完成形のテストには、表から問い合わせる 2 件と、`CHECK` の 1 件があります。章全体のテストは次のとおりです。

```bash
uv run pytest test/chapter11
```

```text
17 passed
```

### 予想の答え合わせ

次の内容を `practice/chapter11/answer.py` に保存して、`uv run python -m practice.chapter11.answer` で実行します。

```python
from datetime import date

from lib.chapter11.officers import (
    OfficerRole,
    conflicting_appointments,
    connect_officers,
    load_officer_sample,
    officers_as_of,
    term_end,
    term_years,
)

print(term_end(date(2025, 6, 27), years=2))
print(term_end(date(2024, 3, 30), years=2), term_end(date(2024, 3, 31), years=2))
print(term_years(OfficerRole.DIRECTOR, public=False, articles_years=10))
try:
    term_years(OfficerRole.AUDITOR, public=False, articles_years=2)
except ValueError as error:
    print(error)
connection = connect_officers()
load_officer_sample(connection)
print(conflicting_appointments(connection))
print(officers_as_of(connection, 1, date(2023, 6, 23)))
```

```text
2027-03-31
2025-03-31 2026-03-31
10
監査役の任期は短くできない
[]
[('O1', '取締役'), ('O2', '取締役'), ('O4', '取締役'), ('O5', '監査役')]
```

- 1 つ目の問い: 2027 年 3 月 31 日に終わる事業年度の定時株主総会（2027 年 6 月）までです
- 2 つ目の問い: 3 月 30 日に選ばれると、2 年後の応当日は 2026 年 3 月 30 日で、その日までに 2026 年 3 月 31 日はまだ来ていません。任期は 2025 年 3 月 31 日に終わる事業年度の定時総会までで、実際には約 1 年 3 か月です。3 月 31 日に選ばれると、応当日の 2026 年 3 月 31 日に事業年度が終わるので、2026 年 3 月 31 日の事業年度の定時総会まで、約 2 年 3 か月です。1 日の違いで、任期が 1 年違います
- 3 つ目の問い: 取締役は、公開会社でなければ、定款で 10 年まで伸ばせます。監査役の任期は、短くできません
- 4 つ目の問い: 反しません。監査役の終わりの日と、取締役の始まりの日が同じで、「終わりを含まない」ので、重なる日がありません
- 5 つ目の問い: O1・O2・O4 の取締役と、O5 の監査役です。O3 は、この日に退任したので（終わりを含まない）、含まれません。O4 は、この日に就任したので（始まりを含む）、含まれます

クラス図と ER 図は、完成した実装とスキーマから生成したものです。

<!-- diagram: ch11-officers -->
```plantuml
@startuml
title 役員等の就任（第 11 章）
hide empty members
class "Appointment「就任」" as Appointment {
  + officer: str
  + valid_from: date
  + valid_to: date | None
  + is_active(day: date): bool
  + overlaps(other: Appointment): bool
}
enum "OfficerRole「役員等の役割」" as OfficerRole {
  DIRECTOR「取締役」
  AUDITOR「監査役」
  ACCOUNTING_ADVISOR「会計参与」
  ACCOUNTING_AUDITOR「会計監査人」
}
Appointment --> "1" OfficerRole : role
@enduml
```

<!-- diagram: ch11-appointment -->
```plantuml
@startuml
title 役員等の就任の履歴（第 11 章）
hide circle
entity "company「株式会社」" as company {
  * id : INTEGER <<PK>>
  --
  * name : TEXT
  * issued_shares : INTEGER
  * share_unit : INTEGER
}
entity "officer「役員等」" as officer {
  * id : INTEGER <<PK>>
  --
  * code : TEXT
}
entity "appointment「就任」" as appointment {
  * id : INTEGER <<PK>>
  --
  * company_id : INTEGER <<FK>>
  * officer_id : INTEGER <<FK>>
  * role : TEXT
  * valid_from : TEXT
  valid_to : TEXT
}
company ||--o{ appointment : company_id
officer ||--o{ appointment : officer_id
@enduml
```

見比べる観点です。

- **就任は、2 つの表を結ぶ表**: 会社と役員等は、就任の表を挟んで多対多です。第 8 章の株式の保有と同じ形ですが、主キーが番号で、同じ組の行が何度も現れます
- **終わりの日だけ `*` がない**: `valid_to` だけが `NULL` を許します（在任中）
- **クラス図の就任は、役員等を文字列で持つ**: ドメインモデルでは、役員等を記号の文字列で持ち、会社を持ちません。1 社の就任の並びを扱うからです。表では、会社と役員等を外部キーで指します。ドメインモデルと表は、同じ概念でも、扱う範囲に合わせて形を変えてよいのです

## 11.6 規則で言うと

1. **時間とともに変わる関連は、有効期間を持つ行にする。** 行を書き換えず、終わりの日を入れて、新しい行を足す
2. **期間は「始まりを含み、終わりを含まない」にそろえる。** 交代の日を、2 つの行に同じ日付で書ける
3. **重なりは、2 つの「より前」の組で調べる。** 終わりが空の行は、遠い未来の日付に置き換えて同じ式にする

| 混同しやすい点 | モデルの違い |
| :--- | :--- |
| 取締役と監査役の任期 | 年数（2 年と 4 年）と、短縮できるか（できる・できない）の違いです。伸長の上限（10 年）は同じです |
| 任期の年数と任期の終わり | 年数は役割の属性、終わりは選任の日と事業年度から計算する値です。日付で年数ちょうどではありません |
| 退任と解任 | 退任は任期の満了などで終わること、解任は株主総会の決議でいつでも終わらせること（第 339 条。決議の種類は第 9 章）です。どちらも、就任の行の終わりの日になります |
| 兼任の禁止と期間の重なり | 同じ日に、同じ人が、監査役と取締役の両方の就任の期間に入っていれば違反です。同じ日の交代は、重なりません |

**このモデルが成り立たない場面**: 委員会型の会社の任期（1 年）、補欠の役員の任期（前の人の残りの期間にそろえる定款の定め）、定款の変更で任期が満了する場面（第 332 条 第 7 項・第 336 条 第 4 項）、会計監査人のみなし再任は扱いません。役員の欠員（任期が終わっても、後任が就任するまで役員の権利と義務を持つ）や、代表取締役の選定、役員の登記も扱いません。

## 11.7 練習問題

| 種類 | 問題 |
| :--- | :--- |
| 想起 | 本文を閉じて、`Appointment.is_active` と `overlaps` を書いてください |
| 生成 | 就任の並びと日付から、その日の取締役の人数を返す関数 `directors_on(appointments: list[Appointment], day: date) -> int` を、テストから書いてください |
| 交互 | 第 10 章の `company_profile` の取締役の人数（`directors`）は、この章の就任の表から求められます。表に人数の列を持つ利点と、持たない利点を、1 つずつ挙げてください |
| 図 | O5 の 2 つの就任（監査役と取締役）を、オブジェクト図に描いてください |

??? note "解答（先に自分で取り組んでから、開いてください）"

    **想起**: 11.3 節の 2 つの条件と見比べてください。終わりが `None` の場合を、先に `or` で書いているかを確かめます。

    **生成**:

    ```python
    def directors_on(appointments: list[Appointment], day: date) -> int:
        active = active_on(appointments, day)
        return sum(1 for a in active if a.role is OfficerRole.DIRECTOR)


    def test_ある日の取締役の人数() -> None:
        appointments = [
            Appointment("O1", OfficerRole.DIRECTOR, date(2021, 6, 25)),
            Appointment("O3", OfficerRole.DIRECTOR, date(2021, 6, 25), date(2023, 6, 23)),
            Appointment("O5", OfficerRole.AUDITOR, date(2021, 6, 25)),
        ]
        assert directors_on(appointments, date(2023, 6, 22)) == 2
        assert directors_on(appointments, date(2023, 6, 23)) == 1
    ```

    **交互**: 列に持つ利点は、機関設計の検査で、就任の表を問い合わせずに人数が分かることです。持たない利点は、就任の表と人数が食い違わないことです（第 8 章で議決権の数を列にしなかったのと同じ理由です）。この連載の共通データでは、両方が一致することを `test/data/` のテストで確かめています。

    **図**:

    <!-- diagram: manual -->
    ```plantuml
    @startuml
    object ":Appointment「就任」" as a1 {
      officer = 'O5'
      role = AUDITOR「監査役」
      valid_from = 2021-06-25
      valid_to = 2025-06-27
    }
    object ":Appointment「就任」" as a2 {
      officer = 'O5'
      role = DIRECTOR「取締役」
      valid_from = 2025-06-27
      valid_to = None
    }
    @enduml
    ```

## 11.8 到達チェック（第 2 部）

第 8〜11 章で学んだことを、**本文を見ずに、白紙に書き出して** 確かめます。書き終えてから、右の列の節と見比べてください。

| # | 白紙に書き出すこと | 見比べる節 |
| :--- | :--- | :--- |
| 1 | ドメインモデル（クラス図）と ER 図の違いを、株主名簿を例に 3 行で説明する | 8.5、9.5 の答え合わせ |
| 2 | 株主総会の決議の判定を、割合の基準（分数と「含むか」）を引数にして書く。普通決議と特別決議で、何が違うか | 9.4 |
| 3 | **図を描く**: 公開会社か × 大会社か の決定表 | 10.5 の答え合わせ |
| 4 | **図を描く**: 会社・役員等・就任の ER 図（有効期間の 2 つの列を含む） | 11.5 の答え合わせ |
| 5 | 「委員会型の会社は監査役を置けない」を、`CHECK` 制約ではなくドメインモデルで確かめる理由 | 10.5 |
| 6 | 2025 年 6 月 27 日に選ばれた取締役の任期の終わりを、数え方とともに書く | 11.3 |

## 11.9 振り返り・まとめ

- 予想の 2 で、1 日の違いで任期が 1 年違うことに気づけましたか。条文の「以内に終了する事業年度のうち最終のもの」を、日付の計算の手順に直してから、コードにしました
- 予想の 4・5 は、「終わりを含まない」の決め方だけで答えが決まりました。履歴を扱うときは、まず期間の端の含み方を決めます

この章では、次のことをしました。

- 役員等の任期の規則を、役割の列挙型と、定款の年数を検査する関数にした
- 任期の終わりを、選任の日・年数・事業年度の末日の月から計算した
- 就任を、有効期間を持つ関連クラスと表にし、ある日の役員と、期間の重なり（兼任）を問い合わせた

第 3 部（第 12 章）からは、会社の設立・資金調達・事業再編を扱います。最初は、株式会社の設立の **手続き** を、アクティビティ図と状態機械図で表し、前提を満たさない手続きを例外で止めます。
