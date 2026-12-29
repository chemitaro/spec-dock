# 説明資料のデザインシステムを照合・更新する

説明資料の描画と原稿の検査には、[document-design v1.2.0](https://github.com/chemitaro/document-design/tree/v1.2.0) を使う。
SpecDock が加えるのは、起動と接続の処理だけにする。配布するファイルは
`src/spec_dock/assets/spec_dock/design-system/` にある。

| ファイル | 由来 |
|---|---|
| `ds.css`、`vendor/marked.umd.js`（Marked 18.0.14）、`vendor/marked.LICENSE.md` | 公開タグの `assets/design-system/` にある同名のファイルを、そのまま使う |
| `LICENSE`、`THIRD_PARTY_NOTICES.md` | 公開タグの直下のファイルを、そのまま使う |
| `ds.js` | 公開タグの本体の後ろに、`scripts/design-system-host.js` をつなげて生成する |
| `code-block.js`、`explanation-skeleton.html` | SpecDock で管理する |

`ds.js` の本体は、公開タグの `assembleRuntime(source, { manual: true })` の出力で、内容は変えない。
生成した `ds.js` は直接編集せず、SpecDock 側の処理は `scripts/design-system-host.js` で直す。

## 照合して再現する

Node.js 24.2 以上と、タグ `v1.2.0` を取得済みの document-design のローカルリポジトリを用意する。
SpecDock のルートで実行する。

```sh
# 配布中のファイルが、公開タグと接続の処理から作ったものと一致するかを確かめる
node scripts/build-design-system.mjs /path/to/document-design

# 公開タグの本体と5件を照合してから、まだないファイルに ds.js を生成する（配布中の ds.js とは比べない）
node scripts/build-design-system.mjs /path/to/document-design --output /path/to/new/ds.js
```

公開タグの参照先は `b6f65956243699567544c2afa69fa801d23f62e9`、`ds.js` の本体の SHA-256 は
`4faf1e664076ff34f426adee7f07b2318f416164325b7fc704199ec35aa9ad33` に固定している。
一致しないときは、固定値のほうを合わせず、指定したリポジトリとタグを確かめる。

## SpecDock 側の接続

`scripts/design-system-host.js` は、次の処理だけを受け持つ。描画、原稿の検査、図の検査は加えない。

- `ds.js` と同じ場所、またはページに埋め込まれた Marked と `code-block.js` を使い、準備ができたら1度だけ起動する。
- 原稿の保護の形式を選ぶ。従来の薄い HTML は `specdock`、`<meta name="ds-source-format" content="v1">` のある
  HTML は `v1` として読む。現在の部品を使う `scope render` とダッシュボードの生成文書には、この `meta` が付く。
  旧版の部品を使う出力と、雛形と同じ相対パスの組は従来の形式を保つ。
- コードの表示とコピーを `code-block.js` に任せる。
- 図と色分けの部品の取得元を決める。ダッシュボードは `/vendor/` だけを使う。ほかの HTTP(S) のページは、
  `ds-vendor-base` が同じ配信元を指すときだけそこを先に試し、使えなければ CDN から読む。`file:` のページは、
  `--design-system inline` で作ったものも含めて CDN から読む。
- 起動できないときに、理由と原稿を表示する。

## 版を更新するとき

1. 新しい数値タグの参照先、本体と5件の SHA-256、許諾の差分を確かめる。可変の `v1` は固定に使わない。
2. `scripts/build-design-system.mjs` の固定値と、変わったファイルを更新する。`--output` で生成した
   `ds.js` を確かめてから配布用の `ds.js` に置き換える。
3. `static-inventory.json` の変更した行で、直前の配布値だけを `known_old_sha256` に加える。
   個別に手直しされたファイルの値は加えない。新しい SHA-256 を記録したら、
   `--output` を付けない照合で配布用の `ds.js` と台帳を確かめる。
4. `scope_render.py` の出所と許諾を合わせる。`--design-system inline` は、出所と許諾を実行されない
   `template#ds-licenses` に収める。版が分からないファイルや
   許諾の不一致があると出力を止める。旧版の組が増えるときは、違う版どうしが混ざらないように判定も直す。
5. `tests/unit/infra/test_explanation_design_system.py` の固定値を直し、隔離した wheel で新規導入と
   旧版からの更新を試す。更新先では `installation update --dry-run` の全件を確かめ、
   `--backup-dir` で退避してから更新する。もう一度 `--dry-run` を行い、差分がないことを確かめる。

共通の部品を変えたときは、ブラウザーでの描画も確かめる
（[Explanation Guide](../src/spec_dock/assets/spec_dock/docs/authoring/explanation.md#ブラウザーでの確かめ)）。

## 前の版に戻すとき

- このリポジトリでは、更新したコミットを取り消すコミットを作る。`ds.js`、台帳、許諾の表示、試験を一緒に戻し、
  一部のファイルだけを戻さない。
- 更新先では、戻す前に、更新したファイルが配布した内容のままかを確かめる。更新の後に手直しされたファイルは
  上書きせず、先に差分を残す。
- 更新で書き換えたファイルは、退避したものを元の場所に戻す。更新で新しく作られたファイルは退避に含まれないので、
  配布した内容のままだと確かめたものだけを取り除く。
- 最後に、前の版の SpecDock で `installation update --dry-run` を行い、差分がないことを確かめる。
  新しいファイルが残ったままでは、前の版の SpecDock で上書きして戻すことはできない。
