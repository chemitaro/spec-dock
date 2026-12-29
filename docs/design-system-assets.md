# 説明資料の CSS と Marked を照合する

[document-design v1.1.1](https://github.com/chemitaro/document-design/tree/v1.1.1) の
`assets/design-system/` から `ds.css`、`vendor/marked.umd.js`（Marked 18.0.14）、
`vendor/marked.LICENSE.md` を、リポジトリ直下から `LICENSE` と `THIRD_PARTY_NOTICES.md` を
そのまま取り込む。配信版の JavaScript は照合にだけ使う。描画には引き続き SpecDock の
`ds.js`（1.0.0+specdock.2）、`code-block.js` と既存のひな形を使う。

## 固定した Git オブジェクトから再現する

SpecDock のルートで、`upstream` にタグを取得済みのローカルリポジトリを指定する。
次の手順はタグの行き先、配信物の SHA-256、生成元の5件と配布台帳を確認し、
新しい一時ディレクトリに5件を取り出す。作業中のファイルや導入先には書き込まない。

```sh
upstream=/path/to/document-design
python3 - "$upstream" <<'PY'
import hashlib, json, os, pathlib, subprocess, sys, tempfile

def git(*args):
    return subprocess.check_output(
        ["git", "--no-replace-objects", "-C", sys.argv[1], *args],
        env={**os.environ, "GIT_NO_LAZY_FETCH": "1"},
    )

commit = "53bd2e406f7ef425d24885220c82b28685818c2c"
if git("rev-parse", "refs/tags/v1.1.1^{commit}").decode().strip() != commit:
    raise SystemExit("unexpected v1.1.1 commit")
bundle = git("cat-file", "blob", commit + ":docs/v1.1.1/document-design.js")
if hashlib.sha256(bundle).hexdigest() != "dfc98512be4b356c44b5c4dc12bf581c38d760f011ec4673ee2a6b2bd9db6666":
    raise SystemExit("unexpected distribution")

assets = pathlib.Path("src/spec_dock/assets")
inventory = json.loads((assets / "static-inventory.json").read_bytes())
pins = {row["source"]: row["sha256"] for row in inventory["files"]}
files = {}
for name in ("LICENSE", "THIRD_PARTY_NOTICES.md", "ds.css", "vendor/marked.umd.js", "vendor/marked.LICENSE.md"):
    source = name if name in ("LICENSE", "THIRD_PARTY_NOTICES.md") else "assets/design-system/" + name
    raw = git("cat-file", "blob", commit + ":" + source)
    key = "spec_dock/design-system/" + name
    if hashlib.sha256(raw).hexdigest() != pins[key] or (assets / key).read_bytes() != raw:
        raise SystemExit("different bytes: " + name)
    files[name] = raw

out = pathlib.Path(tempfile.mkdtemp(prefix="design-system-"))
(out / "vendor").mkdir()
for name, raw in files.items():
    with (out / name).open("xb") as f:
        f.write(raw)
    (out / name).chmod(0o644)
print(out)
PY
```

## 版を更新するとき

1. 新しい数値タグ、コミット、配信物と5件の SHA-256 を独立に確認する。差分と許諾を確認してから
   `src/spec_dock/assets/spec_dock/design-system/` の該当ファイルを更新する。
2. `static-inventory.json` の変更行では直前の配布値だけを `known_old_sha256` に追加する。
   新規は旧値なし、0644、`init_only: false` とする。個別の手修正を登録しない。
3. `scope_render.py` の出所と、CSS・Marked の組ごとの許諾を照合する。現在は旧版が1組だけで、
   旧版には Marked の許諾、新版には3文書が要る。さらに版を増やす前に、複数の旧版同士を
   混ぜられないよう組ごとの判定を追加する。`--design-system inline` は出所と許諾を
   非実行の `template#ds-licenses` に入れ、不明な版や許諾の不一致では出力を止める。
4. `tests/unit/infra/test_explanation_design_system.py` の固定値を更新し、隔離した wheel から
   新規導入と旧版からの更新を試す。自家利用分はその wheel の CLI で対象を明示し、
   `installation update --dry-run` の全件を確認してから外部に退避して更新する。
   再度の dry-run で差分が消え、配布元と一致することを確認する。
