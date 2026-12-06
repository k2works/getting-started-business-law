---
type: Article
title: "経営法務のためのプログラミング入門"
description: "知的財産権・会社法・契約などの法律を題材に、ドメインモデルとデータモデルを UML の図で設計し、テストを書きながら Python で実装する記事シリーズ。"
tags: [article,business-law-programming,python]
status: draft
generated: { by: claude-code, at: 2026-12-06T00:00:00Z }
---

# 経営法務のためのプログラミング入門

知的財産権・会社法・契約などの、企業経営に関わる法律を題材に、プログラミングとモデリングを学ぶ記事シリーズです。法律の用語と規則を、UML の図（クラス図・状態機械図・ER 図など）で **ドメインモデル** と **データモデル** に整理し、Python のクラスと SQLite のテーブルにして、テストで確かめます。

法律の条文は「この要件を満たせば、この効果が生じる」という形をしています。この連載では、要件を判定の関数に、手続きを状態の移り変わりに、期間を日付の計算にして、境界の値をテストで確かめます。

図は、先に自分の手で描き、プログラムから生成した図と見比べます。

章の進め方は、[この記事の読み方](how-to-read.md) を参照してください。

## 対象読者と前提

- 知的財産権・会社法・契約の基本を、手を動かして学びたい学生・社会人の方
- 業務アプリケーションの設計（ドメインモデル・データモデル・業務ルール）を、法律という明確な規則の題材で学びたい開発者の方
- プログラミングは未経験でかまいません。第 1 章で、環境の準備から説明します
- 経営法務の知識は要りません。必要な分は、章の中で説明します

この連載は学習用の教材です。個別の事案への法令の適用や、法律相談の代わりにはなりません。

## サンプルコード

サンプルコードは `apps/business-law-programming/python/` にあります。

| ディレクトリ | 中身 |
| :--- | :--- |
| `practice/chapterNN/` | **自分のコードを書く場所**（章ごとに、自分で作ります） |
| `lib/chapterNN/` | 各章の完成した実装（答え合わせ用） |
| `test/chapterNN/` | 各章の完成したテスト（答え合わせ用） |

## 連載全体のドメイン

連載全体で 1 つの架空の会社「架空技研」を扱い、知的財産権・株式会社の機関・設立と資金調達・契約・消費者保護と相続の 5 つのドメインを、1 社の見方として描きます。章が進むごとに、このモデルが育っていきます。次の図は、第 22 章で、各章の `import` の行と表の外部キーから描いた、連載全体のパッケージ図です。矢印は、後の部から前の部への依存です。

<!-- diagram: manual -->
```plantuml
@startuml
title 連載全体のドメイン（第 22 章）
package "知的財産権（第 1〜7 章）" as ip {
  class "RegisteredRight「登録された権利」" as RegisteredRight
  class "Patent「特許権」" as Patent
}
package "株式会社の機関（第 8〜11 章）" as organ {
  class "company「株式会社」" as company
  class "Violation「違反」" as Violation
}
package "設立・資金調達・事業再編（第 12〜16 章）" as finance {
  class "share_class「株式の種類」" as share_class
  class "group_company「グループの会社」" as group_company
}
package "契約（第 17〜19 章）" as contract {
  class "Contract「契約」" as Contract
  class "LimitationRule「期間の制限の規則」" as LimitationRule
}
package "消費者保護・倒産・相続（第 20〜22 章）" as consumer {
  class "ConsumerTransaction「消費者との取引」" as ConsumerTransaction
  class "Family「家族」" as Family
}
finance ..> organ : 外部キーと関数
contract ..> organ : 関数（違反・CSV の読み込み）
contract ..> ip : 関数（期間の満了の日）
consumer ..> contract : 関数（期間の規則）とスキーマ
consumer ..> organ : 関数（違反・CSV の読み込み）とスキーマ
consumer ..> finance : スキーマ（連載全体の表）
@enduml
```

## 章構成

全 22 章の 5 部構成で、すべて公開しています。

### 第 1 部: ドメインモデルの基礎と知的財産権

| 章 | 題材 | 主なモデリングの内容 |
| :--- | :--- | :--- |
| [第 1 章](01-preparation-and-class-diagram.md) | 知的財産権の全体像 | 環境の準備、pytest、クラス図の読み方 |
| [第 2 章](02-value-object-and-term.md) | 存続期間と満了日 | 値オブジェクト |
| [第 3 章](03-enum-and-collections.md) | 産業財産権の比較と争う制度 | 列挙型とコレクション |
| [第 4 章](04-ordered-guards.md) | 登録の要件 | 順序のある判定 |
| [第 5 章](05-state-machine.md) | 出願から権利の消滅まで | 状態機械と遷移表 |
| [第 6 章](06-entity-and-aggregate.md) | 権利と実施権・共有・職務発明 | エンティティと集約 |
| [第 7 章](07-specification.md) | 著作権と不正競争防止法 | 仕様の組み合わせ |

### 第 2 部: データモデルと株式会社の機関

| 章 | 題材 | 主なモデリングの内容 |
| :--- | :--- | :--- |
| [第 8 章](08-er-diagram-and-shareholders.md) | 株式会社と株主 | ER 図とテーブル |
| [第 9 章](09-repository-and-resolutions.md) | 株主総会の決議 | リポジトリと集計のクエリ |
| [第 10 章](10-constraints-and-organ-design.md) | 機関設計のルール | 制約と決定表 |
| [第 11 章](11-history-and-officers.md) | 役員の選任と任期 | 履歴と有効期間 |

### 第 3 部: 会社の設立・資金調達・事業再編

| 章 | 題材 | 主なモデリングの内容 |
| :--- | :--- | :--- |
| [第 12 章](12-incorporation-procedure.md) | 株式会社の設立 | 例外とアクティビティ図 |
| [第 13 章](13-share-classes-and-financing.md) | 種類株式・新株予約権・社債 | 多対多と関連クラス |
| [第 14 章](14-normalization-and-dividends.md) | 資本金・準備金・剰余金の配当 | 正規化と導出属性 |
| [第 15 章](15-strategy-and-reorganization.md) | 事業再編の手法 | 方針の差し替え |
| [第 16 章](16-self-reference-and-company-group.md) | 親会社と子会社、持分会社 | 自己参照の関連と再帰 |

### 第 4 部: 契約のモデル

| 章 | 題材 | 主なモデリングの内容 |
| :--- | :--- | :--- |
| [第 17 章](17-guarded-state-machine-and-contract.md) | 契約の成立・無効・取消し | 状態機械（イベントとガード） |
| [第 18 章](18-classification-axes-and-guarantee.md) | 典型契約と保証 | 分類の軸と関連の多重度 |
| [第 19 章](19-period-specification-and-limitation.md) | 消滅時効と期間 | 期間の仕様と境界値 |

### 第 5 部: 消費者保護・倒産・相続と総合

| 章 | 題材 | 主なモデリングの内容 |
| :--- | :--- | :--- |
| [第 20 章](20-rule-combination-and-consumer-protection.md) | 消費者保護とクーリング・オフ | 規則の組み合わせと違反の報告 |
| [第 21 章](21-self-reference-tree-and-inheritance.md) | 相続と倒産 | 自己参照の木と分数の配分 |
| [第 22 章](22-domain-and-data-model-roundtrip.md) | 連載全体のドメインと国際取引 | 総合（ドメインモデルとデータモデルの往復） |
