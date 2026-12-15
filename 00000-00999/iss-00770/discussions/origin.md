# 起こり（2026-12-15）

iss-00761（依存の循環の検出と表示）の最終品質ゲートで、追加審査（GPT-6.3 Astra high）が、GitHub の全取得と手元の書き込み（または別の全取得）が同じ秒に重なったときの競合を P1 として繰り返し指摘した。回復1回でも収束せず、本人は「今の版でマージして、同時同期は後続で直してください」と決めた（iss-00761/discussions/owner-decision-01.md）。

## 再現された症状（iss-00761 の campaign の記録から）

- 取得中に反映した依存の追加で、全取得で得た別の依存が Issue ごとの全置換で消える（attempt 02 FQG-001）。
- 同じ秒に始まった2つの全取得と書き込みが重なり、後で保存した古い取得が書き込みを消す（attempt 02 FQG-003）。
- 外した依存が古い取得で戻る、別時点の取得の差を重ねて実在しない循環を作る、保存がない初回の取得が重なると古い構造が残る、新規の子の親側 sub_issues が欠ける（attempt 03 の003〜006。003〜005 は回復の修正 f96a0121a 上の観測で、その修正は revert した）。

## 前提

- `merge_refresh`（domain/canonical_structure.py）が Issue ごとに全置換するのは 761 以前から。0.9.17 にも同じ種類の競合がある。
- 同期で入った循環は 761 の全体の診断で検査時にエラーになる。
- 詳細の資料：`artifacts/iss-00761-gate/`（iss-00761 の worktree の `.workbench/final-quality-gate/iss-00761/` から写した。attempts/02・03 の review-secondary.json、escalation/ の dossier.md・external-analysis.md・claude/answer.md・gemini/answer.md）。

## 方向（統括の見立て、仕様で確かめる）

継ぎはぎではなく、変更の順序を確定できる記録（順序付きの変更記録など）と、関係（依存・親子）単位の差分の適用を仕様から設計する。順序を確定できないときは安全側に止める。保存形式の変更が要るなら移行を含める。
