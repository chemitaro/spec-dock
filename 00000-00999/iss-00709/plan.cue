package spec

// 計画（Issue）。型 specdock/v1。

goal: "Scope の横の欄の「VS Code で開く」から、ホストではホストの VS Code、ほかの端末では Remote-SSH で、その Scope の worktree が開く。"

steps: {
	"S-01": {title: "設定の節 vscode を読み、一覧と config_problems に載せる（D-01、D-02）", realizes: ["R-05", "F-02"], status: "done", session: "impl_back", text: "完了：tests/unit/domain/test_vscode.py の設定の部分と tests/unit/application/test_dashboard_vscode.py の config_problems の部分が通る。検証：`uv run pytest tests/unit/domain/test_vscode.py tests/unit/application/test_dashboard_vscode.py`"}
	"S-02": {title: "接続元を渡し、判定と接続先を決めて server.vscode を返す（D-03、D-04）", realizes: ["R-03", "R-04", "F-01", "F-04"], status: "done", after: ["S-01"], session: "impl_back", text: "完了：判定と接続先の単体のテストと、DashboardHttp の `GET /api/v1/repositories` の peer ごとの返事のテストが通り、既存のダッシュボードのテストが通る。検証：`uv run pytest tests/unit/domain/test_vscode.py tests/unit/application/test_dashboard_vscode.py tests/unit/application tests/unit/infra -k dashboard`"}
	"S-03": {title: "参照文書に「VS Code で開く」の節を書く（D-08）", realizes: ["R-08"], status: "done", after: ["S-02"], session: "impl_back", text: "完了：文書のテストが通る。ここが区切りのコードレビュー（S-01〜S-03）。検証：`uv run pytest tests/unit/infra/test_dashboard_vscode_docs.py tests/unit/infra/test_dashboard_orca_docs.py`"}
	"S-04": {title: "URL を作る純粋な部品 vscode_logic.js を作る（D-05）", realizes: ["R-02", "R-03", "R-06", "F-01", "F-03", "F-05"], status: "done", after: ["S-03"], session: "impl_front", text: "完了：node のテストが通る。検証：`uv run pytest tests/unit/infra/test_dashboard_vscode_logic_js.py`"}
	"S-05": {title: "横の欄のボタン、ctx、リンクの横取りの除外を入れる（D-06、D-07）", realizes: ["R-01", "R-07"], status: "done", after: ["S-04"], session: "impl_front", text: "完了：偽の DOM のテストが通り、既存の横の欄と Orca のボタンのテストが通る。検証：`uv run pytest tests/unit/infra -k \"vscode or orca or panel\"`"}
	"S-06": {title: "実ブラウザーで確かめる（ホストの画面、ほかの端末の URL の形）", realizes: ["R-01", "R-02", "R-03", "R-07"], status: "done", after: ["S-05"], session: "impl_front", text: "完了：このブランチから作った wheel を一時の venv に入れ、空いた番号で `dashboard serve` を起動し（本番のサービスの番号と記録は使わない。no-unreleased-spec-dock-install の方針どおり、利用者の環境の spec-dock は上げない）、ホストの実ブラウザーで (a) worktree のある Issue の欄にボタンが Orca の隣に出る、(b) 押すとホストの VS Code でその worktree が開き、空のタブが開かない、(c) worktree のない Scope と幅 390px 以下で出ない、(d) `ssh-remote+<MagicDNS の名前>` の URL（接続元を remote とした返事か、同じ形の URL を直接開いて）でホストの worktree が Remote-SSH で開く、を確かめ、画面の写しと結果を report.md に書く。ほかの Mac からの確かめは、利用者に人のタスクとして頼む。"}
}

tests: {
	"T-01": {title: "parse_vscode：節なし・ファイルなしは既定、enabled false、ssh_host の正しい形（host、user@host、別名、IPv4）と誤り（空、空白、`;`、`/`、先頭の `-`）、知らない鍵、形の誤り、読めないファイル", verifies: ["R-05", "F-02"]}
	"T-02": {title: "一覧：節の誤りが config_problems に出て、dashboard・todo・orca_web の節は影響しない。設定を書き換えると次の読みで値が変わる", verifies: ["R-05", "F-02"]}
	"T-03": {title: "classify_client：127.0.0.1、::ffff:127.0.0.1、ホストの Tailscale のアドレス、ほかのアドレス、None、読めない文字列", verifies: ["R-04", "F-04"]}
	"T-04": {title: "vscode_target：接続先の順（ssh_host > Host が address か dns のときの Host > dns > address。ほかの Host は捨てる）、どれもないときの problem と null、enabled false", verifies: ["R-03", "F-01"]}
	"T-05": {title: "DashboardHttp：peer と Host の組み合わせごとの server.vscode（Host を変えても client は変わらない、remote で Host が IP なら authority は IP・MagicDNS の名前ならその名前、add_tailscale の後の値、Cache-Control no-store）", verifies: ["R-03", "R-04", "R-05"]}
	"T-06": {title: "参照文書：vscode の節の例と既定、出ない条件、前提が書かれ、本物のアドレスと名前がない", verifies: ["R-08"]}
	"T-07": {title: "vscode_logic（node）：folderPath の符号（空白、日本語、#、%、?、末尾の /、相対・NUL・.. は null）、pickWorktree（status、使える一覧にないもの、複数の順）、vscodeLink（local、remote、authority なし、enabled false、embed）", verifies: ["R-02", "R-03", "R-06", "F-01", "F-03", "F-05"]}
	"T-08": {title: "横の欄（偽の DOM）：worktree ありでボタンが .pn-orca の後に1つ出る、orca が off でも出る、worktree なし・embed で出ない、Scope を移るとリンクが変わる、同じ入力では DOM を作り直さない", verifies: ["R-01"]}
	"T-09": {title: "interceptLinks（偽の DOM）：vscode: のリンクで window.open も navigate も呼ばれず、http のリンクの今の動きは変わらない", verifies: ["R-07"]}
	"T-10": {title: "実ブラウザーと実機の確かめ（S-06 の (a)〜(d)）", verifies: ["R-01", "R-02", "R-03", "R-07"]}
}

verification: """
- 区切りのコードレビュー：S-03 の後（S-01〜S-03、サーバーと文書）。code-reviewer（Opus 5.5 / medium）。理由：画面の実装の前に、返事の形（`server.vscode`）を固める。
- 最終品質ゲート：S-06 の後、ブランチ全体。quality-gate-reviewer（Opus 5.5 / medium）。追加の観点：セキュリティ（URL の組み立てと DOM への差し込み、接続元の判定）、出荷する文書と画面の一致。second_opinion: none（standard）。
- test_commands：`make lint`、`uv run pytest`（全体。node と実ブラウザーの検査を含む）。
- record_paths：この Scope の `report.md`、`artifacts/`（実ブラウザーの写し）。
- merge：agent。merge_permission：利用者「スペックドック自体、あなたの方でマージしながら進めてください」（2026-11-14、会話。統括の記憶 three-layer-roles-sol-coding に記録）。マージは統括（利用者の会話のセッション）が、FQG の合格・CI・画面の確かめの後に行う。
"""

rollback: "PR を戻す。設定の節 `vscode` は読まれなくなるだけで、ほかの節に影響しない。"

exit: "S-01〜S-06 が done、最終品質ゲートが合格、PR がマージされ、`spec-dock work finish iss-00709` で閉じる。ほかの Mac からの確かめは人のタスクとして残してよい。"

execution: {
	sessions: {
		spec: {task: "仕様化（タスク担当）", model: "opus", effort: "利用者の会話の値", rationale: "利用者が会話で起動した Claude Code のセッション（Opus 5.5）の記録"}
		impl_back: {task: "サーバーと文書の実装（S-01〜S-03）", provider: "codex", model: "gpt-6.2-sol", effort: "medium", rationale: "方針の表：テストで確かめられる実装（バックエンド）× standard は GPT-6.2 Sol / medium。利用者の Sol を使う方針"}
		impl_front: {task: "画面の実装と実ブラウザーの確かめ（S-04〜S-06）", provider: "claude", model: "claude-opus-5-5", effort: "medium", rationale: "方針の表：フロントエンドの設計と実装 × standard は Opus 5.5 / medium"}
	}
	reviews: {
		spec: {role: "仕様のレビュー（spec-reviewer）", after: "S-01", model: "opus", effort: "medium"}
		code: {role: "区切りのコードレビュー（code-reviewer）", after: "S-03", model: "opus", effort: "medium"}
		gate: {role: "最終品質ゲート（quality-gate-reviewer）", after: "S-06", model: "opus", effort: "medium"}
	}
}
