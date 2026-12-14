package spec

schema: "specdock/v1"
assurance: {level: "strict", reason: "全導入先の .github と権限設定に影響し既存資産の保護が必要なため"}
purpose: "最後に caller を配布し、利用者の経路で受け入れる。"
constraints: ["epic-00733 の D-01〜D-07 と共通の制約に従う。iss-00734/report.md の実測と統括の採択（msg_d1549d81e2c1）を前提とする。外部 skill と利用先は変更しない。"]
prerequisites: ["iss-00737","iss-00738"]
requirements: {
	"R-01": {title: "指定した一ファイルを新規・更新で配布する", acceptance: ["固定公開 SHA の caller だけを .github に追加し、show、dry-run、既知旧版、未知変更、リンク、保全、再更新、uninstall と他 worktree 不変を確認する。", "pull_request_target の edited、issues の closed・reopened、日次一回と手動を含む配布定義、権限と固定先が iss-00736 の契約に一致する。"]}
	"R-02": {title: "通常・途中・依存変更から後処理まで通す", acceptance: ["Epic の全行を新規・更新で照合。初回ラベル、Dependabot 相当、手動リンク、依存の追加・完了・再開・解除、既定宛てと途中、表示失敗と回復、選択と todo、所要分数を報告する。", "製品版でコミットだけの閉鎖指示・例外・本文反映遅延・別 HEAD の status とマージ欄を照合し、自動クローズの設定を確認する。", "製品版の1回ごとの job 秒数と切上分、実行数、月換算と既存利用分を記録する。契約・残枠が不明または枠超過ならその利用先へ導入せず、課金や保証の変更は本人へ返す。"]}
}
failures: {"F-01": {title: "他ファイルの破損、不正な固定先、統合時の未観測", impact: "既存の CI が壊れ、誤った権限で実行される", recovery: "リリースとマージを保留し、保全先から戻す。失敗箇所を担当へ返す。"}}
