---
type: Article
title: "第 6 章: エンティティと集約で特許権と実施権を守る"
description: "特許権と実施権（専用実施権・通常実施権）、共有、職務発明を題材に、番号で見分けるエンティティと、規則を 1 か所で守る集約を作る。第 1 部の到達チェックつき。"
tags: [article,business-law-programming,python]
status: draft
generated: { by: claude-code, at: 2026-12-05T00:00:00Z }
---

# 第 6 章: エンティティと集約で特許権と実施権を守る

## 6.1 この章の地図

特許権を持つ会社は、自分で発明を使う（**実施** する）だけでなく、他の会社に使わせる（**実施権** を設定・許諾する）ことができます。実施権には種類があり、1 つの特許権を何社かで持つ（**共有** する）と、使わせるのに全員の同意が要ります。

この章では、特許権を、番号で見分ける **エンティティ** にします。そして、「誰が実施できるか」「実施権を許諾してよいか」の規則を、特許権のクラスの中に閉じ込めます。規則を守る範囲を **集約** と呼びます。

| 項目 | 内容 |
| :--- | :--- |
| 経営法務の題材 | 専用実施権と通常実施権（登録の要否、特許権者自身の実施）、共有（自分で実施するときと、実施権を許諾するときの同意の違い）、職務発明の帰属 |
| 新しく使う Python | 同一性（`__eq__` と `__hash__`）、`@dataclass(eq=False)`、集合（`set`）の包含 `<=` |
| 新しく使うモデリング | エンティティ、集約と集約の境界 |
| 完成形 | エンティティ `Patent`「特許権」、値オブジェクト `License`「実施権」、列挙型 `LicenseKind`「実施権の種類」、`employee_invention_owner` |
| ファイル | 実装: `lib/chapter06/patent.py`／テスト: `test/chapter06/test_patent.py`（自分で書くときは `practice/chapter06/`） |
| 前提 | 第 2 章（値オブジェクト）、第 3 章（列挙型） |

### 用語とコードの対応

| 経営法務の言葉 | 意味 | コードの名前 |
| :--- | :--- | :--- |
| 実施 | 発明を業として使うこと（作る・使う・売るなど） | `can_practice` |
| 専用実施権 | 設定した範囲で、実施権者だけが独占して実施できる権利。特許権者自身も実施できなくなる | `LicenseKind.EXCLUSIVE` |
| 通常実施権 | 実施してよい、という権利。何社にでも許諾できる | `LicenseKind.NON_EXCLUSIVE` |
| 登録 | 特許庁の原簿に記録すること。専用実施権は、登録しないと効力が生じない | `License.registered` |
| 共有 | 1 つの特許権を、何人かで持つこと | `Patent.owners` |
| 職務発明 | 従業者が、会社の業務の範囲で、職務として行った発明 | `employee_invention_owner` |
| 特許番号 | 登録された特許権に付く番号 | `Patent.number` |

## 6.2 予想する

架空技研の畳める傘の特許権は、特許第 1 号です（番号は例のために作ったものです）。

1. 架空技研が、A 社に専用実施権を設定し、登録しました。架空技研は、自分で畳める傘を作って売れますか
2. 1 の専用実施権を、まだ登録していなかったらどうですか。A 社は実施できますか
3. 畳める傘の特許権を、架空技研と B 大学が共有しているとします。B 大学は、架空技研の同意なしに、(a) 自分で畳める傘を作れますか、(b) C 社に通常実施権を許諾できますか
4. 特許第 1 号の名前を、「畳める傘」から「折り畳み傘」に書き直しました。書き直す前と後の特許権は、同じ特許権ですか
5. 架空技研の従業者 E1 が、職務として発明をしました。勤務規則に、発明の権利についての定めがありません。特許を受ける権利は、初めに誰のものになりますか
6. **図を描く**: 特許権と実施権のクラス図を描いてください。特許権は実施権をいくつか持ち、実施権には種類（列挙型）があります。特許権と実施権を枠で囲み、「この枠の中の規則は、特許権が守る」ことを表してください

図の枠の例です。

<!-- diagram: manual -->
```plantuml
@startuml
hide empty members
package "?（集約の境界）" <<Rectangle>> {
  class "?「特許権」" as Patent
  class "?「実施権」" as License
}
enum "?「実施権の種類」" as Kind
Patent *-- License
License --> Kind
@enduml
```

## 6.3 実施権・共有・職務発明

### 専用実施権と通常実施権

特許権者は、特許発明を業として実施する権利を **専有** します（特許法 第 68 条）。他人に実施させる方法は、2 つです（2026 年 12 月 5 日に、特許法の条文で確かめました）。

| 特徴 | 専用実施権 | 通常実施権 |
| :--- | :--- | :--- |
| 実施できる人 | 実施権者だけ（設定した範囲で独占） | 実施権者（ほかの実施権者や特許権者も実施できる） |
| 特許権者自身の実施 | **できなくなる**（第 68 条 ただし書） | できる |
| 何社に | 同じ範囲には 1 社 | 何社にでも |
| 効力の発生 | **登録** で生じる（第 98 条） | 許諾の契約で生じる。登録しなくても、後から特許権を譲り受けた人に対抗できる（第 99 条。第 3 章の当然対抗） |
| 条文 | 第 77 条 | 第 78 条 |

この章のモデルでは、専用実施権は、特許の全部の範囲に設定するものとします。

### 共有

1 つの特許権を、何人かで持つことがあります。共同で開発した場合などです。共有の特許権には、**操作によって** 同意が要るかどうかが違う、という特徴があります（第 73 条）。

| 操作 | 他の共有者の同意 |
| :--- | :--- |
| 自分で実施する | **要らない**（契約で別に定めた場合を除く） |
| 専用実施権を設定する・通常実施権を許諾する | **要る** |
| 自分の持分を譲渡する | 要る |

自分で使うのは自由ですが、他人に使わせると、他の共有者の利益（その発明で得られる市場）が変わるからです。

### 職務発明

従業者が、会社の業務の範囲で、職務として発明をしたとき、それを **職務発明** と呼びます（第 35 条）。

- 契約や勤務規則で、あらかじめ会社のものにすると **定めていれば**、特許を受ける権利は、発明した時から **会社** のものになります（同条 第 3 項）。従業者は、相当の利益（金銭など）を受け取れます（同条 第 4 項）
- **定めがなければ**、特許を受ける権利は **従業者** のものです。会社は、その特許権について通常実施権を持ちます（同条 第 1 項）

第 7 章の職務著作では、定めがないときの向きが逆になります。

### エンティティと集約

第 2 章の存続期間は、中身が同じなら同じもの（値オブジェクト）でした。特許権は違います。特許第 1 号の名前を書き直しても、権利者が変わっても、**特許第 1 号は特許第 1 号** です。逆に、名前も権利者も同じ 2 つの特許権があっても、番号が違えば別の権利です。このように、中身ではなく **見分ける印（同一性）** で同じかどうかを決めるものを、**エンティティ** と呼びます。

実施権は、値オブジェクトにします。「A 社への通常実施権」は、中身（誰に・どの種類・登録したか）で決まるからです。

そのうえで、「誰が実施できるか」「実施権を許諾してよいか」の規則は、すべて特許権のクラスに置きます。実施権のリストを外から直接書き換えさせず、必ず特許権の操作（`grant_license`）を通します。こうすると、「専用実施権は 1 つまで」「共有なら全員の同意が要る」という規則を、1 か所で守れます。特許権と、その実施権のまとまりが、**集約** です。特許権は、集約の入口（ルート）です。ただし、Python のリストは、`patent.licenses.append(...)` と書けば外からも足せてしまいます。この章では、集約の中身は入口の操作で変える、という約束で守ります（言語で守らせるなら、組（`tuple`）で持ち、操作で新しい組に置き換えます）。

## 6.4 ドメインモデル

### コードの読み方（この章で増えるもの）

| 書き方 | 意味 |
| :--- | :--- |
| `@dataclass(eq=False)` | `==` を、属性の比較で自動で作らない（自分で書く） |
| `def __eq__(self, other: object) -> bool:` | `a == b` の意味を決める |
| `def __hash__(self) -> int:` | 集合（`set`）や辞書のキーに使うときの値を決める。`__eq__` で等しいものは、同じ値にする |
| `isinstance(other, Patent)` | `other` が `Patent` のインスタンスかを調べる |
| `{"A", "B"}` | 集合。重なりのない値の集まり |
| `set(a) <= b` | 集合 `a` のすべての要素が、集合 `b` に含まれる |
| `any(条件 for x in 一覧)` | 一覧のどれか 1 つでも条件を満たせば `True` |
| `license_` | `license` という名前は Python の組み込みにあるので、末尾に `_` を付けて避ける |

### Red: 同一性のテストを書く

`practice/chapter06/test_patent.py` を作ります。テストで何度も作る畳める傘の特許権は、関数 `umbrella` にします。

<!-- replay: set practice/chapter06/test_patent.py -->
```python
import pytest

from practice.chapter06.patent import (
    License,
    LicenseKind,
    Patent,
    employee_invention_owner,
)

EXCLUSIVE = LicenseKind.EXCLUSIVE
NON_EXCLUSIVE = LicenseKind.NON_EXCLUSIVE


def umbrella(owners: list[str] | None = None) -> Patent:
    return Patent("特許第 1 号", "畳める傘", owners or ["架空技研"])


def test_番号が同じなら同じ特許権() -> None:
    renamed = Patent("特許第 1 号", "折り畳み傘", ["架空技研"])
    assert umbrella() == renamed
    assert len({umbrella(), renamed}) == 1


def test_番号が違えば中身が同じでも別の特許権() -> None:
    assert umbrella() != Patent("特許第 2 号", "畳める傘", ["架空技研"])
    assert umbrella() != "特許第 1 号"


def test_実施権は値なので中身が同じなら等しい() -> None:
    assert License("A 社", NON_EXCLUSIVE) == License("A 社", NON_EXCLUSIVE)
```

`owners or ["架空技研"]` は、`owners` が `None`（省略）なら `["架空技研"]` を使う、という書き方です。

<!-- replay: run -->
```text
ModuleNotFoundError: No module named 'practice.chapter06.patent'
```

### Green: エンティティと値オブジェクト

`practice/chapter06/patent.py` を作ります。`Patent` は `eq=False` にして、`__eq__` と `__hash__` を番号だけで書きます。`License` は、これまでどおり `frozen=True` の値オブジェクトです。職務発明の関数は、次の Red で使うので、ここでは名前だけ作っておき、`import` のエラーを避けます。

<!-- replay: set practice/chapter06/patent.py -->
```python
from dataclasses import dataclass, field
from enum import Enum


class LicenseKind(Enum):
    """実施権の種類"""

    EXCLUSIVE = "専用実施権"
    NON_EXCLUSIVE = "通常実施権"


@dataclass(frozen=True)
class License:
    """実施権"""

    licensee: str
    kind: LicenseKind
    registered: bool = False

    def is_effective(self) -> bool:
        """効力があるか。専用実施権は登録しなければ効力が生じない。"""
        return self.kind is LicenseKind.NON_EXCLUSIVE or self.registered


@dataclass(eq=False)
class Patent:
    """特許権"""

    number: str
    title: str
    owners: list[str]
    licenses: list[License] = field(default_factory=list)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Patent) and self.number == other.number

    def __hash__(self) -> int:
        return hash(self.number)


def employee_invention_owner(
    employee: str, employer: str, rule_assigns_to_employer: bool
) -> str:
    raise NotImplementedError
```

<!-- replay: run -->
```text
3 passed
```

1 つ目のテストの `len({umbrella(), renamed}) == 1` は、2 つの特許権を集合に入れると、1 つにまとまることを確かめます。集合は `__hash__` と `__eq__` で重なりを調べるので、2 つを同じ番号で揃えておく必要があります。

`raise NotImplementedError` は、「まだ作っていない」ことを表すエラーです。呼ぶとエラーになるので、テストのない機能を、うっかり正しいと思い込むことがありません。

### Red: 実施・共有・職務発明のテスト

末尾に、実施と実施権のテストを足します。

<!-- replay: add practice/chapter06/test_patent.py -->
```python
def test_専用実施権は登録しなければ効力がない() -> None:
    assert License("A 社", EXCLUSIVE).is_effective() is False
    assert License("A 社", EXCLUSIVE, registered=True).is_effective() is True


def test_特許権者は自分で実施できる() -> None:
    assert umbrella().can_practice("架空技研") is True
    assert umbrella().can_practice("A 社") is False


def test_通常実施権者も実施できる() -> None:
    patent = umbrella()
    patent.grant_license(License("A 社", NON_EXCLUSIVE), consents={"架空技研"})
    assert patent.can_practice("A 社") is True
    assert patent.can_practice("架空技研") is True


def test_専用実施権を設定すると特許権者も実施できない() -> None:
    patent = umbrella()
    patent.grant_license(License("A 社", EXCLUSIVE, registered=True), {"架空技研"})
    assert patent.can_practice("A 社") is True
    assert patent.can_practice("架空技研") is False
```

共有と職務発明のテストも足します。

<!-- replay: add practice/chapter06/test_patent.py -->
```python
def test_共有の特許権は共有者が各自で実施できる() -> None:
    patent = umbrella(["架空技研", "B 大学"])
    assert patent.can_practice("B 大学") is True


def test_共有の特許権の実施権には全員の同意が要る() -> None:
    patent = umbrella(["架空技研", "B 大学"])
    assert patent.can_grant_license({"架空技研"}) is False
    with pytest.raises(ValueError, match="共有者全員の同意がない"):
        patent.grant_license(License("A 社", NON_EXCLUSIVE), {"架空技研"})
    assert patent.licenses == []


def test_職務発明は定めがなければ従業者のもの() -> None:
    assert employee_invention_owner("従業者 E1", "架空技研", False) == "従業者 E1"


def test_職務発明は定めがあれば初めから会社のもの() -> None:
    assert employee_invention_owner("従業者 E1", "架空技研", True) == "架空技研"
```

<!-- replay: run -->
```text
7 failed, 4 passed
```

`is_effective` は、すでに作ってあるので通ります。残りの 7 件は、操作がないか、職務発明の関数が `NotImplementedError` を起こして、失敗します。

### Green: 完成した実装

`patent.py` を、次の内容に書き換えます。

<!-- replay: set practice/chapter06/patent.py -->
```python
from dataclasses import dataclass, field
from enum import Enum


class LicenseKind(Enum):
    """実施権の種類"""

    EXCLUSIVE = "専用実施権"
    NON_EXCLUSIVE = "通常実施権"


@dataclass(frozen=True)
class License:
    """実施権"""

    licensee: str
    kind: LicenseKind
    registered: bool = False

    def is_effective(self) -> bool:
        """効力があるか。専用実施権は登録しなければ効力が生じない。"""
        return self.kind is LicenseKind.NON_EXCLUSIVE or self.registered


@dataclass(eq=False)
class Patent:
    """特許権"""

    number: str
    title: str
    owners: list[str]
    licenses: list[License] = field(default_factory=list)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Patent) and self.number == other.number

    def __hash__(self) -> int:
        return hash(self.number)

    def exclusive_licensee(self) -> str | None:
        for license_ in self.licenses:
            if license_.kind is LicenseKind.EXCLUSIVE and license_.is_effective():
                return license_.licensee
        return None

    def can_practice(self, who: str) -> bool:
        """その人が、特許発明を業として実施できるか。"""
        exclusive = self.exclusive_licensee()
        if exclusive is not None:
            return who == exclusive
        if who in self.owners:
            return True
        return any(x.licensee == who and x.is_effective() for x in self.licenses)

    def can_grant_license(self, consents: set[str]) -> bool:
        """実施権を設定・許諾するのに要る、共有者全員の同意がそろっているか。"""
        return set(self.owners) <= consents

    def grant_license(self, license_: License, consents: set[str]) -> None:
        if not self.can_grant_license(consents):
            raise ValueError("共有者全員の同意がない")
        if license_.kind is LicenseKind.EXCLUSIVE and any(
            x.kind is LicenseKind.EXCLUSIVE for x in self.licenses
        ):
            raise ValueError("専用実施権は 1 つまで")
        self.licenses.append(license_)


def employee_invention_owner(
    employee: str, employer: str, rule_assigns_to_employer: bool
) -> str:
    """職務発明の特許を受ける権利が、初めに誰のものになるか。"""
    if rule_assigns_to_employer:
        return employer
    return employee
```

<!-- replay: run -->
```text
11 passed
```

読みどころは、次の 4 つです。

- **実施できるかは、専用実施権から先に調べる**: 効力のある専用実施権があれば、その実施権者だけが実施でき、特許権者も実施できません。なければ、特許権者（共有なら各共有者）と、効力のある実施権者が実施できます。ガード（第 4 章）の順が、法律の優先の順です
- **共有者は、自分の実施に同意が要らない**: `can_practice` は、共有者の誰でも `True` を返し、同意を引数に取りません。同意が要るのは、`grant_license` だけです。同じ「共有」でも、操作によって規則が違うことを、引数の有無で表しています
- **規則を破る変更は、入口で止める**: 実施権のリストに足すのは、`grant_license` だけです。同意がそろわない、専用実施権が 2 つ目になる、のどちらかなら、リストを書き換える前にエラーにします（第 5 章の `fire` と同じ考え方）
- **同意は、集合の包含で調べる**: 「共有者全員が、同意した人の中にいる」は、集合の `<=` で 1 行です。同意の集合に共有者以外の人がいても、かまいません

完成形のテストには、ここまでの 11 件に加えて、登録の前の専用実施権では特許権者の実施が止まらないこと、専用実施権は 1 つまでであること、全員が同意すれば共有の特許権に実施権を許諾できることのテストがあります。

```bash
uv run pytest test/chapter06
```

```text
15 passed
```

### 予想の答え合わせ

次のクラス図は、完成した実装から生成したものです。

<!-- diagram: ch06-patent -->
```plantuml
@startuml
title 特許権と実施権（第 6 章）
hide empty members
package "特許権の集約" <<Rectangle>> {
class "Patent「特許権」" as Patent {
  + number: str
  + title: str
  + owners: list[str]
  + exclusive_licensee(): str | None
  + can_practice(who: str): bool
  + can_grant_license(consents: set[str]): bool
  + grant_license(license_: License, consents: set[str]): None
}
class "License「実施権」" as License {
  + licensee: str
  + registered: bool
  + is_effective(): bool
}
}
enum "LicenseKind「実施権の種類」" as LicenseKind {
  EXCLUSIVE「専用実施権」
  NON_EXCLUSIVE「通常実施権」
}
Patent *-- "*" License : licenses
License --> "1" LicenseKind : kind
@enduml
```

見比べる観点です。

- **特許権と実施権を、同じ枠に入れたか**: 枠が集約の境界です。枠の中の線は、黒いひし形（`*--`）で描いています。**コンポジション** と呼び、「実施権は、特許権の一部で、特許権なしには存在しない」ことを表します
- **実施権の種類を、枠の外にしたか**: 実施権の種類は、どの特許権にも共通の選択肢で、特許権が守る規則の中身ではありません
- **実施権の多重度は `*` か**: 1 つの特許権は、実施権を 0 個以上持ちます。「専用実施権は 1 つまで」は、多重度ではなく、`grant_license` の規則で守ります。図に描けない規則があることも、図を読む時の注意点です
- **権利者を、別のクラスにしたか**: この章では、権利者を名前の文字列のリスト（`owners: list[str]`）にしました。権利者に住所や持分などの情報が増えたら、別のクラスにして関連で結びます

次に、問いの答えです。次の内容を `practice/chapter06/answer.py` に保存して、`uv run python -m practice.chapter06.answer` で実行します。

```python
from lib.chapter06.patent import License, LicenseKind, Patent, employee_invention_owner

registered = Patent("特許第 1 号", "畳める傘", ["架空技研"])
registered.grant_license(License("A 社", LicenseKind.EXCLUSIVE, registered=True), {"架空技研"})
print("1", registered.can_practice("架空技研"))
unregistered = Patent("特許第 1 号", "畳める傘", ["架空技研"])
unregistered.grant_license(License("A 社", LicenseKind.EXCLUSIVE), {"架空技研"})
print("2", unregistered.can_practice("架空技研"), unregistered.can_practice("A 社"))
shared = Patent("特許第 1 号", "畳める傘", ["架空技研", "B 大学"])
print("3", shared.can_practice("B 大学"), shared.can_grant_license({"B 大学"}))
print("4", registered == Patent("特許第 1 号", "折り畳み傘", ["架空技研"]))
print("5", employee_invention_owner("従業者 E1", "架空技研", rule_assigns_to_employer=False))
```

```text
1 False
2 True False
3 True False
4 True
5 従業者 E1
```

- 1 つ目の問い: できません。登録した専用実施権は、特許権者自身の実施も止めます
- 2 つ目の問い: 架空技研は実施でき、A 社は実施できません。専用実施権は、登録して初めて効力が生じます
- 3 つ目の問い: (a) できます。共有者は、各自で実施できます。(b) できません。実施権の許諾には、架空技研の同意が要ります
- 4 つ目の問い: 同じ特許権です。エンティティは、番号で見分けます
- 5 つ目の問い: 従業者 E1 です。会社（架空技研）は、その特許権について通常実施権を持ちます

## 6.5 規則で言うと

1. **見分ける印で同じかを決めるものは、エンティティにする。** 中身が変わっても、同じものとして追いかける
2. **中身で決まるものは、値オブジェクトにする。** エンティティの属性に持たせる
3. **規則は、集約の入口に置く。** 集約の中身は、入口の操作を通してだけ変える
4. **規則を破る変更は、書き換える前に止める。** 途中まで書き換えて、規則が崩れた状態を残さない

| 混同しやすい点 | 違い |
| :--- | :--- |
| 専用実施権と通常実施権 | 特許権者自身が実施できるか（できない・できる）、許諾の多重度（同じ範囲に 1 か多か）、登録が効力の要件か（要件・要件でない）の 3 つの違いです。モデルでは、`can_practice` の最初のガードと、`grant_license` の規則と、`is_effective` に分かれています |
| 実施と許諾（共有のとき） | 共有者が自分で使う（実施）のに同意は要らず、他人に使わせる（許諾）には全員の同意が要ります。モデルでは、同意を引数に取る操作と、取らない操作の違いです |
| 職務発明と職務著作 | 定めがないときの帰属の向きが逆です。職務発明は従業者に、職務著作（第 7 章）は会社に帰属します |
| 値オブジェクトとエンティティ | 存続期間（第 2 章）は中身で等しく、変えられません。特許権は番号で等しく、実施権を足すと中身が変わります |

**このモデルが成り立たない場面**: 実施権は、地域・期間・内容（作るだけ、など）を限って設定できますが、このモデルは特許の全部の範囲だけを扱います（範囲が重ならなければ、専用実施権を複数設定できます）。専用実施権者が通常実施権を許諾するには、特許権者の承諾が要ります（第 77 条 第 4 項）。共有の持分の譲渡、契約で共有者の実施を制限する定め、職務発明の「相当の利益」の決め方、裁定による通常実施権・先使用権（第 79 条）は扱いません。

## 6.6 練習問題

| 種類 | 問題 |
| :--- | :--- |
| 想起 | 本文を閉じて、`can_practice` を書いてください。専用実施権・権利者・実施権者の順に調べます |
| 生成 | 職務発明で、会社が従業者の特許を受ける権利を持たない場合でも、会社が通常実施権を持つことを、関数 `employer_can_practice(rule_assigns_to_employer: bool) -> bool`（常に `True`）と、その理由を書いたテストで表してください |
| 多様 | 次の場面を、手で答えてから確かめてください。(a) 共有者の架空技研と B 大学の両方が同意して、C 社に通常実施権を許諾した。C 社は実施できるか、(b) A 社への登録した専用実施権がある特許に、B 社への専用実施権を足そうとした |
| 図 | 共有の特許権（架空技研と B 大学）に、C 社への通常実施権が 1 つあるときの、オブジェクト図を描いてください |

??? note "解答（先に自分で取り組んでから、開いてください）"

    **想起**: 本文の完成形と見比べます。専用実施権を最初に調べているか、専用実施権の効力（登録）を `is_effective` で調べているかを確かめてください。

    **生成**: 職務発明について会社が持つ通常実施権は、定めの有無にかかわらず、法律で認められます（特許法 第 35 条 第 1 項）。定めがあれば、会社は特許を受ける権利そのものを持つので、なおさら実施できます。

    ```python
    def employer_can_practice(rule_assigns_to_employer: bool) -> bool:
        return True


    def test_職務発明では定めがなくても会社は実施できる() -> None:
        assert employer_can_practice(rule_assigns_to_employer=False) is True
    ```

    **多様**: (a) 実施できます。(b) 「専用実施権は 1 つまで」のエラーになります。

    ```python
    def test_多様の解答() -> None:
        shared = Patent("特許第 1 号", "畳める傘", ["架空技研", "B 大学"])
        shared.grant_license(License("C 社", LicenseKind.NON_EXCLUSIVE), {"架空技研", "B 大学"})
        assert shared.can_practice("C 社") is True
        single = Patent("特許第 1 号", "畳める傘", ["架空技研"])
        single.grant_license(License("A 社", LicenseKind.EXCLUSIVE, registered=True), {"架空技研"})
        with pytest.raises(ValueError, match="1 つまで"):
            single.grant_license(License("B 社", LicenseKind.EXCLUSIVE), {"架空技研"})
    ```

    **図**: 権利者は文字列のリストなので、特許権の箱の中に値として書きます。実施権は別の箱です。

    <!-- diagram: manual -->
    ```plantuml
    @startuml
    object ":Patent「特許権」" as o1 {
      number = '特許第 1 号'
      title = '畳める傘'
      owners = ['架空技研', 'B 大学']
    }
    object ":License「実施権」" as o2 {
      licensee = 'C 社'
      kind = NON_EXCLUSIVE「通常実施権」
      registered = False
    }
    o1 --> o2 : licenses
    @enduml
    ```

## 6.7 到達チェック（第 1 部）

第 1〜6 章で学んだことを、**本文を見ずに、白紙に書き出して** 確かめます。書き終えてから、右の列の節と見比べてください。書けなかった項目は、その節に戻ります。

| # | 白紙に書き出すこと | 見比べる節 |
| :--- | :--- | :--- |
| 1 | 値オブジェクトとエンティティの違いを、存続期間と特許権を例に、3 行で説明する | 2.3、6.3 |
| 2 | 特許権と実施権の集約の境界を描き、境界の入口の操作を 1 つ挙げる | 6.4 の答え合わせ |
| 3 | **図を描く**: 知的財産権・産業財産権・4 つの権利・著作権の汎化のクラス図 | 1.4 |
| 4 | 産業財産権 4 つの比較表（実体審査・出願公開・当然対抗・過失の推定）と、争う制度の表（使える人と期間） | 3.3 |
| 5 | 特許の要件を調べる順と、新規性喪失の例外の期間の数え方 | 4.3 |
| 6 | **図を描く**: 特許出願の、出願から消滅までの状態機械図 | 5.4 の答え合わせ |
| 7 | 2024 年 2 月 29 日に出願した特許権と実用新案権の満了日を、計算の決まりとともに書く | 2.3 |

## 6.8 振り返り

- 予想の 1・2 で、登録の有無を見落としませんでしたか
- 到達チェックで書けなかった項目は、どれでしたか。その節を読み直す前に、なぜ書けなかったかを 1 行で書いてみてください
- 身の回りで「番号で見分けるもの」（社員番号、注文番号など）と「中身で見分けるもの」（金額、色など）を、2 つずつ挙げてください

## 6.9 まとめ

- 特許権を、番号で見分けるエンティティ `Patent` にした。名前が変わっても同じ特許権として扱う
- 実施権を、値オブジェクト `License` にし、特許権の集約の中に入れた。実施権を足すのは、入口の `grant_license` だけにした
- 専用実施権・通常実施権・共有の規則を、特許権の操作のガードと、書き換える前の確かめで守った
- 職務発明は、定めがなければ従業者のもの、定めがあれば初めから会社のもの

第 7 章では、著作権と不正競争防止法を扱います。営業秘密や職務著作の「要件を全部満たすか」を、小さな条件を組み合わせる **仕様** で作ります。
