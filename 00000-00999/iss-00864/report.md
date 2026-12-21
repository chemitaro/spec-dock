---
種別: レポート（Issue）
ID: "iss-00864"
関連GitHub: ["#864"]
最終更新: "2026-12-21"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

- 原因：Dashboard が全応答に `Referrer-Policy: no-referrer` を付けていたため、WebKit（iPhone の Safari と Chrome）が回答の POST に `Origin: null` を付け、受け付けが 403 で断っていた。画面には「下書きをコピーして、単独の詳細を開き直してください。」が残った。PC の負荷とは関係ない。
- 修正：`same-origin` に変更し（PR #865）、0.9.23 として配布する。

## Verification

- 新しい試験は、直す前に Red、直した後に Green になった（WebKit 27.2 を含む 73 件）。`make lint` も通った。
- 2026-12-21：PR #865 をマージした（`5cae0bb76`、タグ `v0.9.23`）。この Mac に 0.9.23 を導入し、Dashboard は 01:05:44Z に 0.9.23 で再起動した。
- 本番のサーバーで確かめた：応答は `Referrer-Policy: same-origin`。WebKit 27.2 で本物の `answer()` を、Tailscale の URL と loopback の両方から、存在しない ID に送ると 404 になり、受け付けを通った。`Origin: null` と別のオリジンは 403 のまま。書き込みは起きなかった。

## Residual Risks / Follow-ups

- WebKit の試験は、Playwright と WebKit がある環境でだけ動く。CI では skip され、ヘッダーの試験が代わりに守る。
- 入力中の再読が1回失敗すると送信欄が止まる。また、クライアントの 30 秒の期限が、サーバーの最悪の待ち時間より短い。どちらも別件。
