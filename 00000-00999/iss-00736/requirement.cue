package spec

schema: "specdock/v1"
assurance: {level: "strict", reason: "書き込み権限を持つ CI が利用先のマージ判断とラベルを変えるため"}
purpose: "公開 workflow から最新の検査と後処理を実行する。"
constraints: ["epic-00733 の D-04・D-07 と共通の制約に従う。iss-00734/report.md の実測と統括の採択（msg_d1549d81e2c1）を前提とする。外部 skill と利用先は変更しない。"]
prerequisites: ["iss-00735"]
requirements: {
	"R-01": {title: "信頼した入力だけで実行する", acceptance: ["workflow_call で呼出元だけを対象とし、固定済み CLI・ツール以外を実行しない。初回の例外ラベル確保に成功し、既存定義は不変。", "1巡回は Linux 1 job、日次は1回。保留の集約、PR ゼロ時の短縮、固定配布物の高速導入、timeout-minutes を検証し、ラベル後処理を省かない。"]}
	"R-02": {title: "再走査で現在の HEAD とラベルを更新する", acceptance: ["全起動経路で pending と最終 status が当該 SHA に出る。完了の確認後だけ作業中ラベルが外れる。再開、イベントの逆順、重複、書込拒否、PR 競合解消を再現する。", "edited も対象。本文・題名・手動・コミット・HEAD の変化や反映遅延で古い緑を投稿しない。別 PR の現 HEAD に closed → 緑、reopened → 赤を再現し、巡回成功と対象の合否を分ける。"]}
}
failures: {"F-01": {title: "権限の誤用、古い緑、イベントの欠落", impact: "意図しない書込や誤ったマージ判断につながる", recovery: "巡回失敗を明示し、原因除去後に手動で全件再走査する。"}}
