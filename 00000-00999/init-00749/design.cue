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
		text: "一つのリポジトリの段・依存・前提集合は epic-00750/design.cue の GET gantt からのみ取得する。各範囲で数えた段、両方向に参照できる有効辺、上流集合、状態・理由を同じ版で渡す。epic-00751 が応答を一括で採用し、行を畳んでも実際の端点を保つ。JSON と描画の端点・件数を人工例で突き合わせる。"
	}
	"D-03": {
		title: "選択、範囲、横軸を分ける"
		satisfies: ["R-03", "R-04", "R-05", "F-01", "F-02"]
		text: "epic-00751 が左右の印と選択行だけの両方向の依存線・前提の帯を描く。常時全依存線を描くと合流が埋もれ、段別の列に行を移すと所属を追いにくい。構造の図と同じ全体・いま・これからを選ぶ。epic-00750 が各範囲の対象を決め、その全 Initiative を一つのグラフにして範囲ごとに一度だけ起点から数える。畳みと行選択はこの集合を変えない。将来は Issue Fields の日付を別入力にし、横位置と目盛りの変換を差し替える。今回は人工尺度で境界だけを検証する。"
	}
	"D-04": {
		title: "構造の図と観測経路・描画規則を共有する"
		satisfies: ["R-06", "R-07", "F-02", "F-03"]
		text: """
			epic-00750 はリポジトリと版を明示した範囲別応答を返す。epic-00751 はそれと同じリポジトリ・版の structure にある Scope の進捗と worktree を使う。ダッシュボードが別途購読している ctx.orca の通知で配置・稼働と黄色い指揮線だけを更新する。Orca の観測は構造の版とは別に変わる。
			画面は src/spec_dock/assets/dashboard/ の app.css、core/ui.js、views/graph.css、views/graph/draw.js・router.js の状態印・箱・線・矢尻を引き継ぐ。views/_shared/orca_marks.js と views/graph/command.js・command_view.js の印と指揮線を工程表の座標へ置く。集約先・取得不能時の規則は epic-00751 D-06・07 に従う。既存の構造の図の段と配置は変更しない。
			"""
	}
	"D-05": {
		title: "開発の順序と公開・導入の判断を分ける"
		satisfies: ["R-04", "R-08"]
		text: "計算、API、画面の順に受け入れる。画面担当が同じ人工例で実測と操作確認を行う。統括は3件の完了、結合と計測の記録を照合して一つの版を公開し、導入前にその版について本人の明示の承認を確認する。"
	}
}
compatibility: "既存の API の応答、Structure View の段、開始・完了判定、構造の保存、既存の閲覧記録 seen の扱いを保持する。工程表から新しい書き込みを起こさない。"
