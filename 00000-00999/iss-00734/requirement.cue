package spec

schema: "specdock/v1"
assurance: {level: "strict", reason: "権限・課金・完了判定を実際の GitHub で検証し、後続の採否を決めるため"}
purpose: "外部操作を限定し、実機で採否を決める。"
constraints: ["epic-00733 の D-01 と共通の制約に従う。製品実装と実利用先での試験は禁止。"]
prerequisites: []
requirements: {
	"R-01": {title: "条件を合意して検証環境を用意する", acceptance: ["Phase A は計画のみ。実装段階に、使い捨ての個人 Free private（既定 develop）と無害な公開再利用定義の所有者・名前・SHA、PR/Issue/設定の各操作、予算上限、削除対象・時点を統括に示し確認を得る。未確認なら外部変更ゼロ。"]}
	"R-02": {title: "完了とリンクを実測する", acceptance: ["本文と Development の手動指定それぞれで closingIssuesReferences の同じ一件と、既定へのマージ後の closed/completed を確認。例外ゼロ、非既定、コミットのみ、競合、再開も記録する。"]}
	"R-03": {title: "トークンと費用から進行可否を決める", acceptance: ["private から固定公開 workflow が起動。GITHUB_TOKEN で実在する blocked_by と祖先、C、canonical を読め、ラベルを作成・除去できる。issues: closed から別 PR の現 HEAD に投稿して画面で赤→緑を確認。各実行分数と月換算が確認済み予算内。"]}
}
failures: {"F-01": {title: "統括の確認なしの外部変更、費用超過、データ残留", impact: "意図しない外部変更や費用が発生し、実測を信用できない", recovery: "検証を中断して読取証拠と残置対象を統括に返す。削除も対象と許可を照合する。"}}
