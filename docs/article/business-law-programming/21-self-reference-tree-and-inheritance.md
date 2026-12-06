---
type: Article
title: "第 21 章: 自己参照の木と分数で相続分を計算する"
description: "相続人の順位（子・直系尊属・兄弟姉妹）と配偶者、代襲相続、相続放棄、法定相続分と遺留分、限定承認と熟慮期間、倒産の 4 つの手続きの 2 軸の分類を題材に、家系図を自分を参照する木として描き、相続分を分数で計算する。"
tags: [article,business-law-programming,python]
status: draft
generated: { by: claude-code, at: 2026-12-06T00:00:00Z }
---

# 第 21 章: 自己参照の木と分数で相続分を計算する

## 21.1 この章の地図

第 16 章では、親会社と子会社を、自分を参照する木として描きました。この章では、同じ考え方を **家系図** に使います。人は、親（人）を参照します。親が 2 人いる点が、会社の木（親は 1 社）と違います。

相続では、誰が相続人になり、どれだけ受けるかを、家系図から求めます。割合は 1/2・2/3・3/4 のような **分数** です。小数で計算すると、1/3 を 3 つ足しても 1 になりません。Python の `fractions.Fraction` で、割り切れない割合を正確に扱います（第 9 章の議決権の割合でも使いました）。

| 項目 | 内容 |
| :--- | :--- |
| 経営法務の題材 | 相続人の順位と配偶者、代襲相続、相続放棄、法定相続分、遺留分、単純承認・限定承認・相続放棄と熟慮期間、倒産の手続き（破産・特別清算・民事再生・会社更生）、事業承継 |
| 新しく使う Python | 新出なし（第 9 章の `Fraction`、第 16 章の再帰と `WITH RECURSIVE` を使い回す） |
| 新しく使うモデリング | 親が 2 人いる自己参照（多対多の親子の表）、分数の配分 |
| 完成形 | 値オブジェクト `Person`「人」・`Marriage`「婚姻」・`Family`「家族」、列挙型 `HeirRank`「血族の相続人の順位」・`InsolvencyProcedure`「法的整理の手続き」、`blood_heirs`・`statutory_shares`・`reserved_portions`・`acceptance_violations`・`classify_procedure`・`load_family`・`descendants_in_table` |
| ファイル | 実装: `lib/chapter21/inheritance.py`／テスト: `test/chapter21/`（自分で書くときは `practice/chapter21/`） |
| 前提 | 第 10 章（`Violation`）、第 16 章（自己参照の木）、第 19 章（`expiry_after_months`） |

### 用語とコードの対応

| 経営法務の言葉 | 意味 | コードの名前 |
| :--- | :--- | :--- |
| 血族相続人 | 子・直系尊属・兄弟姉妹。先の順位の人がいれば、後の順位の人は相続人にならない | `HeirRank`、`blood_heirs` |
| 代襲相続 | 相続人になるはずの子や兄弟姉妹が先に亡くなっていたとき、その子が代わりに相続すること | `_line` |
| 法定相続分 | 遺言がないときの、相続人ごとの割合 | `statutory_shares` |
| 遺留分 | 一定の相続人に、遺言でも奪えない最低限の割合 | `reserved_portions` |

## 21.2 予想する

架空技研の創業者 F が亡くなりました。家族は 3 世代 8 人です。F の配偶者 S、子の A と B（B は F より先に亡くなっています）、A の配偶者 AS、B の配偶者 BS、B の子の B1 と B2 です。

1. 相続人は誰で、法定相続分はそれぞれいくらですか
2. A が相続を放棄したら、どう変わりますか
3. 別の家族で、亡くなった人に子がなく、配偶者と父母の 2 人がいたら、どう分けますか
4. F の家族の遺留分は、それぞれいくらですか
5. S が F の死亡を 2026 年 3 月 10 日に知りました。承認か放棄かを決める期間は、何日に満了しますか
6. S と A の 2 人だけで、限定承認を申し述べました。どんな問題がありますか
7. 再建を目的とし、株式会社だけが使える倒産の手続きは何ですか
8. **図を描く**: F の家族を、オブジェクト図に描いてください。人から親への矢印と、婚姻を描きます

## 21.3 相続の規則

### 相続人の順位と法定相続分

配偶者は、常に相続人になります（民法 第 890 条。この章で挙げる民法の条文は、2026 年 12 月 6 日に条文のページで確かめました）。血族は、次の順位の、最も先の順位の人だけが相続人になります（第 887 条・第 889 条）。配偶者の相続分は、ともに相続する血族の順位で決まり、残りを血族で等分します（第 900 条）。

| 順位 | 血族 | 配偶者の相続分 | 血族の相続分（全体） |
| :--- | :--- | :--- | :--- |
| 第 1 順位 | 子 | 1/2 | 1/2 |
| 第 2 順位 | 直系尊属（父母。いなければ祖父母） | 2/3 | 1/3 |
| 第 3 順位 | 兄弟姉妹 | 3/4 | 1/4 |

- 配偶者がいなければ、血族がすべてを等分します。血族がいなければ、配偶者がすべてを受けます
- 直系尊属は、親等の近い人が先です。父母が 1 人でもいれば、祖父母は相続人になりません

### 代襲相続と相続放棄

- 子が、相続の開始の前に亡くなっていたときは、その子（被相続人の孫）が、亡くなった子の分を **代わりに** 受けます（第 887 条 第 2 項）。孫も亡くなっていれば、ひ孫が受けます（再代襲。同条 第 3 項）。兄弟姉妹の代襲は、その子（おい・めい）までです（第 889 条 第 2 項）
- 相続を放棄した人は、初めから相続人にならなかったものとみなされます（第 939 条）。放棄した人の子は、代わりに受けません

### 遺留分

兄弟姉妹以外の相続人には、遺留分があります（第 1042 条）。全体の割合は、直系尊属だけが相続人なら 1/3、それ以外は 1/2 です。各自の遺留分は、全体の割合に各自の法定相続分を掛けます。遺留分を侵害された人は、侵害額に当たるお金を請求できます（第 1046 条）。

### 承認と放棄

- **単純承認** は、財産も債務も、すべて引き継ぎます（包括承継。第 896 条）。**相続放棄** は、初めから相続人にならなかったことにします。どちらも各自でします
- **限定承認** は、引き継いだ財産の限度で債務を払う選び方で、相続人の **全員が共同で** します（第 923 条）
- 承認か放棄は、自分のために相続の開始があったことを知った時から **3 か月以内** にします（熟慮期間。第 915 条）。期間内に限定承認も放棄もしなければ、単純承認をしたものとみなされます（第 921 条）
- 限定承認と相続放棄は、家庭裁判所に申し述べます（第 924 条・第 938 条）

### 倒産の手続き

債務を払えなくなった会社の整理には、裁判所の手続きによる **法的整理** と、債権者との話し合いによる **私的整理** があります。法的整理の 4 つの手続きは、2 つの軸で分かれます。清算型は財産をお金に換えて債権者に配り、再建型は事業を続けながら債務を減らします。特別清算は、解散した株式会社の手続きです。次の表は、21.4 の `classify_procedure`（`InsolvencyProcedure` の値の組から手続きを 1 つ引く）をすべての組み合わせで呼んだ結果です（実装から生成）。

<!-- diagram: ch21-insolvency -->
| 目的 | 使える債務者 | 手続き |
| :--- | :--- | :--- |
| 清算型 | 個人と法人 | 破産 |
| 清算型 | 株式会社だけ | 特別清算 |
| 再建型 | 個人と法人 | 民事再生 |
| 再建型 | 株式会社だけ | 会社更生 |

経営者の株式が相続人に分かれると、後継者が議決権を集められず、第 9 章の決議が成り立たなくなることがあります。株式を後継者に集めると、他の相続人の遺留分を侵害することがあり、遺留分の計算から株式を除く合意などの特例（経営承継円滑化法）があります。この章では説明だけにします。

## 21.4 ドメインモデル

### Red: 法定相続分のテストを書く

`practice/chapter21/test_inheritance.py` に書きます。

<!-- replay: set practice/chapter21/test_inheritance.py -->
```python
from fractions import Fraction

from practice.chapter21.inheritance import (
    KAKU_FAMILY,
    Family,
    Marriage,
    Person,
    statutory_shares,
)

F = Fraction


def _family(*members: Person, spouse: Person | None = None) -> Family:
    """members[0] を被相続人とする家族。"""
    if spouse is None:
        return Family(members)
    return Family((*members, spouse), (Marriage(members[0], spouse),))


def test_配偶者と子なら配偶者が2分の1で子が残りを等分する() -> None:
    d = Person("D", alive=False)
    s = Person("S")
    c1, c2 = Person("C1", (d, s)), Person("C2", (d, s))
    shares = statutory_shares(_family(d, c1, c2, spouse=s), d)
    assert shares == {"S": F(1, 2), "C1": F(1, 4), "C2": F(1, 4)}


def test_亡くなった子の分は孫が代わりに受ける() -> None:
    shares = statutory_shares(KAKU_FAMILY, KAKU_FAMILY.find("F"))
    assert shares == {"S": F(1, 2), "A": F(1, 4), "B1": F(1, 8), "B2": F(1, 8)}
```

<!-- replay: run -->
```text
ModuleNotFoundError
```

### Green: 家族と相続人

`practice/chapter21/inheritance.py` に書きます。

<!-- replay: set practice/chapter21/inheritance.py -->
```python
import sqlite3
from dataclasses import dataclass
from datetime import date
from enum import Enum
from fractions import Fraction

from lib.chapter08.shareholders import DATA_DIR, load_csv
from lib.chapter10.organ_design import Violation
from lib.chapter19.limitation import expiry_after_months


@dataclass(frozen=True)
class Person:
    """人"""

    code: str
    parents: tuple["Person", ...] = ()
    alive: bool = True
    renounced: bool = False  # 相続を放棄した


@dataclass(frozen=True)
class Marriage:
    """婚姻"""

    partner: Person
    other: Person


@dataclass(frozen=True)
class Family:
    """家族"""

    members: tuple[Person, ...]
    marriages: tuple[Marriage, ...] = ()

    def find(self, code: str) -> Person:
        for person in self.members:
            if person.code == code:
                return person
        raise LookupError(f"家族に {code} はいない")

    def children_of(self, person: Person) -> list[Person]:
        return [m for m in self.members if any(p is person for p in m.parents)]

    def siblings_of(self, person: Person) -> list[Person]:
        """父母の一方または両方が同じ人（自分を除く）。"""
        return [
            m
            for m in self.members
            if m is not person
            and any(p is q for p in m.parents for q in person.parents)
        ]

    def spouse_of(self, person: Person) -> Person | None:
        for marriage in self.marriages:
            if marriage.partner is person:
                return marriage.other
            if marriage.other is person:
                return marriage.partner
        return None


class HeirRank(Enum):
    """血族の相続人の順位"""

    CHILD = ("子", Fraction(1, 2))
    ASCENDANT = ("直系尊属", Fraction(2, 3))
    SIBLING = ("兄弟姉妹", Fraction(3, 4))

    def __init__(self, label: str, spouse_share: Fraction) -> None:
        self.label = label
        self.spouse_share = spouse_share  # ともに相続する配偶者の相続分


def _lines(
    family: Family, people: list[Person], generations: int | None = None
) -> dict[str, Fraction]:
    """people の系統ごとに等分した割合。相続する人のいない系統は数えない。"""
    lines = [found for p in people if (found := _line(family, p, generations))]
    return {code: part / len(lines) for line in lines for code, part in line.items()}


def _line(
    family: Family, person: Person, generations: int | None = None
) -> dict[str, Fraction]:
    """person の系統で相続する人と、系統の中の割合（合計 1）。いなければ空。
    亡くなっていれば、その子が代わりに受ける（generations 代まで）。"""
    if person.renounced:
        return {}
    if person.alive:
        return {person.code: Fraction(1)}
    if generations == 0:
        return {}
    deeper = None if generations is None else generations - 1
    return _lines(family, family.children_of(person), deeper)


def _ascendants(person: Person) -> list[Person]:
    """生きている直系尊属のうち、親等の近い人。"""
    level = list(person.parents)
    while level:
        alive = [p for p in level if p.alive and not p.renounced]
        if alive:
            return alive
        level = [g for p in level for g in p.parents]
    return []


def blood_heirs(
    family: Family, decedent: Person
) -> tuple[HeirRank | None, dict[str, Fraction]]:
    """血族の相続人の順位と、順位の中の割合（合計 1）。"""
    children = _lines(family, family.children_of(decedent))
    if children:
        return HeirRank.CHILD, children
    ascendants = _ascendants(decedent)
    if ascendants:
        return HeirRank.ASCENDANT, _lines(family, ascendants)
    siblings = _lines(family, family.siblings_of(decedent), 1)
    if siblings:
        return HeirRank.SIBLING, siblings
    return None, {}


def _spouse_heir(family: Family, decedent: Person) -> Person | None:
    spouse = family.spouse_of(decedent)
    if spouse is None or not spouse.alive or spouse.renounced:
        return None
    return spouse


def statutory_shares(family: Family, decedent: Person) -> dict[str, Fraction]:
    """法定相続分。配偶者は常に相続人になり、血族の順位で割合が変わる。"""
    rank, blood = blood_heirs(family, decedent)
    spouse = _spouse_heir(family, decedent)
    if spouse is None:
        return blood
    if rank is None:
        return {spouse.code: Fraction(1)}
    rest = 1 - rank.spouse_share
    return {
        spouse.code: rank.spouse_share,
        **{code: rest * part for code, part in blood.items()},
    }


_F = Person("F", alive=False)  # 被相続人（創業者）
_S = Person("S")
_A = Person("A", (_F, _S))
_AS = Person("AS")
_B = Person("B", (_F, _S), alive=False)
_BS = Person("BS")
KAKU_FAMILY = Family(
    (_F, _S, _A, _AS, _B, _BS, Person("B1", (_B, _BS)), Person("B2", (_B, _BS))),
    (Marriage(_F, _S), Marriage(_A, _AS), Marriage(_B, _BS)),
)
```

<!-- replay: run -->
```text
2 passed
```

- **人は親を参照する**: `Person` は、親の組（`parents`）を持ちます。第 16 章の会社は親を 1 社だけ持ちましたが、人の親は 2 人まで（不明なら 0 人）です。親を先に作り、子を後に作るので、`frozen=True` のまま木を組み立てられます。子の一覧は持たず、`Family.children_of` が、家族の中から「親にこの人を含む人」を探します
- **婚姻は別の値オブジェクト**: 配偶者を `Person` の属性にすると、2 人が互いを参照し合うので、先に作った人が後の人を参照できません。`Marriage`（2 人の組）を家族に持たせ、`spouse_of` で引きます
- **系統ごとに割合を求める**: `_line` は、ある人の系統で相続する人と、系統の中の割合（合計 1）を返します。生きていれば本人が 1、放棄していれば空、亡くなっていれば子の系統を `_lines` で等分します。`_lines` は、相続する人のいない系統を数えずに等分します。2 つの関数が互いを呼ぶので、再代襲も同じ形で書けます。`generations` で、代襲を何代まで認めるかを決めます（兄弟姉妹は 1 代）
- **順位は、最初に見つかった順位**: `blood_heirs` は、子 → 直系尊属 → 兄弟姉妹の順に `_lines` を呼び、相続する人が 1 人でもいれば、その順位で返します。代襲する孫しかいなくても、第 1 順位です
- **配偶者の割合は、順位の属性**: `HeirRank` の値は、名前と配偶者の相続分の組です。`statutory_shares` は、配偶者に順位の割合を、血族に残りを系統の割合で掛けて配ります。`Fraction` どうしの計算は、等分（`part / len(lines)`）も含めて分数のままです

### Red: 遺留分と承認のテストを書く

`import` の行を書き換えて、テストを足します。

<!-- replay: imports practice/chapter21/test_inheritance.py -->
```python
from datetime import date
from fractions import Fraction

from practice.chapter21.inheritance import (
    KAKU_FAMILY,
    Acceptance,
    Family,
    Marriage,
    Person,
    acceptance_deadline,
    acceptance_violations,
    reserved_portions,
    statutory_shares,
)

F = Fraction
```

<!-- replay: add practice/chapter21/test_inheritance.py -->
```python
def test_遺留分は全体の2分の1に相続分を掛ける() -> None:
    portions = reserved_portions(KAKU_FAMILY, KAKU_FAMILY.find("F"))
    assert portions == {"S": F(1, 4), "A": F(1, 8), "B1": F(1, 16), "B2": F(1, 16)}


def test_承認か放棄は知った時から3か月以内() -> None:
    assert acceptance_deadline(date(2026, 3, 10)) == date(2026, 6, 10)


def test_限定承認は相続人の全員でする() -> None:
    heirs = {"S", "A", "B1", "B2"}
    found = acceptance_violations(
        Acceptance.LIMITED, {"S", "A"}, heirs, date(2026, 4, 1), date(2026, 3, 10)
    )
    assert [v.article for v in found] == ["民法 第 923 条"]
    assert not acceptance_violations(
        Acceptance.LIMITED, heirs, heirs, date(2026, 4, 1), date(2026, 3, 10)
    )
```

<!-- replay: run -->
```text
ImportError: cannot import name 'Acceptance'
```

### Green: 遺留分と承認の違反

末尾に足します。

<!-- replay: add practice/chapter21/inheritance.py -->
```python
RESERVED_RATIO = Fraction(1, 2)  # 遺留分の全体の割合
ASCENDANTS_ONLY_RATIO = Fraction(1, 3)  # 直系尊属だけが相続人のとき


def reserved_portions(family: Family, decedent: Person) -> dict[str, Fraction]:
    """遺留分。全体の割合に各自の法定相続分を掛ける。兄弟姉妹にはない。"""
    rank, blood = blood_heirs(family, decedent)
    shares = statutory_shares(family, decedent)
    only_ascendants = rank is HeirRank.ASCENDANT and shares.keys() == blood.keys()
    ratio = ASCENDANTS_ONLY_RATIO if only_ascendants else RESERVED_RATIO
    excluded = blood.keys() if rank is HeirRank.SIBLING else set()
    return {c: ratio * s for c, s in shares.items() if c not in excluded}


ACCEPTANCE_MONTHS = 3  # 熟慮期間


class Acceptance(Enum):
    """相続の承認と放棄"""

    SIMPLE = "単純承認"
    LIMITED = "限定承認"
    RENUNCIATION = "相続放棄"


def acceptance_deadline(known_on: date) -> date:
    """相続の開始を知った日から 3 か月の期間が満了する日。"""
    return expiry_after_months(known_on, ACCEPTANCE_MONTHS)


def acceptance_violations(
    choice: Acceptance,
    applicants: set[str],
    heirs: set[str],
    filed_on: date,
    known_on: date,
) -> list[Violation]:
    """家庭裁判所への申述の違反。"""
    found = []
    if filed_on > acceptance_deadline(known_on):
        message = "3 か月の期間を過ぎた（単純承認をしたとみなされる）"
        found.append(Violation("民法 第 915 条", message))
    if choice is Acceptance.LIMITED and applicants != heirs:
        message = "限定承認は、相続人の全員が共同でしなければならない"
        found.append(Violation("民法 第 923 条", message))
    return found
```

<!-- replay: run -->
```text
5 passed
```

- **遺留分は、法定相続分から導く**: `reserved_portions` は、法定相続分に全体の割合を掛けるだけです。法定相続分を求め直しません。兄弟姉妹の順位なら、血族の人を結果から除きます。兄弟姉妹と配偶者なら、配偶者の遺留分は 1/2 × 3/4 = 3/8 です
- **「直系尊属だけ」の判定**: 順位が直系尊属で、相続する人が血族だけ（配偶者がいない）ときに 1/3 にします。`shares.keys() == blood.keys()` は、配偶者がいないことを、結果の人の集まりで確かめています
- **限定承認は、人の集まりを比べる**: `acceptance_violations` は、申し述べた人の集まり（`applicants`）と、相続人の集まり（`heirs`）が等しいかを見ます。相続放棄は各自でできるので、この比較をしません。放棄した人は初めから相続人でないので、相続人の集まりには入れません

完成形のテストには、ここまでの 5 件に加えて、配偶者と父母、祖父母、兄弟姉妹（配偶者の 3/4、等分、おい・めいまでの代襲、遺留分がないこと）、配偶者だけ、相続分の合計、子だけ・直系尊属だけの遺留分、期間を過ぎた申述、再代襲（ひ孫）、相続放棄（放棄した子の子は代わりに受けない、放棄は 1 人でできる）、倒産の 4 つの手続き、表と家族の往復のテストがあります。章全体のテストは次のとおりです。

```bash
uv run pytest test/chapter21
```

```text
28 passed
```

## 21.5 データモデル

家系図を、人・親子・婚姻の 3 つの表にします（`FAMILY_SCHEMA`）。ER 図は、スキーマから生成したものです。子孫は、再帰の問い合わせで求めます。

```python
DESCENDANTS = """
WITH RECURSIVE descendant (id, generation) AS (
    SELECT child_id, 1 FROM parentage
    WHERE parent_id = (SELECT id FROM person WHERE code = :code)
    UNION
    SELECT parentage.child_id, descendant.generation + 1
    FROM parentage JOIN descendant ON parentage.parent_id = descendant.id
)
SELECT person.code, descendant.generation
FROM descendant JOIN person ON person.id = descendant.id
ORDER BY descendant.generation, person.code
"""


def descendants_in_table(
    connection: sqlite3.Connection, code: str
) -> list[tuple[str, int]]:
    """表から、子孫と世代（子が 1、孫が 2）を求める。"""
    return connection.execute(DESCENDANTS, {"code": code}).fetchall()
```

<!-- diagram: ch21-family-tables -->
```plantuml
@startuml
title 人・親子・婚姻の表（第 21 章）
hide circle
entity "person「人」" as person {
  * id : INTEGER <<PK>>
  --
  * code : TEXT
  * alive : INTEGER
  * renounced : INTEGER
}
entity "parentage「親子」" as parentage {
  * child_id : INTEGER <<PK>> <<FK>>
  * parent_id : INTEGER <<PK>> <<FK>>
  --
}
entity "marriage「婚姻」" as marriage {
  * id : INTEGER <<PK>>
  --
  * partner_id : INTEGER <<FK>>
  * other_id : INTEGER <<FK>>
}
person ||--o{ parentage : child_id
person ||--o{ parentage : parent_id
person ||--o{ marriage : partner_id
person ||--o{ marriage : other_id
@enduml
```

- **親が 2 人なので、親子を別の表にする**: 第 16 章の `group_company` は、親を 1 つの列（`parent_id`）で持ちました。人の親は 2 人いるので、列を 2 つ（父・母）にすると、親が 1 人しか分からない人や、親の順番の意味が問題になります。親子の表（`parentage`）の 1 行を 1 つの親子の関係にし、主キーを（子, 親）の組にします。人の表への外部キーが 2 本ある、多対多の関連の表です。婚姻も、人の行を互いに指し合わないように、関連の表にします
- **表からドメインモデルへ**: 完成形の `load_family` は、親を先に組み立てる再帰で、`Person` の木を作ります。表の行の順番に関わらず、親が先にできます。組み立てた家族は、コードで書いた `KAKU_FAMILY` と、属性まで等しくなります（テストで確かめます）
- **子孫は再帰の問い合わせで**: `descendants_in_table` は、第 16 章と同じ `WITH RECURSIVE` で、子孫と世代を求めます。`UNION`（`UNION ALL` ではない）にしたので、2 人の親から同じ子にたどり着いても、行は 1 つです
- **放棄は人の列にした**: 相続放棄は、本当は相続ごとの選択です。この連載の共通データは相続を 1 つしか扱わないので、`person.renounced` に置きました。相続を何度も扱うなら、相続の表と、相続ごとの選択の表に分けます

## 21.6 予想の答え合わせ

次の内容を `practice/chapter21/answer.py` に保存して、`uv run python -m practice.chapter21.answer` で実行します。

```python
from dataclasses import replace
from datetime import date

from lib.chapter21.inheritance import (
    KAKU_FAMILY,
    Acceptance,
    Debtor,
    Family,
    InsolvencyAim,
    Marriage,
    Person,
    acceptance_deadline,
    acceptance_violations,
    classify_procedure,
    reserved_portions,
    statutory_shares,
)

f = KAKU_FAMILY.find("F")
shares = statutory_shares(KAKU_FAMILY, f)
print({code: str(share) for code, share in shares.items()})
renounced = Family(
    tuple(
        replace(p, renounced=True) if p.code == "A" else p
        for p in KAKU_FAMILY.members
    ),
    KAKU_FAMILY.marriages,
)
print({c: str(s) for c, s in statutory_shares(renounced, f).items()})
father, mother, spouse = Person("P1"), Person("P2"), Person("S2")
d = Person("D", (father, mother), alive=False)
other = Family((d, father, mother, spouse), (Marriage(d, spouse),))
print({c: str(s) for c, s in statutory_shares(other, d).items()})
print({c: str(s) for c, s in reserved_portions(KAKU_FAMILY, f).items()})
print(acceptance_deadline(date(2026, 3, 10)))
for v in acceptance_violations(
    Acceptance.LIMITED, {"S", "A"}, set(shares), date(2026, 4, 1), date(2026, 3, 10)
):
    print(v.article, v.message)
print(classify_procedure(InsolvencyAim.REBUILDING, Debtor.STOCK_COMPANY).label)
```

```text
{'S': '1/2', 'A': '1/4', 'B1': '1/8', 'B2': '1/8'}
{'S': '1/2', 'B1': '1/4', 'B2': '1/4'}
{'S2': '2/3', 'P1': '1/6', 'P2': '1/6'}
{'S': '1/4', 'A': '1/8', 'B1': '1/16', 'B2': '1/16'}
2026-06-10
民法 第 923 条 限定承認は、相続人の全員が共同でしなければならない
会社更生
```

- 1 つ目の問い: S が 1/2、A が 1/4、B1 と B2 が 1/8 ずつです。B の 1/4 を、B1 と B2 が代わりに受けて等分します。B の配偶者 BS と、A の配偶者 AS は相続人ではありません
- 2 つ目の問い: S が 1/2、B1 と B2 が 1/4 ずつです。A は初めから相続人でなかったことになり、子の 1/2 を B の系統だけで受けます。A に子がいても、その子は代わりに受けません
- 3 つ目の問い: 配偶者が 2/3、父母が 1/6 ずつです
- 4 つ目の問い: 全体の割合 1/2 に法定相続分を掛けて、S が 1/4、A が 1/8、B1 と B2 が 1/16 ずつです
- 5 つ目の問い: 2026 年 6 月 10 日です。初日（3 月 10 日）を数えず、3 月 11 日から数えて 3 か月です
- 6 つ目の問い: 限定承認は、相続人の全員（S・A・B1・B2）が共同でしなければなりません
- 7 つ目の問い: 会社更生です。民事再生は再建型ですが、個人も法人も使えます

オブジェクト図は、実装から生成したものです。

<!-- diagram: ch21-kaku-family -->
```plantuml
@startuml
title 創業者の家族（第 21 章）
object ":Family「家族」" as o1 {
}
object ":Person「人」" as o2 {
  code = 'F'
  parents = ()
  alive = False
  renounced = False
}
object ":Person「人」" as o3 {
  code = 'S'
  parents = ()
  alive = True
  renounced = False
}
object ":Person「人」" as o4 {
  code = 'A'
  alive = True
  renounced = False
}
object ":Person「人」" as o5 {
  code = 'AS'
  parents = ()
  alive = True
  renounced = False
}
object ":Person「人」" as o6 {
  code = 'B'
  alive = False
  renounced = False
}
object ":Person「人」" as o7 {
  code = 'BS'
  parents = ()
  alive = True
  renounced = False
}
object ":Person「人」" as o8 {
  code = 'B1'
  alive = True
  renounced = False
}
object ":Person「人」" as o9 {
  code = 'B2'
  alive = True
  renounced = False
}
object ":Marriage「婚姻」" as o10 {
}
object ":Marriage「婚姻」" as o11 {
}
object ":Marriage「婚姻」" as o12 {
}
o1 --> o2 : members
o1 --> o3 : members
o1 --> o4 : members
o1 --> o5 : members
o1 --> o6 : members
o1 --> o7 : members
o1 --> o8 : members
o1 --> o9 : members
o1 --> o10 : marriages
o1 --> o11 : marriages
o1 --> o12 : marriages
o4 --> o2 : parents
o4 --> o3 : parents
o6 --> o2 : parents
o6 --> o3 : parents
o8 --> o6 : parents
o8 --> o7 : parents
o9 --> o6 : parents
o9 --> o7 : parents
o10 --> o2 : partner
o10 --> o3 : other
o11 --> o4 : partner
o11 --> o5 : other
o12 --> o6 : partner
o12 --> o7 : other
@enduml
```

見比べる観点です。

- **矢印は子から親へ**: オブジェクト図の `parents` の矢印は、子から親に向きます。手で描いた家系図は、親から子へ線を引くのが普通です。モデルは「親を知っている子」で、子の一覧は家族から探します。第 16 章の企業グループと同じ向きです
- **婚姻は人の外にある**: 手で描いた図で、配偶者を人どうしの線にしていたら、その線が `Marriage` の箱に当たります

## 21.7 規則で言うと

1. **親が 2 人の自己参照は、関連の表にする。** ドメインモデルでは親の組を持たせ、親を先に作る
2. **割合は、分数のまま計算する。** 合計が 1 になることを、テストで確かめる
3. **再帰で、系統の中の割合を求める。** 代襲と再代襲を、同じ関数で書く。何代まで認めるかは引数にする

| 混同しやすい点 | モデルの違い |
| :--- | :--- |
| 相続分の分け方 | 順位の属性（配偶者の割合）と、系統の割合の掛け算です。配偶者の割合を先に決め、残りを血族の系統に配ります |
| 限定承認と相続放棄 | 多重度の違いです。限定承認は相続人の全員、放棄は各自です |

**このモデルが成り立たない場面**: 父母の一方だけが同じ兄弟姉妹の相続分、養子（普通養子・特別養子）、相続の欠格と廃除による代襲、胎児、同時に亡くなった人（同時死亡の推定）、遺言による相続分の指定、特別受益と寄与分、遺産分割、遺留分の計算の基礎になる財産の額（贈与の加算）と遺留分侵害額請求の期間（第 1048 条）、相続人ごとに違う熟慮期間の起算点、熟慮期間の伸長は扱いません。倒産は、手続きの分類だけを扱い、開始の原因や、債権者の権利の扱いは扱いません。

## 21.8 練習問題

| 種類 | 問題 |
| :--- | :--- |
| 想起 | 本文を閉じて、相続人の順位と配偶者の相続分の表（3 行）を書いてください |
| 生成 | 父母の一方だけが同じ兄弟姉妹の相続分を、父母の両方が同じ兄弟姉妹の半分にしてください。`blood_heirs` の兄弟姉妹の等分を、重み（両方なら 2、一方なら 1）で配る形に変えます。テストから書きます |
| 交互 | 第 16 章の企業グループの木と、この章の家系図を比べて、親の数、表の形（列か関連の表か）、再帰の問い合わせの `UNION` と `UNION ALL` の選び方の違いを説明してください |
| 図 | 相続ごとの選択（承認・放棄）を表せるように、相続（`inheritance`）と、相続ごとの選択（`acceptance`）の表を足した ER 図を描いてください |

??? note "解答（先に自分で取り組んでから、開いてください）"

    **想起**: 21.3 の表と見比べてください。配偶者の割合は、順位が下がるほど大きくなります（1/2・2/3・3/4）。

    **生成**: 兄弟姉妹ごとに、被相続人と同じ親の数（1 か 2）を重みにし、系統の割合を「重み / 重みの合計」にします。テストは、父母の両方が同じ X と、父だけが同じ Y がいて、配偶者がいない場合に、X が 2/3、Y が 1/3 になることを確かめます。

    **交互**: 会社の親は 1 社なので、`group_company` の 1 つの列（`parent_id`）で足ります。人の親は 2 人なので、親子の表に分けました。会社の木は親が 1 つなので、同じ会社に 2 回たどり着くことがなく、`UNION ALL` で足ります。家系図では、父と母の両方から同じ子にたどり着くので、`UNION` で重複を除きます。

    **図**: 相続の表 `inheritance`（`id`、被相続人 `decedent_id` は `person` への外部キー、相続の開始の日 `opened_on`）と、選択の表 `acceptance`（主キーは `inheritance_id` と `heir_id` の組、`choice`・`known_on`）を足します。`person` 1 人に相続は 0 か 1、相続 1 つに選択は 0 以上、相続人 1 人に選択は 0 以上です。`person.renounced` の列は、`acceptance.choice` に移します。

## 21.9 振り返り・まとめ

- 予想の 1 で、B の配偶者 BS を相続人にしましたか。代わりに受けるのは、B の子（被相続人の孫）です。配偶者の相続権は、亡くなった人の配偶者だけにあります
- 予想の 2 で、A の分を S に足しましたか。放棄した人は初めから相続人でなかったことになり、子の 1/2 を残りの子の系統で分けます。配偶者の 1/2 は変わりません

この章では、次のことをしました。

- 家系図を、親を参照する人の木と、婚姻の値オブジェクトで描き、親子と婚姻を関連の表にした
- 相続人の順位と、代襲・放棄を再帰の関数で書き、法定相続分と遺留分を分数で計算した
- 限定承認の多重度と熟慮期間を違反の報告にし、倒産の手続きを 2 軸の決定表にした

次の第 22 章は、連載の最終章です。国際取引のインコタームズを足し、連載全体のドメインを 1 つのデータベースと 1 枚の図にまとめます。
