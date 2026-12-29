# Explanation Guide

説明資料（`explanation.html`）は、CUE の Scope の要件・設計・計画を、人に説明する HTML です。中に Markdown を1本書けば、SpecDock が配るデザインシステムが資料として描きます。CUE の書き方は [CUE Authoring Guide](cue.md) にあります。

## 置き場と名前

- 各 Scope の直下の `explanation.html` の1つです。`scope create` と `scope import github` が、雛形から置きます。名前を変えません（ダッシュボードは、この名前で見分けます）。
- 雛形の元は `spec-dock/design-system/explanation-skeleton.html` です。消してしまったら、これを写して書き直します。

## 薄い形

説明資料は、デザインシステムを内蔵せず、共有のファイルを読む薄い HTML です。形の検査は、次の3つを確かめます。

1. `<script type="text/markdown" id="ds-source">` がちょうど1つあり、中の Markdown の先頭の前付け（`---` で囲む）に `title` がある。
2. `<link rel="stylesheet" href="../../../design-system/ds.css">` と `<script src="../../../design-system/ds.js"></script>` の2つの読み込みがある。
3. 書き換えた後は、雛形の印 `<!-- spec-dock:explanation-skeleton -->` が残っていない。

- 書き換えるのは `ds-source` の中の Markdown だけです。ほかの行は雛形のままにします。`<head>` の `<title>説明資料</title>` も残してかまいません。描くときに、前付けの `title` がページの題名になります。
- 書き終えたら、印の行と、その次にある案内のコメント（`<!-- 雛形から書き換えたら…` の行）を、2つとも消します。片方でも残ると、下の「原稿と図の検査」で誤りになります。
- 相対の道筋 `../../../design-system/` は、`spec-dock/initiatives/<区切り>/<ID>/` からも、カタログ（`spec-dock/.canonical/<区切り>/<ID>/`）からも、`spec-dock/design-system/` に届きます。Scope のファイルにデザインシステムを写しません。
- 前付けには、`title` のほか、`lead`（1〜2文の要約）、`category`、`audience`、`status` を書けます。

## CUE との関係

- 正本は CUE の3つのファイルです。説明資料は、それを人に説明する側です。
- 人との議論が先に立つときは、説明資料が下書きとして先に進んでかまいません。CUE を書いた後は、CUE に合わせて説明資料を直します。
- 説明資料に書いた判断は、CUE（または ADR）に書き写すまで正本になりません。

## 書く内容

- SpecDock は形と仕組みだけを決め、内容は決めません。読み手（初めて読む人）に合わせ、背景、仕組み、失敗したときの動き、確かめ方のうち、伝えたい点を選びます。
- 抽象的な Initiative（バグ修正の集まりなど）や小さな Issue なら、短い説明でかまいません。Epic は、必ず雛形から書き換えます。
- 雛形の `:::summary` などの囲みは、デザインシステムの部品です。使わなくてもかまいません。

## 検査

資料を書き終えたら、見るところの違う次の2つの検査を、1回ずつ行います。

### 原稿と図の検査

[document-design](https://github.com/chemitaro/document-design/tree/v1.2.0) の `check` に、書き終えた `explanation.html` をそのまま渡します。中の Markdown と PlantUML の図を、まとめて調べます。その Scope のディレクトリで実行します。

```sh
# 道具の準備（最初だけ。資料は検査しません）
pkg='github:chemitaro/document-design#b6f65956243699567544c2afa69fa801d23f62e9'
npm_config_ignore_scripts=true npx --package="$pkg" -c 'command -v document-design'

# 資料の検査
npx --offline "$pkg" check explanation.html
```

`pkg` は v1.2.0 を指します。準備が済めば、検査は通信せずに、npm のキャッシュにある同じ版を使います。シェルを変えたら、`pkg` の行をもう一度実行します。キャッシュがなくて npm のエラーが出たときは、資料の検査は始まっていないので、準備からやり直します。

| 終了値 | 意味 | 次にすること |
|---|---|---|
| 0 | 誤りがない。`OK` と出る | この検査は終わりです |
| 1 | 原稿か HTML に誤りがある。行、原因、直し方が出る | 示された行を直して、もう一度検査します。`原稿` の行番号は、雛形の書式なら、`ds-source` の開始タグの次の行（前付けの最初の `---`）が1行目です |
| 2 | 使い方の誤り、ファイルを読めない、実行環境の異常。合否は出ていない | メッセージに従って、指定や環境を直します |

Node.js 24.2 以上、npm の npx、Git が要ります。準備のときだけ、GitHub と npm につなぎます。

### 形の検査

`spec-dock scope check <ID>` と、CUE の Scope の `spec-dock work finish` が、CUE と一緒に説明資料の形を検査します。`work finish` で作業を終えるなら、形の検査のためだけに `scope check` を先に行う必要はありません。既定のブランチの CI では検査しません。

| コード | Epic | Initiative、Issue |
|---|---|---|
| `EXPLANATION_MISSING`（`explanation.html` がない） | 誤り | 警告 |
| `EXPLANATION_SKELETON`（印が残っていて、雛形のまま） | 誤り | 警告 |
| `EXPLANATION_INVALID`（上の1か2を満たさない、UTF-8 で読めない） | 誤り | 誤り |

警告は `work finish` を止めません。誤りは止めます。

## 図とコード

- 図は、コードの囲み ```` ```plantuml ```` に PlantUML を書きます。コードの囲みには言語の名前を書くと、色が付きます。
- 図の部品（`@plantuml/core`、highlight.js）は、ページの `<meta name="ds-vendor-base" content="<URL>">` が示す手元の場所を先に試し、なければ CDN から読みます。手元の場所は、ページと同じ配信元の URL だけを使います。ファイルを単独で開いたときは CDN から読むので、インターネットがないと、本文は描けても図は描けません（図の位置に理由が出ます）。ダッシュボードでは、サーバーが手元から配る同梱の部品だけを使い、CDN からは読みません。

## ブラウザーでの確かめ

- ブラウザーでの描画の確かめは、デザインシステムの共通の部品を変えたときと、新しい拡張を加えたときだけ行います。本文、図、スマートフォンの幅（390px）で横にはみ出さないことを見ます。
- SpecDock の提供側のリポジトリには、ネットワークを止めて確かめる道具（`tests/browser/explanation-check.mjs`）があります。

## scope render との違い

`spec-dock scope render <ID>` は、CUE の3つのファイルから、要件・設計・計画のページをその場で描きます（何も書きません）。説明資料は人が書く説明で、描画のページは CUE をそのまま見せるものです。両方とも同じデザインシステムを使います。
