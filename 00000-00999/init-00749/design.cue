package spec

current: """
	main c29405809 の src/spec_dock/runtime/domain/dashboard_model.py の child_stages は、直下の子ごとに配下の blocked_by を集め、兄弟の部分木同士を比べる。外の依存は external、循環の子は cyclic に分けて段から除く。別 Epic へ向かう線が双方向に多いと、別々の子の間の線でも親が段から外れ得る。
	presentation/dashboard_api.py の layout_facts が stage.all/open を供給し、src/spec_dock/assets/dashboard/views/graph.js と graph/layout.js が「構造の図」を描く。配置側にも兄弟間の段の計算がある。詳細の _shared/scope_tabs.js は open_child_stages などを読む。views/timeline.js は作成・完了などの履歴用。今回の画面はこのいずれとも別に置く。
	"""
target: "同じ観測から計算した順序・状態・依存を、案Cの入れ子の行で読む。節目を選んで判断材料を集め、閉じる判断と操作は従来の手順に残す。"
design: {
	"D-01": {
		title: "Issue と親の完了点を残した一つのグラフ"
		satisfies: ["R-01", "R-02", "F-01"]
		text: "epic-00750 が全 Scope を入力し、本人と祖先の前提から各点へ、子から親の完了へ辺を張る。後者は計算と説明専用。親同士への集約を段の入力にしない。実際の循環と未観測の影響だけを除外し、最長経路による段と既存の判定を別々に渡す。交差例、親の閉じ待ち、再開、独立枝をデータで検証する。"
	}
	"D-02": {
		title: "観測単位の受け渡し"
		satisfies: ["R-02", "R-03", "R-04", "R-05", "F-02"]
		text: "epic-00750/design.cue の GET gantt を唯一の工程表データとする。各範囲で数えた段、両方向に参照できる有効辺、上流集合、状態・理由を同じ版で渡す。epic-00751 が応答を一括で採用し、行を畳んでも実際の端点を保つ。JSON と描画の端点・件数を人工例で突き合わせる。"
	}
	"D-03": {
		title: "選択、範囲、横軸を分ける"
		satisfies: ["R-03", "R-04", "R-05", "F-01", "F-02"]
		text: "epic-00751 が左右の印と選択行だけの両方向の線・前提の帯を描く。常時全線を描くと合流が埋もれ、段別の列に行を移すと所属を追いにくい。構造の図と同じ全体・いま・これからを選ぶ。epic-00750 が各範囲の対象を決め、その全 Initiative を一つのグラフにして範囲ごとに一度だけ起点から数える。畳みと行選択はこの集合を変えない。将来は Issue Fields の日付を別入力にし、横位置と目盛りの変換を差し替える。今回は人工尺度で境界だけを検証する。"
	}
}
compatibility: "既存の API の応答、Structure View の段、開始・完了判定、構造の保存、既存の閲覧記録 seen の扱いを保持する。工程表から新しい書き込みを起こさない。"
