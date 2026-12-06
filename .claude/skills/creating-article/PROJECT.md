# creating-article — このプロジェクトの実構成

`SKILL.md` の汎用手順を、このリポジトリに当てはめた具体値。食い違うときは、こちらを正とする。

## 連載の一覧

| 連載 | 記事 | 実装 | 計画 |
| :--- | :--- | :--- | :--- |
| 経営法務のためのプログラミング入門 | `docs/article/business-law-programming/` | `apps/business-law-programming/python/` | `docs/article/business-law-programming/outline.md` |

## 配置

- 記事: `docs/article/{連載}/` — `outline.md`（計画。サイトに載せない）、`index.md`、`how-to-read.md`、`NN-*.md`
- 実装: `apps/{連載}/python/` — `lib/chapterNN/`、`test/chapterNN/`、`test/tools/`、`tools/`（図の登録 `diagram_registry.py`、抜粋 `article_code_excerpts.json`、記事の手順の再現 `replay_article.py`、解答の前に置く定義 `answer_preludes.json`）、`practice/`
- 共通の検査ツール: `apps/article-tools/`（`k2works/getting-started-business-management-theory` から複製。UML の図の生成 `render_diagrams` を含む。元は `k2works/getting-started-operation-managment` の検査ツール）
- 計画・報告の置き場: `docs/review/{連載}_review_{日付}.md`（索引 `docs/review/index.md`）、`docs/log.md`
- サイト: `mkdocs.yml` の nav、`docs/article/index.md` の行

## コマンド（連載の `apps/{連載}/python/` で実行）

| 目的 | コマンド |
| :--- | :--- |
| 環境 | `uv sync --locked` |
| 全部 | `uv run tox`（引数なし。`test`・`lint`・`type`・`articles` を順に実行する） |
| テスト + カバレッジ | `uv run tox -e test` |
| lint・型 | `uv run tox -e lint`、`uv run tox -e type` |
| 記事の検査 | `uv run tox -e articles`（`check_articles`・`check_predictions`・`render_diagrams --check`） |
| 図の生成 | `uv run python -m article_tools.render_diagrams`（記事の `<!-- diagram: 名前 -->` の図を、実装から作り直す） |
| 変異確認 | `uv run python -m article_tools.mutate lib/chapterNN/xxx.py`（生き残りがあっても終了コードは 0。出力を読む） |
| 記事の手順の再現 | `uv run python -m tools.replay_article ../../../docs/article/{連載}/[0-9][0-9]-*.md` |
| サイトのビルド | リポジトリ直下で `npm run docs:build`。Docker が停止していても成功で終わるので、`site/` の出力で確かめる |

## 章を足すときに触るファイル

1. `lib/chapterNN/`、`test/chapterNN/`（実装とテスト）
2. `tools/diagram_registry.py`（章の図の登録。名前は `chNN-...`）
3. 記事、`tools/article_code_excerpts.json`（途中段階のコード）、必要なら `tools/answer_preludes.json`
4. `index.md` の章の表と公開済みの章の範囲、`how-to-read.md`、`mkdocs.yml` の nav、`docs/article/index.md`

## 規約

- UML の図は PlantUML で書く。図の直前に目印を置く。`<!-- diagram: 名前 -->` は実装から生成する図（手で書き換えない。`render_diagrams` で作り直す）、`<!-- diagram: manual -->` は手で書く図（アクティビティ図、予想の白紙の枠、練習問題の解答の図など）
- 「予想する」で読者にモデルの図を手で描かせ、「予想の答え合わせ」で生成した図を見せて、見比べる観点を書く。**生成した図を「予想する」の節やそれより前に置かない**（`render_diagrams --check` が検査する）
- 登録できる図は 4 種類（`article_tools.render_diagrams`）。`er_diagram(接続, [表…])`（スキーマを読み込んだ SQLite から。表の用語は `CREATE TABLE 名前 (  -- 用語` のコメントに書く）、`class_diagram`（`Protocol` を明示して継承したクラスは実現の矢印になる。`boundary=("名前", [クラス…])` で集約の境界を描き、境界の中どうしの関連を `*--` にする。型引数を持つクラスは `History[T]` と書き、型引数を与えた型への関連には `History[Position]` を添える。図にあるクラスを返す導出属性は `/ 名前` の関連、クラスメソッドは `{static}`、呼び出せるものの型は `Callable[[A], B]` になる）、`object_diagram`（値の組み合わせ。同じインスタンスは 1 つの箱）、`state_diagram`（`{状態: {出来事: 次の状態}}` の遷移表から描く）。ほかに `decision_table(規則, [(条件名, 値の列)…], 結果名)` が、条件の全組み合わせで規則の関数を呼び、Markdown の表にする（目印 `<!-- diagram: 名前 -->` の直後に表を置く。PlantUML の salt はサイトで正しく描けなかったので使わない。予想の白紙の表も Markdown の表にする。真偽は はい／いいえ、列挙型は用語、集合は定義順に 、 でつなぎ、空は なし。第 10 章）。`er_diagram` は、外部キーがその表の唯一の主キーのとき 1 対 1（`o|`）で描く（第 10 章の会社と機関の設計）
- スキーマは章ごとの Python の定数（`SCHEMA` など）に書き、記事の照合の対象にする。共通データは `data/` の CSV に置き、`test/data/` で整合を確かめる（第 8 章から。株主・役員の ID、合計の議決権、有効期間の重なりなど、章をまたいで使う値を CSV を読み込んだ SQLite に対して確かめる）
- 履歴（有効期間）は「始まりを含み、終わりを含まない」にそろえる。表では `valid_from`・`valid_to`（`NULL` は続いている行）と、`valid_from <= :day AND (valid_to IS NULL OR :day < valid_to)` の条件にする（手本の連載の第 14 章。この連載では第 11 章の任期で使う）
- 章は 700 行以内にする。2 回目以降の同じ形（2 軸の分類・遷移の表）は、`practice/` の手順にせず、完成形を読む形にする。超えたら、途中の段階のコードと図を「学びが変わるところ」だけに絞る
- クラスの docstring の 1 行目は、法律の用語だけを書く（図の `IntellectualProperty「知的財産権」` になる）
- 記事の手順は、記事のコードブロックだけを `practice/` に書いて、各段階の出力を再現して確かめる。記事に `<!-- replay: ... -->` の目印を書く（`tools/replay_article.py`）
- 割り算がある関数は、割り切れない値と 0・1 の境界のテストを最初から入れる。割合（決議の 2/3、相続分など）は `Fraction` で比べ、「以上」と「を超える」を境界ちょうどのテストで区別する
- 分析のクエリは数・割合までを求め、名前の付いた区分にするのはドメインモデルの関数にする
- 値が組の列挙型は `__init__(self, label, …)` で属性に分ける。図には `label` が出る
- 「予想する」に答えを書かない。図でも答えを見せない
- モデルの実装（`lib/`）は標準ライブラリだけを使う。Jupyter Notebook は原則使わない（候補は第 9・14 章だけ。使うときは、その Bolt で承認を得て、手本の連載の仕組みを複製する）
- 題材の整理に使う参照資料（`経営法務 マインドマップ.md`。市販講座のテキストを要約したマインドマップ。手元に置くなら `docs/article/経営法務*.md`）は、Git にもサイトにも載せず、記事からリンクしない。一言まとめ・覚え方・重要度の印・出題の割合も持ち込まない。法令の数値はマインドマップから写さず、条文で確かめる
- 特定の資格試験を前提にした表現を、記事に入れない
- 分類できない入力は、黙って `False` を返さずエラーにする。真偽を返す関数のテストは `is False` / `is True` で書く（`assert not` は `None` を返す変異を倒せない。第 1 章）
- 制度（法令）の記述は一次情報で確認し、確認日を記事に書き、出典を outline の「判断の記録」に残す。記事には条文の番号を書く。確認できない用語の定義は「この記事の定義」と書く。クラウドの作業環境からは e-Gov・特許庁などのサイトにシェルで接続できない（プロキシが拒否する）。WebFetch で、衆議院の制定法律のページ（`shugiin.go.jp`）や特許庁のページを読んで確かめる（第 1 章）。ただし衆議院のページは制定時の条文なので、改正のある条文は所管の役所の資料と照らす
- 規則の組み合わせ（法令の上限など）は、規則ごとに違反の一覧（`list[Violation]`）を返す関数をつなげ、例外は判定できない入力だけにする。規則の数値は既定値つきの引数・定数にし、境目のちょうどと 1 つ上をテストする
- 作業ブランチでコミットし、プルリクエストで `main` に反映する。`main` への反映はサイトのデプロイが動き、デプロイは検査（`python-ci.yml`・`article-docs.yml`）の成功を待つ
- コミット: Conventional Commits（日本語）。`feat(business-law-programming)`・`docs(article)`・`ci(python)` を分ける
- CI: `.github/workflows/python-ci.yml`（連載の matrix と `article-tools`）、`article-docs.yml`。連載を足すときは `paths` と matrix に足す
- 変異確認（`mutate`）の後は、`find . -name __pycache__ -not -path './.venv/*' -not -path './.tox/*' -not -path './.agents/*' -exec rm -rf {} +` で古いバイトコードを消す（`.agents/` には追跡しているバイトコードがある）。残ると、変異を戻した後もテストが失敗することがある（第 2 部の前、Bolt 2）
- 第 2 章からの記事の手順（`practice/` の再現）は、Red → Green を 2〜3 回にし、完成形のテストの残り（境界・エラーの追加の確かめ）は「完成形のテストには、ここまでの N 件に加えて…」と書いて `test/` を読ませる。章が 700 行を超えるときは、最後の Green をファイル全体の書き直しではなく末尾への追加（`replay: add`）にする
- 「予想の答え合わせ」のスクリプトに関数を書くときは、`article_code_excerpts.json` に登録する（スクリプトも照合の対象になる）
- `article-tools` の変異確認は `mutate` が連載のディレクトリ向けなので、ツールの変更は、深さ 3 以上の一時ディレクトリに複製して、演算子・条件を手で変えて確かめる
- 記事に載せる完成形のコード（クラス・関数・定数）は、手で写さず、`lib/` の該当する定義を `ast` で取り出して記事のひな形に差し込むと、照合（`check_articles`）の食い違いを避けられる。ひな形と差し込みのスクリプトはスクラッチパッドに置き、リポジトリに入れない（第 2 部、Bolt 3）
- 型の別名（`S = IncorporationState` など）を章のモジュールに置くときは、`_S` のように非公開の名前にする。公開の名前は章をまたいで重ならないこと（`test/tools/test_lib_names.py`）を検査している（第 3 部、Bolt 4）
- 記事の本文に `def` を含むコード例を書くときは、その定義が `lib/`・`test/` にそのまま無ければならない（`check_articles`）。説明のための仮の例は、コードではなく文章か表で書く（第 3 部、Bolt 4）
- 金額の比率は `Decimal` に小数（`0.25`）を掛けず、整数で割る（`capital / 4`）。掛けると表示の桁（`5000000.00`）が変わり、記事の出力が読みにくくなる（第 3 部、Bolt 4）
- 記事のひな形にコードを `ast` で差し込むとき、モジュールの直下の `for` 文などの代入・定義でない文は取り出せないので、ひな形に手で写し、照合（`check_articles`）で食い違いがないことを確かめる。記事の 1 回目の Red/Green の件数は、そこで書いたテストの数を数え直す（第 4 部、Bolt 5）
- テストの関数名に `・`（中黒）を使うと Python の識別子として不正になる（`SyntaxError`）。「クーリング・オフ」などは `クーリングオフ` と書く。文字列や記事の本文では `・` を使ってよい（第 5 部、Bolt 6）
- 条文を確かめられたものと確かめられていないものが混ざるときは、記事に「民法の条文で確かめました（以下同じ）」とまとめて書かず、確かめた条文の番号を挙げ、残りは執筆計画の判断に「未確認」として残す（第 5 部、Bolt 6）
- 章が 700 行を超えたら、まず「説明だけの生成図（クラス図）」「実装とテストにある補助の関数のコード（表から値オブジェクトを組み立てる関数など）」を記事から外し、`lib/` のファイル名を示す。生成の図や決定表は、規則の節に置けば、手で書いた表と重複しない（第 5 部、Bolt 6）
- 決定表の目印（`<!-- diagram: 名前 -->`）を置いただけで表を続けないと、以前の `render_diagrams` は表を入れず、検査も通していた。今は中身のない目印を埋め、`--check` で報告する。章の行数も `check_articles` が調べる（全体レビュー、Bolt 7）
- 手で描くパッケージ図は、依存の根拠を `grep -n "^from lib" lib/chapter*/*.py` の結果と突き合わせる。全体を集める関数（`connect_all`）は、すべてのドメインに依存する（全体レビュー、Bolt 7）
- 表の多い全体の ER 図は、`er_diagram(..., show_columns=False)` で表の名前と関連だけにする。列は各章の ER 図に任せる（全体レビュー、Bolt 7）
- 出来事が 2 つ以上ある期間の計算（承認と催告など）は、日付の順に適用し、出来事の順を入れ替えたテストを書く（全体レビュー、Bolt 7）
