---
種別: レポート（Issue）
ID: "iss-00696"
関連GitHub: ["#696"]
最終更新: "2026-11-30"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## レビュー記録

- 仕様レビュー（spec-reviewer opus / high、standard、sha256 で固定、開始のコミット 1e66fd7ab）：1回目 fail（P1 1：Orca の知らせで残す部品が増えても描き足す道がない。P2 3：moveItems の同期の step(0) で描く範囲が作り直される、まとめた線の要素の数の上限、PC の比べの手順。P3 4）→ 全部を直して 2回目 pass（P0〜P2 0、P3 1：paintOrca の始めの突き合わせで描き足した部品に class が付くよう paint() も行う。実装担当への解釈として渡す）。2026-11-30。
  - 合格の sha256：requirement.cue `0aded73c03b471481c5a38094160ee46812b0f409c1f3198121775e1c7fc6d82`、design.cue `155b1457c60a670818ad00b3a850e4cc5ed1b448e5256416d1beab285d7727fe`、plan.cue `7fd39802f076f5f6fe30bba43b57085ab35f70a577df59c7481180f320d19381`
  - 結果：worktree の `.workbench/spec-review/iss-00696/round-1.json`、`round-2.json`（と `.check.json`、`review-response.md`）

## Outcome

### S-01（impl-calc、codex gpt-6.2-sol / medium、2026-11-30、開始のコミット 1e66fd7ab）

Codex のサンドボックスが canonical に書けないので、実装担当の記録（worktree の `.workbench/implement/iss-00696/s01-record.md`）をタスク担当が写した。

- S-01（R-02、R-03、D-02、D-03 の HTML とまとめた線）を実装。ブランチ `iss-00696` のコミットは `173b42a8aa1dffe2e8bcea30642f7ca0063b1fc5`。描画範囲・倍率の段階・部品の選別と簡略 HTML を DOM なしで計算する `virtual.js` を追加。既存の `svg()` の描画順と線・矢じりの形を使う `svgMerged()` を追加。
- T-01・T-02 は Node を pytest から呼ぶ6ケース（level、window、rect、pick、html、svg）。各ケースで未実装による失敗を確認してから実装し、合格を確認。SVG は交差を含む既存 `svg()` の出力を読み、class ごとの d と順序を比較した。
- `uv run pytest tests/unit/presentation/ -k "allgraph or graph_router or graph_js or move"` は 289 passed、384 deselected（86.02 秒）。
- `make lint` 合格。ルーティング回帰 `uv run pytest -q tests/unit/infra/test_dashboard_allgraph_route.py` は 9 passed。wheel をビルドし、新しい JS がソースと同じバイト列で同梱されることを確認。
- 開始コミットで `make lint` 合格。`uv run pytest` は 3980 passed、7 skipped、215 failed、491 errors。失敗・エラー計706件はすべて Homebrew の Node の共有ライブラリ欠落に起因し、同じ開始コミットで Node v24.14.0 を指定した `uv run pytest --lf` は706件全件合格。合算 4686 passed、7 skipped。詳細は `start.md` とログを参照。

#### 逸脱と判断（S-01）

- 簡略 HTML は `graph/draw.js` の `pos` と、そのファイルが使う `graph/marks.js` の `esc` を再利用。正の面積を共有する矩形だけを交差とするため、幅や高さが 0 の矩形も交差から除く。
- `svg()` の差分を生じさせないよう、`svgMerged()` は既存の `RANK`・`pathD`・座標の丸めを再利用し、矢じりの短い式だけを同じ形で持つ。クラス順は rank 順の最初の出現順を保つ。
- canonical への書き込みはサンドボックスで拒否された。タスク担当の指示どおり、plan の S-01 status とこの記録の report への反映はタスク担当が行う。


## Verification

## Residual Risks / Follow-ups
