package spec

schema: "specdock/v1"
assurance: {level: "strict", reason: "公開 CLI の誤判定が未完了の Issue を閉じるため"}
purpose: "関連付けの生成と読み取り専用の検査を共通化する。"
constraints: ["epic-00733 の D-02・D-03 と共通の制約に従う。iss-00734 の成立確認が必須。外部 skill と利用先は変更しない。"]
prerequisites: ["iss-00734"]
requirements: {
	"R-01": {title: "対応先を一意に定める", acceptance: ["pr link の出力と pr gate の判定が D-02 の全行で一致する範囲を確認し、後者だけが必要とする GitHub の事実も区別する。例外では iss・epic・init の各種で既定と非既定、接尾辞あり・なしを組み合わせ、ready だけ合格、未解消・未知・種別違いは赤。通常の epic・init は赤。"]}
	"R-02": {title: "依存と完了前の条件を再使用する", acceptance: ["作業中かつ blocked、祖先、取りやめ、外部、未知と READY が既存 ready と一致。通常は子孫不明、形式衝突、未同期、CUE エラーで非0。旧形式と警告は設計どおり。"]}
}
failures: {"F-01": {title: "誤った関連付け、ページ欠落、仕様不備で緑になる", impact: "途中の Issue や未完成の対象が閉じる", recovery: "非0と理由を返して停止し、入力修正後に再取得。書込なし。"}}
