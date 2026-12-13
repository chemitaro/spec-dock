package spec

schema: "specdock/v1"
assurance: {
	level: "strict"
	reason: "全利用リポジトリのPRとIssueの完了・マージ判断に効き、CIの書き込み権限の境界を含むため"
}
purpose: "作業の完了と依存の見落としを、人とエージェントのどちらがマージしても GitHub 上で防ぎやすくする。"
requirements: {
	"R-01": {title: "マージと完了のずれをなくす", acceptance: ["通常のマージ後に手元の操作なしで対象が completed になり後続が進める。途中では開いたままになる。"]}
	"R-02": {title: "マージ前に未解消の依存を見つける", acceptance: ["開始手順を通らない PR でも、途中で依存が加わった PR でも、最新の検査で未解消が見える。"]}
}
failures: {"F-01": {title: "判定できない状態でのマージ", impact: "未完了の作業を完了扱いする", recovery: "検査の復旧までマージを止め、既に起きたずれは人に返す"}}
constraints: ["2026-12-13 本人決定の原文は epic-00733 の requirement.cue に収録。追加契約、ブランチ名の Issue への記録、利用先の変更は前提にしない。"]
