package spec

goals: ["epic-00733 の D-04・D-07 に従い、公開 workflow から最新の検査と後処理を実行する。"]
design: {
	"D-01": {title: "信頼した入力だけで実行する", satisfies: ["R-01","F-01"], text: """
			D-07 の provider 側 LabelDefinition と作成処理を含む。固定する実行部を先に検証・公開し、その確定 SHA を参照する再利用定義を用意する。公開前の検査は fixture で行い、実際の公開と実機操作は統括の確認後のみ。
			caller（配布は iss-00739）のファイル名は spec-dock-pr-gate.yml。workflow_dispatch は既定 ref、入力なし。イベントは epic-00733 D-04 の全種、本文編集は pull_request_target: edited で受ける。PR のコードを実行する pull_request 経路は追加しない。既定以外への PR も観測し、信頼できる定義・実行元を確認できなければ書き込まず停止。手動は既定 ref に限定、日次は UTC 03:17 のみ。外部 Action・秘密継承・PR キャッシュを使わず、呼出元の GITHUB_TOKEN は contents: read、pull-requests: read、issues: write、statuses: write のみ。
			全イベントを再利用側の同一 concurrency group に集約。実行中を取り消さず、置換された待機分を次の全走査で回収する。1起動 Linux 1 job、timeout-minutes: 2。PR 別の job・再 dispatch を作らない。固定 SHA の実行部を事前に wheel 化して公開し、固定 digest と照合して隔離環境へ導入。実行時のソースビルドはせず依存も固定・検証する。ラベルの確保・完了分の後処理と open PR 一覧を先に行い、issues を含め対象ゼロ確定なら CUE の準備、仕様・コミット取得、投稿を省く。取得不能はゼロではない。時間切れは巡回不成立とし、以前の緑があっても保留する。
			"""}
	"D-02": {title: "再走査で現在の HEAD とラベルを更新する", satisfies: ["R-02","F-01"], text: """
			巡回と投稿は固定実行部に含める。PR ごとの不合格と基盤失敗を分け、同一 SHA・異なる SHA、途中での変更、全件再走査を確認する。公開後に caller 用の workflow SHA と dispatch の仕様を引き渡す。
			各現 HEAD に pending を先に投稿し、iss-00735 の再読中も維持する。確定した違反は failure、不明は error、同一 SHA 内は failure、error、success の優先順。観測不能・投稿不能なら job も失敗。投稿直前の再取得は安定した観測との比較で、差異があれば更新後の全件で安定確認から一回だけやり直す。新 HEAD にも pending を置く。再変動で未確定なら error、再試行を連鎖させない。既に投稿した結果も後の差異で影響を受けたら再判定対象。API 制限、失効、強制終了で投稿不能な場合も成功扱いしない。マージ担当は最新の実行 URL と status の target_url、現 HEAD、マージ欄と巡回成功のすべてを照合し、次の実行が待機中でも保留する。
			同じ Issue の PR 内で実行部を含むコミットを先に固定し、統括確認後にこの不変の版から配布物を用意する。後続コミットの再利用定義にその参照と digest を固定。実行部変更時は再作成・再固定し、最終候補とのソース一致を検証。マージ後に統括が公開済み再利用定義の到達可能な完全 SHA と内容を再確認して引き渡す。自己参照や公開前の SHA による実稼働を要求しない。
			"""}
}
risks: ["権限の誤用、古い緑、イベントの欠落。巡回失敗を明示し、原因除去後に手動で全件再走査する。"]
