---
type: Article
title: "第 1 章: 準備とはじめてのクラス図"
description: "知的財産権の全体像（産業財産権と著作権）を題材に、テストを先に書いて関数とクラスを作り、そのクラスを UML のクラス図で読み書きする。"
tags: [article,business-law-programming,python]
status: draft
generated: { by: claude-code, at: 2026-12-05T00:00:00Z }
---

# 第 1 章: 準備とはじめてのクラス図

## 1.1 この章の地図

この章では、発明やデザイン、ブランドのマーク、文章などを守る **知的財産権** の分け方を、Python の関数とクラスにします。そして、作ったクラスを **UML のクラス図** で表します。テストを先に書いてから関数を作る手順（テスト駆動開発、TDD）も、ここで体験します。

この連載では、経営法務の用語と規則を、2 つの形でプログラムにします。

- **ドメインモデル**: 用語を、クラス（データと操作のまとまり）と、クラスどうしの関係にしたもの。第 1〜7 章で学びます
- **データモデル**: 同じ用語を、データベースの表（テーブル）と、表どうしの関係にしたもの。第 8 章から学びます

どちらも、UML の図で表してから、コードにします。この章は、その最初の 1 つ（クラスが 1 つだけのドメインモデル）です。

| 項目 | 内容 |
| :--- | :--- |
| 経営法務の題材 | 知的財産権の全体像（産業財産権の 4 つの権利と著作権）、権利を守る目的、権利が生まれるきっかけ |
| 新しく使う Python | pytest（`def test_…` と `assert`）、関数（`def`）。クラス（`@dataclass`）は、読み方の紹介だけです（詳しくは第 2 章） |
| 新しく使うモデリング | クラス図の読み方（クラス名・属性・操作） |
| 完成形 | 権利の種類を分ける 2 つの関数と、知的財産権を表すクラス `IntellectualProperty`。そのテスト |
| ファイル | 実装: `lib/chapter01/intellectual_property.py`／テスト: `test/chapter01/test_intellectual_property.py`（自分で書くときは、`practice/chapter01/` に、同じ名前で作ります） |
| 前提 | なし。法律とプログラミングの知識は要りません |

### 用語とコードの対応

| 経営法務の言葉 | 意味 | コードの名前 |
| :--- | :--- | :--- |
| 知的財産権 | 人の知的な創作や、商売の信用を表すマークなどを、法律で守る権利の総称 | `IntellectualProperty` クラス |
| 権利の種類 | 特許権・実用新案権・意匠権・商標権・著作権 など | `kind` |
| 権利者 | その権利を持つ人や会社 | `holder` |
| 産業財産権 | 知的財産権のうち、特許権・実用新案権・意匠権・商標権の 4 つ | `INDUSTRIAL_PROPERTY_RIGHTS`、`is_industrial_property` |
| 保護の目的 | その権利を定めた法律が、何のために権利を守るか | `protection_purpose` |

## 1.2 環境を準備する

### 必要なもの

| 必要なもの | 説明 |
| :--- | :--- |
| ターミナル | コマンドを打ち込む画面。Windows は「PowerShell」、macOS は「ターミナル」を、検索して開きます |
| Git | サンプルコードを入手するための道具。無いときは、ZIP ファイルでも入手できます（後述） |
| uv | Python と、必要なライブラリを用意する道具。次の手順でインストールします |
| エディタ | コードを書くための道具。[VS Code](https://code.visualstudio.com/) などをお勧めします |
| 紙と鉛筆 | 「予想する」で、図を手で描きます |

Python 本体を、先に入れておく必要はありません。uv が、必要な版（Python 3.12）を、自動で用意します。初回は、ダウンロードのために、インターネットへの接続が必要で、時間がかかります。

### コマンドの実行のしかた

この記事のコマンドは、コードブロックの内容を、そのままターミナルに貼り付けて、Enter キーを押して実行します。`$` や `>` のようなプロンプトの記号は、書いていません。

### uv をインストールする

Windows の PowerShell では、次のコマンドを実行します。

```bash
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

macOS と Linux では、次のコマンドを実行します。

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

どちらも、インターネット上のスクリプトを実行するコマンドです。実行する前に、[公式の案内](https://docs.astral.sh/uv/getting-started/installation/) に同じコマンドが書かれていることを確かめてください。インストールしたら、ターミナルを開き直して、バージョンが表示されることを確かめます。

```bash
uv --version
```

### サンプルコードを入手する

```bash
git clone https://github.com/k2works/getting-started-business-law.git
```

Git が無いときは、[リポジトリのページ](https://github.com/k2works/getting-started-business-law) の「Code」ボタンから「Download ZIP」を選んで入手し、展開します。

### テストが動くことを確かめる

サンプルコードは、`apps/business-law-programming/python/` にあります。そこへ移動して、ライブラリを用意し、第 1 章の完成形のテストを実行します（ZIP で入手したときは、1 行目のフォルダの名前を、展開したフォルダの名前に置き換えます）。

```bash
cd getting-started-business-law/apps/business-law-programming/python
```

```bash
uv sync
```

```bash
uv run pytest test/chapter01
```

```text
10 passed
```

実際の画面には、ほかに、実行した場所やかかった時間も表示されます。この記事では、結果の行だけを載せます。この先のコマンドは、すべて `apps/business-law-programming/python/` で実行します。

### 完成形と、自分のコード

準備の確認で、テストが**最初から通った**のは、リポジトリに、完成した実装とテストが入っているからです。

| ディレクトリ | 中身 | 使い方 |
| :--- | :--- | :--- |
| `lib/chapterNN/` | 各章の完成した実装 | 答え合わせ用。自分のコードを書き終えてから開く |
| `test/chapterNN/` | 各章の完成したテスト | 答え合わせ用 |
| `practice/chapterNN/` | **自分のコードを書く場所** | 章ごとに、自分で作る |

完成形を写すだけでは、テストを先に書く体験になりません。先に自分で考えて、書いてから、`lib/` と `test/` を開いて、答え合わせをしてください。

## 1.3 予想する

コードを読む前に、次の問いに自分で答えてみてください。紙に書くのがお勧めです。

架空の会社「架空技研」は、次の 3 つを持っています。

| 名前 | 中身 | 権利の種類 |
| :--- | :--- | :--- |
| 畳める傘 | ボタン 1 つで畳める傘の仕組み（発明） | 特許権 |
| ロゴ | 商品に付ける会社のマーク | 商標権 |
| 取扱説明書 | 傘の使い方を書いた文章 | 著作権 |

1. 3 つのうち、産業財産権はどれですか
2. 3 つの権利は、それぞれ何の目的で守られていますか
3. 3 つの権利は、それぞれ何をきっかけに生まれますか（役所に申し込んで登録されたときか、作ったときか）
4. 架空技研は、ほかの会社に知られていない製造のノウハウ（営業秘密）も持っています。これを「権利の種類」として関数に渡すと、どうなるとよいですか
5. **図を描く**: 「知的財産権」を、1.4 の最後で説明するクラス図の書き方で、紙に描いてください。知的財産権は、名前・種類・権利者の 3 つの値を持ち、産業財産権かどうか・保護の目的・生まれるきっかけを答えられます。値と操作には、1.1 の「コードの名前」と、`purpose`・`arises_by` を使います

図の枠の例です。中身は、自分で書き入れてください。

<!-- diagram: manual -->
```plantuml
@startuml
hide empty members
class "?「知的財産権」" as Blank {
}
note right of Blank
  1 段目: クラスの名前
  2 段目: 属性（持っている値）
  3 段目: 操作（答えられること）
end note
@enduml
```

## 1.4 知的財産権の分け方の考え方

### 知的財産権の全体像

知的財産権は、形のない「知恵」や「信用」を、法律で守る権利です。この連載で扱う権利を、守る対象と一緒に並べます。

| 権利 | 守るもの | 定める法律 |
| :--- | :--- | :--- |
| 特許権 | 発明（自然法則を利用した、新しく高度な技術のアイデア） | 特許法 |
| 実用新案権 | 考案（物品の形・構造・組合せの工夫） | 実用新案法 |
| 意匠権 | デザイン（物品などの形・模様・色彩） | 意匠法 |
| 商標権 | 商品やサービスに付けるマーク（文字・図形など） | 商標法 |
| 著作権 | 著作物（文章・絵・音楽・プログラムなどの表現） | 著作権法 |

このうち上の 4 つを **産業財産権** と呼び、特許庁が受け付けと登録を行います。著作権は、産業財産権には入りません。

この分け方を、UML の **クラス図** で表すと、次のようになります。三角の矢印は「〜の一種」を表します（**汎化**。詳しくは第 3 章）。

<!-- diagram: manual -->
```plantuml
@startuml
title 知的財産権の分け方（この章で扱う範囲）
hide empty members
class 知的財産権
class 産業財産権
class 特許権
class 実用新案権
class 意匠権
class 商標権
class 著作権
知的財産権 <|-- 産業財産権
知的財産権 <|-- 著作権
産業財産権 <|-- 特許権
産業財産権 <|-- 実用新案権
産業財産権 <|-- 意匠権
産業財産権 <|-- 商標権
@enduml
```

この章では、この 7 つの箱をクラスに分けず、1 つのクラス `IntellectualProperty` に「種類」という値（`kind`）を持たせて表します。種類ごとに違う規則がまだ少ないからです。種類ごとの違いが増えたら、第 3 章で列挙型にします。

### 守る目的の違い

それぞれの法律は、第 1 条に目的を書いています。特許法・実用新案法・意匠法・商標法は「**産業の発達**」に寄与すること、著作権法は「**文化の発展**」に寄与することです。新しい技術やデザインを守るのは、産業を発達させるため、文章や音楽などの表現を守るのは、文化を発展させるためです。

### 権利が生まれるきっかけ

産業財産権は、特許庁に出願し、審査などを経て **登録されたとき** に生まれます（たとえば特許法 第 66 条「特許権は、設定の登録により発生する」）。一方、著作権は、著作物を **創作したとき** に生まれ、申し込みや登録などの手続き（方式）を要しません（著作権法 第 17 条 第 2 項、第 51 条 第 1 項）。これを **無方式主義** と呼びます。

この章のモデルは、この違いを「生まれるきっかけ」を答える操作にします。出願から登録までの手続きは、第 5 章で状態機械にします。

### この連載で扱わないもの

製造のノウハウや顧客の名簿のような **営業秘密** は、不正競争防止法で守られますが、特許権のような「登録された権利」ではありません（第 7 章で扱います）。この章の関数には、知らない種類の名前を渡されたら、黙って `False` を返すのではなく、**エラーで知らせる** ようにします。誤った分類を、そのまま先へ流さないためです。

### クラス図の書き方

**クラス** は、「名前の付いた、データ（値）と操作のまとまり」です。UML の **クラス図** では、クラスを 3 段の箱で描きます。例として、この章とは別の「契約」を描きます。

<!-- diagram: manual -->
```plantuml
@startuml
hide empty members
class "Contract「契約」" as Contract {
  + title: str
  + price: int
  + months: int
  + monthly_price(): float
}
@enduml
```

| 段 | 書くこと | 例 |
| :--- | :--- | :--- |
| 1 段目 | クラスの名前。この連載では、コードの名前（英語）と法律の用語（日本語）を並べる | `Contract「契約」` |
| 2 段目 | **属性**: クラスが持つ値。`名前: 型` の形 | `price: int`（代金は整数） |
| 3 段目 | **操作**: クラスに頼めること。`名前(引数): 戻り値の型` の形 | `monthly_price(): float`（1 か月当たりの代金を小数で返す） |

先頭の `+` は、「外から使ってよい」（公開）という印です。型の `str` は文字列、`int` は整数、`float` は小数、`bool` は真偽値（`True` か `False`）です。

## 1.5 ドメインモデル

### コードの読み方（最小限）

読むために、最低限の対応を表にします。**全部を覚える必要はありません。** 分からなくなったときに、この表に戻ってきてください。

| 書き方 | 意味 | 詳しくは |
| :--- | :--- | :--- |
| `def 名前(引数):` | 関数を作る。引数を受け取って結果を返す処理に、名前を付ける | この章 |
| `return 値` | 関数の結果を返す | この章 |
| `kind: str` | 引数 `kind` は文字列（`str`）を渡す、という**型ヒント**。クラス図の `kind: str` と同じ書き方 | 第 2 章 |
| `-> bool` / `-> None` | 関数が返す値の型ヒント。テストの関数には `-> None` を付ける | 第 2 章 |
| `("A", "B")` | 値を順に並べた組（**タプル**）。中身は後から変えられない | 第 3 章 |
| `値 in 組` | 値が組の中にあれば `True`、なければ `False` | 第 3 章 |
| `if 条件:` | 条件が成り立つときだけ、字下げした中の処理を実行する | 第 4 章 |
| `raise ValueError(...)` | 「この入力は、おかしい」と、エラーを起こして知らせる | 第 4 章 |
| `f"…{kind}"` | 文字列の中の `{kind}` に、変数の値を埋め込む | この章 |
| `@dataclass` と `class 名前:` | 属性を並べるだけで、クラスを作る | 第 2 章 |
| `from ... import ...` | 他のファイルで作った関数などを読み込む | 第 6 章 |

テストのコードには、次の書き方が出てきます。

| 書き方 | 意味 |
| :--- | :--- |
| `def test_名前() -> None:` | テストを 1 つ作る。pytest は、`test_` で始まる名前の関数を実行する。名前は日本語でよい。「何を確かめるか」を文章で書く |
| `assert 式` | 式が成り立つ（`True` になる）ことを確かめる。成り立たなければ、テストは失敗する |
| `assert not 式` | 式が成り立たない（`False` などになる）ことを確かめる |
| `値 is False` | 値が `False` そのものかを調べる |
| `==` | 左と右が等しいかを調べる（`=` は、値を名前に結び付ける別の意味） |
| `with pytest.raises(ValueError, match="…"):` | 中の処理で `ValueError` が起き、その説明文に「…」が含まれることを確かめる |

### Red: 最初のテストを書く

最初に、実装がまだない関数のテストを書きます。

1. 章のディレクトリを作ります。

    ```bash
    mkdir practice/chapter01
    ```

2. `practice/chapter01/test_intellectual_property.py` を作って、次の内容を書きます。ファイル名は `test_` で始めます。

    <!-- replay: set practice/chapter01/test_intellectual_property.py -->
    ```python
    from practice.chapter01.intellectual_property import is_industrial_property


    def test_特許権は産業財産権() -> None:
        assert is_industrial_property("特許権")
    ```

3. テストを実行します。

    ```bash
    uv run pytest practice/chapter01
    ```

関数がないので、失敗します。**失敗を確かめることが大切です。**

<!-- replay: run -->
```text
ModuleNotFoundError: No module named 'practice.chapter01.intellectual_property'
```

### Green: 最小の実装で通す

産業財産権の 4 つの名前を組（タプル）にして、渡された種類がその中にあるかを返します。`practice/chapter01/intellectual_property.py` を作って、次の内容を書きます。

<!-- replay: set practice/chapter01/intellectual_property.py -->
```python
INDUSTRIAL_PROPERTY_RIGHTS = ("特許権", "実用新案権", "意匠権", "商標権")


def is_industrial_property(kind: str) -> bool:
    return kind in INDUSTRIAL_PROPERTY_RIGHTS
```

`INDUSTRIAL_PROPERTY_RIGHTS` のように、全部を大文字で書いた名前は、**定数**（途中で変えない値）の印です。もう一度、`uv run pytest practice/chapter01` を実行します。

<!-- replay: run -->
```text
1 passed
```

### 次のテストを足す

残りの 3 つの産業財産権と、著作権も確かめます。テストのファイルの末尾に、書き足します。

<!-- replay: add practice/chapter01/test_intellectual_property.py -->
```python
def test_実用新案権と意匠権と商標権も産業財産権() -> None:
    assert is_industrial_property("実用新案権")
    assert is_industrial_property("意匠権")
    assert is_industrial_property("商標権")


def test_著作権は産業財産権ではない() -> None:
    assert is_industrial_property("著作権") is False
```

<!-- replay: run -->
```text
3 passed
```

この 2 つは、実装を変えなくても通ります。それでも残すのは、「産業財産権は 4 つで、著作権は入らない」という 1.4 の分け方の記録になるからです。

著作権のテストは、`assert not …` ではなく `… is False` と書きました。`is False` は、値が `False` そのものであることを確かめます。`assert not` だと、`False` でなく「何もない」を表す `None` が返っても通ってしまいます。この関数は「産業財産権か、そうでないか」をはっきり答える約束なので、`False` そのものを求めます。

次に、1.4 で決めた「知らない種類はエラーで知らせる」を確かめます。ファイルの先頭を、次のようにします。`import pytest` と `from` の行の間は、1 行空けます（完成形と同じ形です）。

<!-- replay: imports practice/chapter01/test_intellectual_property.py -->
```python
import pytest

from practice.chapter01.intellectual_property import is_industrial_property
```

末尾に次のテストを書き足します。

<!-- replay: add practice/chapter01/test_intellectual_property.py -->
```python
def test_この連載で扱わない権利の名前はエラーになる() -> None:
    with pytest.raises(ValueError, match="扱わない権利: 営業秘密"):
        is_industrial_property("営業秘密")
```

実行すると、失敗します。今の実装は、知らない名前にも `False` を返すからです。

<!-- replay: run -->
```text
1 failed, 3 passed
```

産業財産権なら `True`、著作権なら `False`、それ以外はエラーにします。

<!-- replay: set practice/chapter01/intellectual_property.py -->
```python
INDUSTRIAL_PROPERTY_RIGHTS = ("特許権", "実用新案権", "意匠権", "商標権")


def is_industrial_property(kind: str) -> bool:
    if kind in INDUSTRIAL_PROPERTY_RIGHTS:
        return True
    if kind == "著作権":
        return False
    raise ValueError(f"この連載で扱わない権利: {kind}")
```

<!-- replay: run -->
```text
4 passed
```

`return` を実行すると、関数はそこで終わります。そのため、2 つの `if` のどちらにも当てはまらないときだけ、最後の `raise` に進みます。

### 保護の目的を答える

保護の目的を答える関数 `protection_purpose` を作ります。先に、テストを書きます。`import` の行を、次のように書き換えます。

<!-- replay: imports practice/chapter01/test_intellectual_property.py -->
```python
import pytest

from practice.chapter01.intellectual_property import (
    is_industrial_property,
    protection_purpose,
)
```

読み込む名前が多くて 1 行に収まらないときは、括弧で囲んで、1 つずつ行を分けます。末尾に、次のテストを足します。

<!-- replay: add practice/chapter01/test_intellectual_property.py -->
```python
def test_産業財産権の目的は産業の発達() -> None:
    assert protection_purpose("特許権") == "産業の発達"


def test_著作権の目的は文化の発展() -> None:
    assert protection_purpose("著作権") == "文化の発展"
```

実行して、失敗することを確かめます。

<!-- replay: run -->
```text
ImportError: cannot import name 'protection_purpose'
```

実装の末尾に足します。産業財産権かどうかの判定は、`is_industrial_property` を使います。同じ判定を 2 回書かずに済み、知らない種類のエラーも、そのまま引き継げます。

<!-- replay: add practice/chapter01/intellectual_property.py -->
```python
def protection_purpose(kind: str) -> str:
    if is_industrial_property(kind):
        return "産業の発達"
    return "文化の発展"
```

<!-- replay: run -->
```text
6 passed
```

### 知的財産権をクラスにする

ここまでは、権利の種類を、毎回、関数に渡していました。けれども、実際の権利は「畳める傘の特許権を、架空技研が持つ」のように、名前・種類・権利者がひとまとまりです。そこで、この 3 つを 1 つにまとめた **知的財産権のクラス** を作ります。

テストを先に書きます。`import` の行を書き換えて、末尾に足します。

<!-- replay: imports practice/chapter01/test_intellectual_property.py -->
```python
import pytest

from practice.chapter01.intellectual_property import (
    IntellectualProperty,
    is_industrial_property,
    protection_purpose,
)
```

<!-- replay: add practice/chapter01/test_intellectual_property.py -->
```python
def test_権利は名前と種類と権利者を持つ() -> None:
    right = IntellectualProperty(name="畳める傘", kind="特許権", holder="架空技研")
    assert right.name == "畳める傘"
    assert right.kind == "特許権"
    assert right.holder == "架空技研"


def test_権利の分類と目的は関数と同じ値になる() -> None:
    right = IntellectualProperty(name="取扱説明書", kind="著作権", holder="架空技研")
    assert not right.is_industrial_property()
    assert right.purpose() == "文化の発展"
```

`IntellectualProperty(name="畳める傘", ...)` は、クラスから、具体的な 1 つの権利を作る書き方です。作ったもの（ここでは `right`）を **インスタンス** と呼びます。`right.name` で、そのインスタンスの属性を読みます。`right.purpose()` で、操作を呼び出します。

<!-- replay: run -->
```text
ImportError: cannot import name 'IntellectualProperty'
```

実装の先頭に `from dataclasses import dataclass` を、末尾にクラスを足します。`@dataclass` を付けると、属性を `名前: 型` と並べるだけで、クラスを作れます（詳しくは第 2 章）。`def` を字下げしてクラスの中に書くと、そのクラスの操作（**メソッド**）になります。メソッドの最初の引数 `self` は、そのインスタンス自身です。

<!-- replay: imports practice/chapter01/intellectual_property.py -->
```python
from dataclasses import dataclass
```

<!-- replay: add practice/chapter01/intellectual_property.py -->
```python
@dataclass
class IntellectualProperty:
    """知的財産権"""

    name: str
    kind: str
    holder: str

    def is_industrial_property(self) -> bool:
        return is_industrial_property(self.kind)

    def purpose(self) -> str:
        return protection_purpose(self.kind)
```

<!-- replay: run -->
```text
8 passed
```

メソッドの中の `is_industrial_property(self.kind)` は、メソッド自身ではなく、ファイルの上で作った関数 `is_industrial_property` を呼びます（メソッドは、`self.is_industrial_property()` と書かないと呼べません）。名前が同じなのは、どちらも同じ「産業財産権かどうか」を表すからです。

クラスの直後の `"""知的財産権"""` は、**docstring**（説明の文）です。この連載では、1 行目に法律の用語を書きます。クラス図の「`IntellectualProperty「知的財産権」`」は、この 1 行目から作ります。

### 権利が生まれるきっかけを答える

最後に、1.4 の「登録で生まれるか、創作で生まれるか」を、メソッド `arises_by` にします。テストを末尾に足します。

<!-- replay: add practice/chapter01/test_intellectual_property.py -->
```python
def test_産業財産権は登録で生まれる() -> None:
    right = IntellectualProperty(name="ロゴ", kind="商標権", holder="架空技研")
    assert right.arises_by() == "登録"


def test_著作権は創作した時に生まれる() -> None:
    right = IntellectualProperty(name="取扱説明書", kind="著作権", holder="架空技研")
    assert right.arises_by() == "創作"
```

<!-- replay: run -->
```text
2 failed, 8 passed
```

`arises_by` がまだないので、2 つのテストが失敗します。クラスの最後にメソッドを足すので、ここではファイル全体を書き直します。

<!-- replay: set practice/chapter01/intellectual_property.py -->
```python
from dataclasses import dataclass

INDUSTRIAL_PROPERTY_RIGHTS = ("特許権", "実用新案権", "意匠権", "商標権")


def is_industrial_property(kind: str) -> bool:
    if kind in INDUSTRIAL_PROPERTY_RIGHTS:
        return True
    if kind == "著作権":
        return False
    raise ValueError(f"この連載で扱わない権利: {kind}")


def protection_purpose(kind: str) -> str:
    if is_industrial_property(kind):
        return "産業の発達"
    return "文化の発展"


@dataclass
class IntellectualProperty:
    """知的財産権"""

    name: str
    kind: str
    holder: str

    def is_industrial_property(self) -> bool:
        return is_industrial_property(self.kind)

    def purpose(self) -> str:
        return protection_purpose(self.kind)

    def arises_by(self) -> str:
        if self.is_industrial_property():
            return "登録"
        return "創作"
```

<!-- replay: run -->
```text
10 passed
```

### Refactor: 完成した実装

テストがすべて通ったら、読みやすく整えます。ここでは、定数に何の組かを説明するコメントを、2 つの関数に何を返すかを説明する docstring を足します。`#` から行の終わりまでは、**コメント**（プログラムとしては実行されない、人のためのメモ）です。完成した `intellectual_property.py` です。

<!-- replay: set practice/chapter01/intellectual_property.py -->
```python
from dataclasses import dataclass

# 産業財産権（産業の発達を目的とし、特許庁への登録で生まれる 4 つの権利）
INDUSTRIAL_PROPERTY_RIGHTS = ("特許権", "実用新案権", "意匠権", "商標権")


def is_industrial_property(kind: str) -> bool:
    """権利の種類が、産業財産権かどうかを返す。著作権なら False。"""
    if kind in INDUSTRIAL_PROPERTY_RIGHTS:
        return True
    if kind == "著作権":
        return False
    raise ValueError(f"この連載で扱わない権利: {kind}")


def protection_purpose(kind: str) -> str:
    """権利を保護する目的を返す。産業財産権は産業の発達、著作権は文化の発展。"""
    if is_industrial_property(kind):
        return "産業の発達"
    return "文化の発展"


@dataclass
class IntellectualProperty:
    """知的財産権"""

    name: str
    kind: str
    holder: str

    def is_industrial_property(self) -> bool:
        return is_industrial_property(self.kind)

    def purpose(self) -> str:
        return protection_purpose(self.kind)

    def arises_by(self) -> str:
        if self.is_industrial_property():
            return "登録"
        return "創作"
```

テストを実行して、件数が変わらないことを確かめます。

<!-- replay: run -->
```text
10 passed
```

**テストが通っているから、安心して書き換えられます。**

完成形のテスト `test/chapter01/test_intellectual_property.py` は、`lib.` から読み込むほかは、自分で書いたものと同じです。章全体のテストは次のとおりです。

```bash
uv run pytest test/chapter01
```

```text
10 passed
```

### 予想の答え合わせ

予想した答えを、プログラムで確かめます。まず、図です。次のクラス図は、完成した `IntellectualProperty` クラスから、**プログラムで生成した** ものです（生成の仕組みは、この連載の検査ツール `article_tools.render_diagrams` にあります）。手で描いた図と見比べてください。

<!-- diagram: ch01-intellectual-property -->
```plantuml
@startuml
title 知的財産権（第 1 章）
hide empty members
class "IntellectualProperty「知的財産権」" as IntellectualProperty {
  + name: str
  + kind: str
  + holder: str
  + is_industrial_property(): bool
  + purpose(): str
  + arises_by(): str
}
@enduml
```

見比べる観点です。

- **属性と操作を、別の段に分けたか**: 名前・種類・権利者は「持っている値」なので属性、産業財産権かどうか・目的・生まれるきっかけは「種類から決まること」なので操作です。目的を属性にすると、種類を `"著作権"` にしたのに目的が `"産業の発達"` のまま、という食い違いが起こりえます
- **操作に、種類を引数として書いていないか**: 操作 `purpose()` の括弧の中は空です。種類は、そのインスタンス自身が持っているからです（コードの `self`）
- **型を書いたか**: 産業財産権かどうかは真偽値（`bool`）、目的と生まれるきっかけは文字列（`str`）です

次に、問いの答えです。次の内容を `practice/chapter01/answer.py` に保存して、`uv run python -m practice.chapter01.answer` で実行します（自分の実装を使うときは、`lib.` を `practice.` にします）。

```python
from lib.chapter01.intellectual_property import IntellectualProperty

umbrella = IntellectualProperty(name="畳める傘", kind="特許権", holder="架空技研")
logo = IntellectualProperty(name="ロゴ", kind="商標権", holder="架空技研")
manual = IntellectualProperty(name="取扱説明書", kind="著作権", holder="架空技研")
print(umbrella.name, umbrella.is_industrial_property(), umbrella.purpose(), umbrella.arises_by())
print(logo.name, logo.is_industrial_property(), logo.purpose(), logo.arises_by())
print(manual.name, manual.is_industrial_property(), manual.purpose(), manual.arises_by())
```

```text
畳める傘 True 産業の発達 登録
ロゴ True 産業の発達 登録
取扱説明書 False 文化の発展 創作
```

- 1 つ目の問い: 産業財産権は、畳める傘（特許権）とロゴ（商標権）です。取扱説明書（著作権）は入りません
- 2 つ目の問い: 畳める傘とロゴは産業の発達、取扱説明書は文化の発展のために守られています
- 3 つ目の問い: 畳める傘とロゴは、特許庁に登録されて初めて権利になります。取扱説明書の著作権は、書き上げた時に生まれ、手続きは要りません
- 4 つ目の問い: `is_industrial_property("営業秘密")` は、`ValueError` で「この連載で扱わない権利: 営業秘密」と知らせます。テスト `test_この連載で扱わない権利の名前はエラーになる` が、そのことを確かめています。営業秘密は、第 7 章で、権利とは別の形でモデルにします

## 1.6 規則で言うと

1. **用語は、名前の付いた関数かクラスにする。** 法律の用語 1 つを、コードの名前 1 つにする
2. **先にテストを書く。** 法律の分け方（何が産業財産権か）を、そのままテストの文にする
3. **知らない入力は、黙って通さない。** 分類できない値は、エラーで知らせる
4. **持つ値は属性、決まることは操作にする。** 種類から決まる目的を、属性として二重に持たない

| 混同しやすい点 | 違い |
| :--- | :--- |
| 知的財産権と産業財産権 | 知的財産権は全体の呼び名です。産業財産権は、そのうち特許権・実用新案権・意匠権・商標権の 4 つです。クラス図では、汎化の矢印の上と下の関係です |
| 産業財産権と著作権 | 目的が違います（産業の発達と文化の発展）。生まれるきっかけも違います（登録と創作）。モデルでは、同じ種類の値から、操作の答えが分かれます |
| 権利と権利者 | 権利（畳める傘の特許権）と、それを持つ人（架空技研）は別のものです。この章では、権利者を名前の文字列で持ちます。1 つの権利を何社かで持つ場合（共有）は、第 6 章で扱います |
| クラスとインスタンス | クラスは「知的財産権とは何を持ち、何を答えられるか」という型紙です。インスタンスは、型紙から作った具体的な 1 つの権利（畳める傘の特許権）です |

**このモデルが成り立たない場面**: この章の `IntellectualProperty` は、権利の種類を文字列で持つだけです。そのため、`"特許"` のように書き間違えるとエラーになります（第 3 章で列挙型にして防ぎます）。また、出願しただけでまだ登録されていない発明と、登録された特許権を区別できません（第 5 章）。権利がいつまで続くかも分かりません（第 2 章）。この連載のモデルは学習用です。実際の権利の有無や範囲は、特許庁や専門家に確かめてください。

## 1.7 練習問題

| 種類 | 問題 |
| :--- | :--- |
| 想起 | 本文を閉じて、`is_industrial_property`、`protection_purpose`、`IntellectualProperty` を自分で書いてください。その後、本文と見比べます |
| 生成 | 権利を定めた法律の名前（特許権なら「特許法」、著作権なら「著作権法」）を返す関数 `governing_law` を、テストから書いてください。知らない種類はエラーにします |
| 多様 | 架空技研の新しい傘の「デザイン」（意匠権）と、傘の広告に使う「イラスト」（著作権）について、産業財産権かどうか・目的・生まれるきっかけを、手で答えてから確かめてください |
| 図 | 法律の名前を答えられるように `IntellectualProperty` を広げたときの、クラス図を描いてください |

??? note "解答（先に自分で取り組んでから、開いてください）"

    **想起**: 本文の完成形と見比べます。次の 3 点を確かめてください。

    - 知らない種類の名前で、`ValueError` を出しているか
    - `protection_purpose` が、`is_industrial_property` を使っているか
    - `IntellectualProperty` のメソッドが、関数を呼んでいるか（同じ判定を 2 回書いていないか）

    **生成**: テストを先に書きます。

    ```python
    def test_特許権を定める法律は特許法() -> None:
        assert governing_law("特許権") == "特許法"


    def test_著作権を定める法律は著作権法() -> None:
        assert governing_law("著作権") == "著作権法"


    def test_法律の名前も知らない種類はエラーになる() -> None:
        with pytest.raises(ValueError):
            governing_law("営業秘密")
    ```

    実装の例です。産業財産権は、権利の名前の終わりの「権」を「法」に置き換えると、法律の名前になります（特許権 → 特許法）。著作権は「著作権法」なので、別に返します。知らない種類のエラーは、`is_industrial_property` に任せます。

    ```python
    def governing_law(kind: str) -> str:
        if is_industrial_property(kind):
            return kind.removesuffix("権") + "法"
        return "著作権法"
    ```

    `kind.removesuffix("権")` は、文字列の終わりの「権」を取り除きます。

    **多様**: デザインは意匠権なので、産業財産権で、目的は産業の発達、登録で生まれます。イラストは著作権なので、産業財産権ではなく、目的は文化の発展、創作した時に生まれます。

    ```python
    def test_多様の解答() -> None:
        design = IntellectualProperty(name="傘のデザイン", kind="意匠権", holder="架空技研")
        illustration = IntellectualProperty(name="広告のイラスト", kind="著作権", holder="架空技研")
        assert design.is_industrial_property()
        assert design.purpose() == "産業の発達"
        assert design.arises_by() == "登録"
        assert not illustration.is_industrial_property()
        assert illustration.arises_by() == "創作"
    ```

    **図**: 操作に `governing_law(): str` を足します。法律の名前は種類から決まるので、属性にはしません。

    <!-- diagram: manual -->
    ```plantuml
    @startuml
    hide empty members
    class "IntellectualProperty「知的財産権」" as IntellectualProperty {
      + name: str
      + kind: str
      + holder: str
      + is_industrial_property(): bool
      + purpose(): str
      + arises_by(): str
      + governing_law(): str
    }
    @enduml
    ```

## 1.8 振り返り

次の 3 つを、短くノートに書いてください。

- 予想した答えと図は、答え合わせと一致しましたか。違っていたら、何が原因でしたか
- 詰まった所はどこでしたか
- 身の回りの商品を 1 つ選んで、その中に、特許権・意匠権・商標権・著作権で守られていそうなものを探してみると、何が見えますか

## 1.9 まとめ

- 産業財産権かどうかと、保護の目的を、`is_industrial_property`、`protection_purpose` の 2 つの関数にした
- 知的財産権の値と操作を、`IntellectualProperty` クラスにまとめ、クラス図（クラス名・属性・操作の 3 段）で表した
- テストを先に書いて失敗を確かめ、最小の実装で通し、整える手順（Red → Green → Refactor）を体験した
- 図は、手で描いてから、プログラムで生成した図と見比べる

第 2 章では、値オブジェクトを学び、出願日や登録日から権利がいつまで続くか（存続期間と満了日）をモデルにします。
