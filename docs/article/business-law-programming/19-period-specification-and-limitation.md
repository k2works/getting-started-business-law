---
type: Article
title: "第 19 章: 期間の仕様と境界値で消滅時効を数える"
description: "債権の消滅時効の 2 つの起算点（知った時と行使できる時）、不法行為と生命・身体の侵害の特則、取消権・詐害行為取消請求・契約不適合の通知の期間、催告による完成猶予と承認による更新を題材に、期間の規則を表にし、満了日の計算を境界値でテストする。"
tags: [article,business-law-programming,python]
status: draft
generated: { by: claude-code, at: 2026-12-06T00:00:00Z }
---

# 第 19 章: 期間の仕様と境界値で消滅時効を数える

## 19.1 この章の地図

第 18 章では、契約から債権が生まれ、保証が債権を支えるところまでを描きました。この章では、債権が **時の経過で消える** 場面、消滅時効を扱います。

時効の規則は、「いつから（起算点）」「何年（期間）」の組です。債権の時効には、起算点が 2 つあります。「知った時から 5 年」と「行使できる時から 10 年」の、**早く来るほう** で完成します。不法行為や、生命・身体の侵害では、年数が変わります。規則を、年数の組を持つ値オブジェクトの **表** にし、満了日の計算は 1 つの関数にします。

第 2 章では、存続期間の満了日を、初日を数えず暦で数えました。この章では、その関数を使い回し、月で数える期間（催告の 6 か月）を足します。

| 項目 | 内容 |
| :--- | :--- |
| 経営法務の題材 | 債権の消滅時効（主観的起算点と客観的起算点）、生命・身体の侵害の特則、不法行為の損害賠償の時効、取消権・詐害行為取消請求・契約不適合の通知の期間、催告による完成猶予、承認による更新、時効の援用 |
| 新しく使う Python | 既定値つきの引数（`known_on: date \| None = None`）を、起算点が分からない場合に使う（第 2 章の `expiry_date` と、第 18 章の `calendar.monthrange` を使い回す） |
| 新しく使うモデリング | 期間の規則の表（起算点と年数の組）、期間の境界値のテスト |
| 完成形 | 値オブジェクト `LimitationRule`「期間の制限の規則」・`Limitation`「時効の進行」、表 `LIMITATION_RULES`、`limitation_deadline`・`expiry_after_months`・`is_time_barred`・`barred_claims` |
| ファイル | 実装: `lib/chapter19/limitation.py`／テスト: `test/chapter19/`（自分で書くときは `practice/chapter19/`） |
| 前提 | 第 2 章（`expiry_date`）、第 18 章（債権の表） |

### 用語とコードの対応

| 経営法務の言葉 | 意味 | コードの名前 |
| :--- | :--- | :--- |
| 主観的起算点 | 債権者が、権利を行使できることを知った時 | `known_on`、`subjective_years` |
| 客観的起算点 | 権利を行使することができる時（不法行為では、行為の時） | `exercisable_on`、`objective_years` |
| 時効の完成 | 期間が満了し、時効の効果を主張できるようになること | `is_time_barred` |
| 完成猶予 | 一定の期間、時効が完成しないこと（催告など） | `demanded_on` |
| 更新 | 時効が、その時から新たに進行を始めること（承認など） | `acknowledged_on` |
| 援用 | 時効の利益を受けると主張すること | —（コードでは扱わない） |

## 19.2 予想する

架空技研の債権の時効を数えます。日付は、どれも暦の日です。

1. 架空技研は、C1 への売掛金（弁済期 2021 年 3 月 31 日）を、弁済期の日から知っています。時効は何日に満了し、何日に完成しますか
2. ある債権は、2020 年 4 月 1 日から行使できましたが、架空技研がそれを知ったのは 2027 年 1 月 10 日でした。時効は何日に満了しますか
3. 不法行為の被害者が、2026 年 5 月 1 日に損害と加害者を知りました。物の損害なら、何日に満了しますか。体を傷つけられたのなら、どうですか
4. 満了の日が 2025 年 4 月 1 日の債権について、2025 年 3 月 1 日に催告しました。満了の日はどう変わりますか。2025 年 4 月 2 日に催告したらどうですか
5. 同じ債権について、債務者が 2024 年 1 月 10 日に債務を承認しました。満了の日はどう変わりますか
6. 2025 年 8 月 30 日に催告しました。催告から 6 か月の期間は、何日に満了しますか
7. **図を描く**: 時効が完成しているかを判定する手順を、アクティビティ図に描いてください。起算点の 2 つ、承認、催告を分岐にします

## 19.3 期間の規則

### 債権の消滅時効

債権は、次のどちらかのときに、時効によって消滅します（民法 第 166 条 第 1 項。2026 年 12 月 6 日に、民法の条文で確かめました。以下同じ）。

1. 債権者が権利を行使することができることを **知った時から 5 年間** 行使しないとき
2. 権利を **行使することができる時から 10 年間** 行使しないとき

契約の代金のように、弁済期を債権者が知っている債権は、2 つの起算点が同じ日になり、5 年が先に来ます。知らなかった債権では、10 年が先に来ることがあります。

### 期間の規則の表

起算点と年数の組は、権利の種類で変わります。

| 権利 | 知った時から | 行使できる時（行為の時）から | 条文 |
| :--- | :--- | :--- | :--- |
| 債権 | 5 年 | 10 年 | 第 166 条 第 1 項 |
| 生命・身体の侵害の損害賠償（債務不履行） | 5 年 | 20 年 | 第 167 条 |
| 不法行為の損害賠償 | 3 年（損害と加害者を知った時から） | 20 年（不法行為の時から） | 第 724 条 |
| 生命・身体を害する不法行為の損害賠償 | 5 年 | 20 年 | 第 724 条の 2 |
| 取消権 | 5 年（追認できる時から） | 20 年（行為の時から） | 第 126 条 |
| 詐害行為取消請求 | 2 年（債務者が債権者を害することを知って行為をしたことを、債権者が知った時から） | 10 年（行為の時から） | 第 426 条 |
| 種類・品質の契約不適合の通知 | 1 年（不適合を知った時から） | — | 第 566 条 |

- 生命・身体の侵害では、債務不履行でも不法行為でも、「5 年と 20 年」にそろいます
- 詐害行為取消請求の期間は、訴えを起こせる期間です。契約不適合の通知の期間は、通知をしないと権利を失う期間です。どちらも時効ではありませんが、「起算点と年数」の形が同じなので、同じ表に置きます。完成猶予と更新は、時効だけに当てはまります
- 期間は、初日を数えず、暦で数えます（第 2 章）。期間は満了の日の終わりに満了し、翌日には時効が完成しています

### 完成猶予と更新

| 事由 | 効果 | 条文 |
| :--- | :--- | :--- |
| 催告 | 催告の時から **6 か月** を経過するまで、時効は完成しない（完成猶予）。猶予の間の再度の催告には、猶予の効力がない | 第 150 条 |
| 協議を行う旨の書面の合意 | 合意から 1 年などの間、時効は完成しない | 第 151 条 |
| 承認 | 時効は、承認の時から **新たにその進行を始める**（更新） | 第 152 条 |

- **催告は、満了の日を後ろに延ばすだけ** です。満了の日より 6 か月以上前に催告しても、満了の日は早まりません
- **承認は、その日から数え直します**。この記事のモデルでは、承認の日を、2 つの起算点の両方にして、数え直します（債権では 5 年が先に来ます）
- 満了の日を過ぎてからの催告や承認は、完成した時効を戻しません（このモデルでは、何もしません）
- 時効が完成しても、当事者が **援用** しなければ、裁判所は時効によって裁判できません（第 145 条）。この章のモデルは、完成しているかだけを判定します

判定の手順を、アクティビティ図にします。

<!-- diagram: manual -->
```plantuml
@startuml
start
:2 つの起算点から満了の日を求め、早いほうを取る;
while (承認と催告が、日付の順にまだ残っている？) is (はい)
  if (その日が今の満了の日まで？) then (はい)
    if (承認？) then (はい)
      :承認の日から数え直す;
    else (催告)
      :催告から 6 か月の満了の日と比べ、遅いほうを取る;
    endif
  endif
endwhile (いいえ)
if (今日が満了の日より後？) then (はい)
  :時効が完成している;
else (いいえ)
  :完成していない;
endif
stop
@enduml
```

## 19.4 ドメインモデル

### Red: 2 つの起算点のテストを書く

`practice/chapter19/test_limitation.py` に書きます。

<!-- replay: set practice/chapter19/test_limitation.py -->
```python
from datetime import date

from practice.chapter19.limitation import LIMITATION_RULES, LimitationKind, limitation_deadline

K = LimitationKind
GENERAL = LIMITATION_RULES[K.GENERAL]


def test_知った時から5年が先に来れば5年で満了する() -> None:
    deadline = limitation_deadline(GENERAL, date(2020, 4, 1), date(2020, 4, 1))
    assert deadline == date(2025, 4, 1)


def test_知らなければ行使できる時から10年で満了する() -> None:
    assert limitation_deadline(GENERAL, date(2020, 4, 1)) == date(2030, 4, 1)


def test_遅れて知れば10年のほうが先に来る() -> None:
    deadline = limitation_deadline(GENERAL, date(2020, 4, 1), date(2027, 1, 10))
    assert deadline == date(2030, 4, 1)
```

<!-- replay: run -->
```text
ModuleNotFoundError
```

### Green: 規則の表と満了の日

<!-- replay: set practice/chapter19/limitation.py -->
```python
import sqlite3
from calendar import monthrange
from dataclasses import dataclass
from datetime import date, timedelta
from enum import Enum

from lib.chapter02.term import expiry_date

DEMAND_MONTHS = 6  # 催告から時効の完成が猶予される月数


@dataclass(frozen=True)
class LimitationRule:
    """期間の制限の規則"""

    label: str
    subjective_years: int | None  # 知った時から
    objective_years: int | None  # 行使できる時（行為の時）から
    article: str


class LimitationKind(Enum):
    """期間の制限の種類"""

    GENERAL = "債権"
    BODILY_INJURY = "生命・身体の侵害の損害賠償（債務不履行）"
    TORT = "不法行為の損害賠償"
    TORT_BODILY_INJURY = "生命・身体を害する不法行為の損害賠償"
    RESCISSION = "取消権"
    FRAUDULENT_ACT = "詐害行為取消請求"
    NONCONFORMITY_NOTICE = "種類・品質の契約不適合の通知"


_K = LimitationKind
LIMITATION_RULES: dict[LimitationKind, LimitationRule] = {
    _K.GENERAL: LimitationRule("債権", 5, 10, "第 166 条 第 1 項"),
    _K.BODILY_INJURY: LimitationRule("生命・身体", 5, 20, "第 167 条"),
    _K.TORT: LimitationRule("不法行為", 3, 20, "第 724 条"),
    _K.TORT_BODILY_INJURY: LimitationRule("不法行為・生命", 5, 20, "第 724 条の 2"),
    _K.RESCISSION: LimitationRule("取消権", 5, 20, "第 126 条"),
    _K.FRAUDULENT_ACT: LimitationRule("詐害行為", 2, 10, "第 426 条"),
    _K.NONCONFORMITY_NOTICE: LimitationRule("不適合の通知", 1, None, "第 566 条"),
}


def limitation_deadline(
    rule: LimitationRule, exercisable_on: date, known_on: date | None = None
) -> date:
    """期間が満了する日。2 つの起算点から数えた満了日の、早いほう。"""
    candidates = []
    if rule.subjective_years is not None and known_on is not None:
        candidates.append(expiry_date(known_on, rule.subjective_years))
    if rule.objective_years is not None:
        candidates.append(expiry_date(exercisable_on, rule.objective_years))
    if not candidates:
        raise ValueError(f"{rule.label}の期間を数え始める日がない")
    return min(candidates)
```

<!-- replay: run -->
```text
3 passed
```

- **規則は、年数の組を持つ値オブジェクト**: `LimitationRule` は、知った時からの年数と、行使できる時からの年数を持ちます。片方がない規則（契約不適合の通知）は `None` にします
- **表は、種類から規則への辞書**: 規則の違いは、すべて表の値にあります。`limitation_deadline` は、どの規則でも同じ計算をします。第 15 章の方針の表と同じ考え方です
- **知った日は、既定値つきの引数**: `known_on` を渡さなければ `None` で、知った時からの期間は数えません（まだ知らない）。呼び出す側は、知らない場合に引数を省けます
- **早いほうを取る**: 2 つの満了の日を一覧に集め、`min` で早いほうを返します。一覧が空（知らず、客観的起算点の期間もない）なら、期間を数え始められないので、`ValueError` にします
- 満了の日の計算は、第 2 章の `expiry_date` をそのまま使います。初日を数えない数え方を、ここで書き直しません

### Red: 完成猶予と更新のテストを書く

`import` の行を書き換えて、テストを足します。

<!-- replay: imports practice/chapter19/test_limitation.py -->
```python
from datetime import date

import pytest

from practice.chapter19.limitation import (
    LIMITATION_RULES,
    Limitation,
    LimitationKind,
    expiry_after_months,
    is_time_barred,
    limitation_deadline,
)

K = LimitationKind
GENERAL = LIMITATION_RULES[K.GENERAL]
```

<!-- replay: add practice/chapter19/test_limitation.py -->
```python
@pytest.mark.parametrize(
    ("origin", "expected"),
    [
        (date(2026, 3, 31), date(2026, 9, 30)),
        (date(2026, 4, 1), date(2026, 10, 1)),
        (date(2025, 8, 30), date(2026, 2, 28)),
        (date(2026, 3, 29), date(2026, 9, 29)),
        (date(2026, 7, 15), date(2027, 1, 15)),
    ],
)
def test_月で数える期間は初日を数えず暦で数える(origin: date, expected: date) -> None:
    assert expiry_after_months(origin, 6) == expected


def test_満了の日までは完成せず翌日に完成する() -> None:
    limitation = Limitation(GENERAL, date(2020, 4, 1), date(2020, 4, 1))
    assert is_time_barred(limitation, date(2025, 4, 1)) is False
    assert is_time_barred(limitation, date(2025, 4, 2)) is True


def test_承認があればその日から新たに進む() -> None:
    renewed = Limitation(
        GENERAL, date(2020, 4, 1), date(2020, 4, 1), acknowledged_on=date(2024, 1, 10)
    )
    assert renewed.deadline() == date(2029, 1, 10)


def test_催告から6か月は完成しない() -> None:
    demanded = Limitation(
        GENERAL, date(2020, 4, 1), date(2020, 4, 1), demanded_on=date(2025, 3, 1)
    )
    assert demanded.deadline() == date(2025, 9, 1)
    on_last_day = Limitation(
        GENERAL, date(2020, 4, 1), date(2020, 4, 1), demanded_on=date(2025, 4, 1)
    )
    assert on_last_day.deadline() == date(2025, 10, 1)
```

<!-- replay: run -->
```text
ImportError: cannot import name 'Limitation'
```

### Green: 時効の進行

末尾に足します。

<!-- replay: add practice/chapter19/limitation.py -->
```python
def expiry_after_months(origin: date, months: int) -> date:
    """origin から months か月の期間が満了する日（初日は数えない）。"""
    first = origin + timedelta(days=1)
    total = first.month - 1 + months
    year, month = first.year + total // 12, total % 12 + 1
    last = monthrange(year, month)[1]
    if first.day > last:
        return date(year, month, last)
    return date(year, month, first.day) - timedelta(days=1)


@dataclass(frozen=True)
class Limitation:
    """時効の進行"""

    rule: LimitationRule
    exercisable_on: date
    known_on: date | None = None
    acknowledged_on: date | None = None  # 債務者が権利を承認した日（更新）
    demanded_on: date | None = None  # 債権者が催告した日（完成猶予）

    def deadline(self) -> date:
        """時効が完成する日（この日が過ぎると完成する）。"""
        end = limitation_deadline(self.rule, self.exercisable_on, self.known_on)
        events = [(self.acknowledged_on, True), (self.demanded_on, False)]
        for day, renews in sorted((d, r) for d, r in events if d is not None):
            if day > end:  # 完成した後の承認・催告は、何もしない
                continue
            if renews:
                end = limitation_deadline(self.rule, day, day)
            else:
                end = max(end, expiry_after_months(day, DEMAND_MONTHS))
        return end


def is_time_barred(limitation: Limitation, today: date) -> bool:
    """today の時点で、時効が完成しているか（援用は別に要る）。"""
    return today > limitation.deadline()
```

<!-- replay: run -->
```text
11 passed
```

- **月で数える期間も、初日を数えない**: `expiry_after_months` は、翌日（`first`）から数えて、月を進めた日の前日を返します。3 月 31 日に催告すれば、4 月 1 日から数えて 6 か月、9 月 30 日に満了します
- **応当する日がない月は、その月の末日**: 8 月 30 日に催告すると、8 月 31 日から数えます。6 か月後の 2 月には 31 日がないので、2 月の末日に満了します（民法 第 143 条 第 2 項。第 2 章のうるう年と同じ考え方）。`monthrange(年, 月)[1]` が、その月の日数です（第 18 章）
- **時効の進行は、起算点と出来事の日を持つ値オブジェクト**: `Limitation` は、承認の日と催告の日を、既定値 `None` の属性で持ちます。出来事がなければ省けます
- **出来事は、日付の順に、その時の満了の日までに起きたときだけ効く**: `deadline` は、まず起算点から満了の日を求め、承認と催告を日付の順に見ます。承認なら数え直し、催告なら 6 か月の満了の日と比べて遅いほうを取ります。催告で延びた猶予の間に承認があれば、延びた満了の日と比べるので、承認が効きます（`sorted` で、日付の早い出来事から見る）。満了の日ちょうどの承認・催告も効きます
- **完成は、満了の日の翌日から**: `is_time_barred` は `today > deadline` です。満了の日は、まだ完成していません

完成形のテストには、ここまでの 11 件に加えて、7 つの規則の年数、知らなければ数え始められない通知の期間、月で数える期間の応当日の境界、満了の日の承認、催告の猶予の間の承認、完成した後の承認と催告、早すぎる催告、表のテストがあります。章全体のテストは次のとおりです。

```bash
uv run pytest test/chapter19
```

```text
25 passed
```

## 19.5 データモデル

この章では、表を足しません。第 18 章の `claim`（債権と債務）の表を読み、時効の判定はコードで行います。

```python
OUTSTANDING_CLAIMS = """
SELECT id, due_on FROM claim WHERE direction = '債権' ORDER BY id
"""


def barred_claims(connection: sqlite3.Connection, today: date) -> list[int]:
    """契約の債権のうち、today の時点で時効が完成しているもの。"""
    rule = LIMITATION_RULES[LimitationKind.GENERAL]
    barred = []
    for claim_id, due_on in connection.execute(OUTSTANDING_CLAIMS):
        due = date.fromisoformat(due_on)
        if is_time_barred(Limitation(rule, due, known_on=due), today):
            barred.append(claim_id)
    return barred
```

- **期間の計算は、SQL に書かない**: SQLite の日付の関数でも、年を足すことはできます。しかし、初日を数えない数え方、応当日がない月、2 つの起算点の早いほう、完成猶予と更新を SQL に書くと、ドメインモデルと同じ規則が 2 か所にできます。表は事実（弁済期の日）を持ち、規則はコードが持ちます
- **知った日は、弁済期の日とする**: 契約の債権は、債権者が弁済期を知っているので、2 つの起算点を同じ日にしています。知った日が弁済期と違う債権を扱うなら、`claim` の表に `known_on` の列を足します
- **判定の日を引数にする**: `barred_claims` は「今日」を自分で求めず、`today` を受け取ります。テストは、満了の日（2026 年 3 月 31 日）と翌日を渡して、境界を確かめます

## 19.6 予想の答え合わせ

次の内容を `practice/chapter19/answer.py` に保存して、`uv run python -m practice.chapter19.answer` で実行します。

```python
from dataclasses import replace
from datetime import date

from lib.chapter18.contract_types import connect_contracts, load_contract_sample
from lib.chapter19.limitation import (
    LIMITATION_RULES,
    Limitation,
    LimitationKind,
    barred_claims,
    expiry_after_months,
    limitation_deadline,
)

K = LimitationKind
GENERAL = LIMITATION_RULES[K.GENERAL]
print(limitation_deadline(GENERAL, date(2021, 3, 31), date(2021, 3, 31)))
print(limitation_deadline(GENERAL, date(2020, 4, 1), date(2027, 1, 10)))
for kind in [K.TORT, K.TORT_BODILY_INJURY]:
    rule = LIMITATION_RULES[kind]
    print(kind.value, limitation_deadline(rule, date(2026, 4, 20), date(2026, 5, 1)))
base = Limitation(GENERAL, date(2020, 4, 1), date(2020, 4, 1))
print(base.deadline())
for demanded in [date(2025, 3, 1), date(2025, 4, 2)]:
    print("催告", demanded, replace(base, demanded_on=demanded).deadline())
print("承認", replace(base, acknowledged_on=date(2024, 1, 10)).deadline())
print(expiry_after_months(date(2025, 8, 30), 6))
connection = connect_contracts()
load_contract_sample(connection)
print(barred_claims(connection, date(2026, 12, 6)))
```

```text
2026-03-31
2030-04-01
不法行為の損害賠償 2029-05-01
生命・身体を害する不法行為の損害賠償 2031-05-01
2025-04-01
催告 2025-03-01 2025-09-01
催告 2025-04-02 2025-04-01
承認 2029-01-10
2026-02-28
[1]
```

- 1 つ目の問い: 2026 年 3 月 31 日に満了し、翌日の 4 月 1 日に完成します。共通データの債権 1 がこれに当たり、2026 年 12 月 6 日の時点で時効が完成しています（最後の行）
- 2 つ目の問い: 2030 年 4 月 1 日です。知った時からの 5 年（2032 年 1 月 10 日）より、行使できる時からの 10 年が先に来ます
- 3 つ目の問い: 物の損害なら 3 年で 2029 年 5 月 1 日、体を傷つけられたのなら 5 年で 2031 年 5 月 1 日です。行為の時からの 20 年は、どちらも後に来ます
- 4 つ目の問い: 3 月 1 日の催告で、9 月 1 日まで完成しません。4 月 2 日の催告は、満了の日を過ぎているので、何も変わりません
- 5 つ目の問い: 承認の日から数え直し、2029 年 1 月 10 日に満了します
- 6 つ目の問い: 2026 年 2 月 28 日です。8 月 31 日から数えた 6 か月後の 2 月には、31 日がありません

クラス図は、実装から生成したものです。

<!-- diagram: ch19-limitation -->
```plantuml
@startuml
title 時効の進行と期間の制限の規則（第 19 章）
hide empty members
class "Limitation「時効の進行」" as Limitation {
  + exercisable_on: date
  + known_on: date | None
  + acknowledged_on: date | None
  + demanded_on: date | None
  + deadline(): date
}
class "LimitationRule「期間の制限の規則」" as LimitationRule {
  + label: str
  + subjective_years: int | None
  + objective_years: int | None
  + article: str
}
Limitation --> "1" LimitationRule : rule
@enduml
```

見比べる観点です。

- **規則と進行を分ける**: `LimitationRule` は、権利の種類ごとに 1 つで、法律が決めます。`Limitation` は、債権ごとに 1 つで、日付（起算点・承認・催告）を持ちます。手で描いた図で、年数と日付を 1 つのクラスに入れていたら、債権ごとに年数を持つことになり、同じ年数が何度も書かれます
- **満了の日は属性ではなく操作**: `deadline()` は、日付と規則から計算します。持たせると、承認の日を足したときに、満了の日を直し忘れることができます
- **出来事は 1 つずつしか持てない**: 承認と催告を、それぞれ 1 つの日付で持ちます。2 回目の承認（その後でさらに数え直す）は、このモデルでは表せません。練習問題で扱います

## 19.7 規則で言うと

1. **期間の規則は、起算点ごとの年数の組にして、表に置く。** 計算は 1 つの関数にし、規則の数だけ関数を書かない
2. **満了の日は、初日を数えず、暦で数える。** 年でも月でも、応当する日がなければ、その月の末日にする
3. **境界は、満了の日とその翌日でテストする。** 完成猶予と更新は、満了の日ちょうどの出来事もテストする

| 混同しやすい点 | モデルの違い |
| :--- | :--- |
| 主観的起算点と客観的起算点 | 引数の違いです。知った日（`known_on`）は省けますが、行使できる日（`exercisable_on`）は省けません。早く来るほうで満了します |
| 完成猶予と更新 | 満了の日の求め方の違いです。猶予（催告）は満了の日を後ろに延ばすだけで、更新（承認）はその日から数え直します |
| 債権の時効と不法行為の時効 | 表の行の違いです。知った時からの年数が 5 年か 3 年か、行為の時からの年数が 10 年か 20 年かです |
| 時効と除斥期間・通知の期間 | 同じ表に置いた行ですが、完成猶予と更新が当てはまるのは時効だけです。このモデルは、その違いを型で区別していません |
| 時効の完成と援用 | 完成は日付の比較の結果、援用は当事者の意思表示です。このモデルは、完成だけを判定します |

**このモデルが成り立たない場面**: 時効と、詐害行為取消請求の期間・契約不適合の通知の期間を、同じ規則の型で扱い、完成猶予と更新を区別していません。裁判上の請求・強制執行・仮差押えなど（第 147〜149 条）の完成猶予と更新、協議を行う旨の合意（第 151 条）、天災などによる猶予、2 回目の承認、時効の援用と放棄、時効の利益の放棄、保証人や物上保証人による援用、定期金債権（第 168 条）、判決で確定した権利の時効（第 169 条）は扱いません。売主が不適合を知っていた場合（第 566 条ただし書）も扱いません。2020 年 4 月 1 日より前に生じた債権には、改正前の規定（職業別の短期の時効など）が当てはまる場合があります。

## 19.8 練習問題

| 種類 | 問題 |
| :--- | :--- |
| 想起 | 本文を閉じて、期間の規則の表（7 行）を書いてください |
| 生成 | 承認を何度でも記録できるように、`acknowledged_on` を日付の組（`tuple[date, ...]`）にした `deadline_with_acknowledgments(limitation: Limitation, acknowledgments: tuple[date, ...]) -> date` を、テストから書いてください |
| 交互 | 第 2 章の存続期間（特許権 20 年など）と、この章の時効を比べて、起算点の数と、期間が延びる仕組み（更新登録・完成猶予）の違いを説明してください |
| 図 | 時効の進行（`Limitation`）と、承認・催告の出来事を別のクラス（`LimitationEvent`「時効の出来事」）にしたクラス図を描いてください。多重度を書きます |

??? note "解答（先に自分で取り組んでから、開いてください）"

    **想起**: 19.3 の表と見比べてください。生命・身体の侵害は、債務不履行でも不法行為でも 5 年と 20 年です。

    **生成**:

    ```python
    from datetime import date

    from lib.chapter19.limitation import (
        LIMITATION_RULES,
        Limitation,
        LimitationKind,
        limitation_deadline,
    )


    def deadline_with_acknowledgments(
        limitation: Limitation, acknowledgments: tuple[date, ...]
    ) -> date:
        rule = limitation.rule
        end = limitation_deadline(rule, limitation.exercisable_on, limitation.known_on)
        for acknowledged in sorted(acknowledgments):
            if acknowledged <= end:
                end = limitation_deadline(rule, acknowledged, acknowledged)
        return end


    def test_承認のたびに数え直す() -> None:
        rule = LIMITATION_RULES[LimitationKind.GENERAL]
        limitation = Limitation(rule, date(2020, 4, 1), date(2020, 4, 1))
        twice = (date(2024, 1, 10), date(2028, 6, 1))
        assert deadline_with_acknowledgments(limitation, twice) == date(2033, 6, 1)
    ```

    **交互**: 存続期間の起算点は 1 つ（出願日か登録日）で、商標権は更新登録で期間を足します。時効の起算点は 2 つで、早いほうで満了します。完成猶予は満了の日を延ばし、更新は数え直します。

    **図**:

    <!-- diagram: manual -->
    ```plantuml
    @startuml
    hide empty members
    class "Limitation「時効の進行」" as Limitation {
      + exercisable_on: date
      + known_on: date | None
      + deadline(): date
    }
    class "LimitationEvent「時効の出来事」" as LimitationEvent {
      + kind: str
      + occurred_on: date
    }
    class "LimitationRule「期間の制限の規則」" as LimitationRule
    Limitation --> "1" LimitationRule : rule
    Limitation *-- "0..*" LimitationEvent : events
    @enduml
    ```

## 19.9 振り返り・まとめ

- 予想の 4 で、催告で満了の日が「6 か月延びる」と考えましたか。延びるのは、催告の時から 6 か月までです。満了の日から 6 か月ではありません
- 予想の 6 で、2 月 27 日（応当日の前日）にしましたか。応当する日がない月は、前日を取らず、末日に満了します

この章では、次のことをしました。

- 期間の規則を、起算点ごとの年数の組にして表に置き、満了の日を 1 つの関数で求めた
- 月で数える期間を、初日を数えず暦で数え、応当日がない月を末日にした
- 完成猶予と更新を、満了の日の求め方の違いとして書き、満了の日とその翌日を境界にテストした

次の第 20 章（第 5 部）では、消費者との取引を扱います。クーリング・オフの日数、消費者契約法の取消し、取引の規制を、規則の組み合わせと違反の報告で確かめます。
