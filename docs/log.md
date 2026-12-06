# Docs Update Log

## 2026-12-06
* **Update**: 「経営法務のためのプログラミング入門」の[全体レビュー](/review/business-law-programming_review_2026-12-06.md)で後回しにした指摘のうち、コード 5 件（責任の上限・任期のうるう年・準備金の端数・名簿にない賛成者・保証の整合テスト）と記事 6 件（ドメインと表の違い・集約の約束・値オブジェクト・[読み方](/article/business-law-programming/how-to-read.md)の手順の言葉・[索引](/article/business-law-programming/index.md)の見出し・テスト名）を修正。特定商取引法・消費者契約法・製造物責任法・独占禁止法・民法・会社法の未確認の条文の多くを照合（claude-code/claude-opus-5-5）
* **Review**: 「経営法務のためのプログラミング入門」の[全体レビュー](/review/business-law-programming_review_2026-12-06.md)を作成し、高・中の指摘を修正（決定表の空の目印と章の行数を検査に追加、時効の猶予中の承認、子会社の検索の循環、第 1 章の短縮、第 22 章と[索引](/article/business-law-programming/index.md)のパッケージ図、[読み方](/article/business-law-programming/how-to-read.md)の章の構成）。民法の未確認の条文の一部を照合（claude-code/claude-opus-5-5）
* **Creation**: 「経営法務のためのプログラミング入門」の[第 20 章](/article/business-law-programming/20-rule-combination-and-consumer-protection.md)〜[第 22 章](/article/business-law-programming/22-domain-and-data-model-roundtrip.md)（第 5 部: 消費者保護・相続と倒産・国際取引と連載全体のドメイン）を作成し、索引・読み方・ナビゲーションを更新（claude-code/claude-opus-5-5）
* **Creation**: 「経営法務のためのプログラミング入門」の[第 17 章](/article/business-law-programming/17-guarded-state-machine-and-contract.md)〜[第 19 章](/article/business-law-programming/19-period-specification-and-limitation.md)（第 4 部: 契約の成立から解除まで・典型契約と保証・消滅時効）を作成し、索引・ナビゲーションを更新（claude-code/claude-opus-5-5）
* **Creation**: 「経営法務のためのプログラミング入門」の[第 12 章](/article/business-law-programming/12-incorporation-procedure.md)〜[第 16 章](/article/business-law-programming/16-self-reference-and-company-group.md)（第 3 部: 設立の手続き・種類株式と資金調達・分配可能額・事業再編・企業グループと持分会社）を作成し、索引・読み方・ナビゲーションを更新（claude-code/claude-opus-5-5）
* **Update**: 「経営法務のためのプログラミング入門」の[第 10 章](/article/business-law-programming/10-constraints-and-organ-design.md)の決定表を、PlantUML の salt から Markdown の表に変更（claude-code/claude-opus-5-5）

## 2026-12-05
* **Creation**: 「経営法務のためのプログラミング入門」の[第 8 章](/article/business-law-programming/08-er-diagram-and-shareholders.md)〜[第 11 章](/article/business-law-programming/11-history-and-officers.md)（第 2 部: 株主名簿・株主総会の決議・機関設計・役員の任期）を作成し、索引・読み方・ナビゲーションを更新（claude-code/claude-opus-5-5）
* **Creation**: 「経営法務のためのプログラミング入門」の[第 2 章](/article/business-law-programming/02-value-object-and-term.md)〜[第 7 章](/article/business-law-programming/07-specification.md)（第 1 部: 存続期間・権利の比較・登録の要件・出願の手続き・実施権と共有・著作権と不正競争）を作成し、索引・読み方・ナビゲーションを更新（claude-code/claude-opus-5-5）
* **Creation**: 「経営法務のためのプログラミング入門」の[索引](/article/business-law-programming/index.md)・[読み方](/article/business-law-programming/how-to-read.md)・[第 1 章](/article/business-law-programming/01-preparation-and-class-diagram.md) を作成し、記事の一覧とナビゲーションに追加（claude-code/claude-opus-5-5）
* **Creation**: 「経営法務のためのプログラミング入門」の執筆計画（`article/business-law-programming/outline.md`。サイトには載せない）を作成。ドメインモデルとデータモデルを中心に、UML の図（PlantUML）で見せる全 22 章・5 部構成。元のマインドマップと執筆計画を `exclude_docs` と `.gitignore` で除外。続けて、利用者が用意した `経営法務 マインドマップ.md` の図の大枝・中枝の単位で、題材の割り当てを作り直した（claude-code/claude-opus-5-5）

## 2026-12-01
* **Update**: [テンプレートの README](/template/README.md) と [アプリケーション開発環境セットアップ手順書](/template/アプリケーション開発環境セットアップ手順書.md) の Node.js の前提バージョンを 26 に更新（claude-code/claude-sonnet-5-5）

## 2026-11-28
* **Creation**: [関数型プログラミングガイド（TypeScript 編）](/reference/関数型プログラミングガイド_TypeScript編.md) を作成（claude-code/claude-sonnet-5-5）
* **Update**: TypeScript 編の追加に合わせて、[リファレンス索引](/reference/index.md) と MkDocs のナビゲーションに登録し、[Kotlin 編](/reference/関数型プログラミングガイド_Kotlin編.md)・[Rust 編](/reference/関数型プログラミングガイド_Rust編.md)・[Scala 編](/reference/関数型プログラミングガイド_Scala編.md) の参考資料にリンクを追加。TypeScript 編の参考資料にあった、存在しないファイルへのリンクを削除（claude-code/claude-sonnet-5-5）

## 2026-10-03
* **Update**: プロジェクト別 7 カテゴリ（requirements/design/development/operation/adr/journal/review）のカテゴリ索引を「プロジェクト一覧」表の形式に変更し、ドキュメント一覧は `apply-docs-structure` のテンプレートから作る `<category>/<project>/index.md` に移動。[ジャーナル](/journal/index.md) の索引を新規作成し、[ドキュメント構成ガイド](/reference/ドキュメント構成ガイド.md) の追加手順を更新（claude-code/claude-opus-5-5）
* **Update**: MkDocs のナビゲーションをプロジェクト単位で折りたためるように変更（`navigation.sections` を外し、add-project が nav にプロジェクトのグループを追加）。[ドキュメント構成ガイド](/reference/ドキュメント構成ガイド.md) に nav の規約を追記（claude-code/claude-opus-5-5）

## 2026-09-26
* **Creation**: [BDD導入ガイド](/reference/BDD導入ガイド.md) を作成（claude-code/claude-opus-5）

## 2026-09-12
* **Verification**: [AI-DLC用語集](/reference/AI-DLC用語集.md) を human:kakimomokuri が検証
* **Verification**: [コーディングとテストガイド_AI-DLC版](/reference/コーディングとテストガイド_AI-DLC版.md) を human:kakimomokuri が検証
* **Verification**: [ユースケース作成ガイド_AI-DLC版](/reference/ユースケース作成ガイド_AI-DLC版.md) を human:kakimomokuri が検証
* **Verification**: [リリース・イテレーション計画ガイド_AI-DLC版](/reference/リリース・イテレーション計画ガイド_AI-DLC版.md) を human:kakimomokuri が検証
* **Verification**: [開発ガイド_AI-DLC版](/reference/開発ガイド_AI-DLC版.md) を human:kakimomokuri が検証
* **Verification**: [AI-DLC導入ガイド](/reference/AI-DLC導入ガイド.md) を human:kakimomokuri が検証
* **Creation**: [AI-DLC 用語集](/reference/AI-DLC用語集.md) を新規作成。論文・参照実装・本プロジェクトの AI-DLC 版ガイドの用語を 6 区分で定義し、XP・Scrum との対応表と参照先を追加。`CLAUDE.md` の参照表にも登録。
* **Creation**: [開発ガイド（AI-DLC 版）](/reference/開発ガイド_AI-DLC版.md) を新規作成。XP 版の開発ライフサイクル（分析・開発・運用・構築・配置）を AI-DLC の 3 フェーズで読み替え、各活動で AI が生成し人が検証するものを定義。AI-DLC 版ガイド 4 本と XP 版ガイドの対応表を追加。あわせて `CLAUDE.md` に AI-DLC を採用する旨と守るべき 6 原則を明記し、ペルソナの参照先を開発ガイド（AI-DLC 版）に変更。
* **Creation**: [コーディングとテストガイド（AI-DLC 版）](/reference/コーディングとテストガイド_AI-DLC版.md) を新規作成。XP 版の章構成を保ちながら、TDD の三原則を AI に守らせる Bolt 開発フロー、承認ゲートの密度選択、AI 向けのアプローチ指示、ステップ計画、Red/Green/Refactor 各フェーズの人の検証観点、AI 生成コード固有の品質観点、ソース束縛レビュー、テスト戦略の水準、ガードレール化、quick-cement としての技術的負債、開発スキルの読み替え表を定義。
* **Creation**: [ユースケース作成ガイド（AI-DLC 版）](/reference/ユースケース作成ガイド_AI-DLC版.md) を新規作成。XP 版の章構成を保ちながら、Mob Elaboration によるユースケース作成手順、12 ステップの AI と人の分担、トレーサビリティ項目を加えたテンプレート、セマンティクス密度、AI 生成ユースケースの検証観点、ブラウンフィールドのリバースエンジニアリング、プロンプトパターン、分析スキルの読み替え表を定義。
* **Creation**: [リリース・イテレーション計画ガイド（AI-DLC 版）](/reference/リリース・イテレーション計画ガイド_AI-DLC版.md) を新規作成。XP 版の章構成を保ちながら、Intent → Unit → Bolt の計画階層、承認駆動の Bolt 計画、エントロピー評価による見積もり、完了 Unit 数・ゲート通過数・リードタイムによる進捗管理、リスク台帳、Bolt 終了報告テンプレート、計画スキルの読み替え表を定義。
* **Update**: [AI-DLC 導入ガイド](/reference/AI-DLC導入ガイド.md) を一次情報（Method Definition Paper・aidlc-workflows ユーザーガイド）で精査し拡充。10 の基本原則、成果物定義（Intent・Unit・Bolt・Domain/Logical Design・Deployment Unit）、Inception の 6 成果物、グリーンフィールド／ブラウンフィールド実践例、付録 A のプロンプトパターン、参照実装の 5 フェーズ 33 ステージ・スコープ・エージェント・承認ゲート・監査ログ、33 ステージと Skills の対応表を追加。
* **Creation**: [AI-DLC 導入ガイド](/reference/AI-DLC導入ガイド.md) を新規作成。AI-DLC の概要・コア原則・3 フェーズ・ベストプラクティスを整理し、XP と Skills 体系への対応表と段階的な導入ステップを定義。

## 2026-08-26
* **Verification**: [ドキュメント構成ガイド](/reference/ドキュメント構成ガイド.md) を human:kakimomokuri が検証
* **Update**: ドキュメント構成ガイドを更新。docs/review を共通からプロジェクト別カテゴリに変更（プロジェクト別は 7 カテゴリに）。
* **Creation**: ドキュメント構成ガイドを新規作成。単一企業・統合戦略・複数プロジェクトのコンセプトと apps/ との対応規約を定義。

## 2026-08-25
* **Update**: リンク切れ 53 件を修正。`grokking-concurrency` のサンプルコード参照をインラインコード表記に統一、`functional-desgin-ppp/elixir` の目次 6〜10 章を実際の章構成に合わせて書き直し、[Codex CLI MCP アプリケーション開発フロー](/reference/CodexCLIMCPアプリケーション開発フロー.md) の関連ドキュメントを実在ガイドに付け替え、未執筆の付録は「未作成」と明記。`template/まずこれを読もうリスト.md` の 10 件はコピー先基準のパスのため据え置き。
* **Migration**: `docs/` を OKF v0.2 の知識バンドルに移行。601 件のコンセプト（Article 552 件・Reference 31 件・Template 18 件）に `type`・`title`・`description`・`tags`・`generated` を付与し、ルート `index.md` に `okf_version: "0.2"` を宣言。本文は変更していない。Wiki.js 由来のフロントマターは OKF 形式に併合した。
