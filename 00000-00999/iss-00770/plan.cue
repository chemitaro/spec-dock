package spec

// 計画（Issue）。型 specdock/v1。
// 作業しながら、手順の追加、変更、status の更新を、このファイルに直接書く。

// 目標（任意）。
// goal: "..."

// 実装の手順。番号（S-01、…）をキーにし、番号の順に並べる。
// title と realizes（満たす要件・失敗の条件の番号）が必須。
// status は todo（既定）、doing、done、dropped。after は先に済ませる手順の番号。
// 1手順を1行に書き、status は title と realizes のすぐ後に置く。status の位置がそろうので一括で書き換えやすく、
// 同じ手順に status を2つ書く誤りも防げる（同じ値の2つは CUE が黙ってまとめ、違う値なら誤りになる）。
// すべての要件に、それを満たす手順が要る（dropped の手順は数えない）。
// strict 以上では、dropped でない手順のすべてが、いずれかの番号に結び付く。
steps: {
	"S-01": {title: "偽の GitHub と一時領域で競合を再現し、保存と循環判断を修正する", realizes: ["R-01", "F-01"], status: "done"}
	"S-02": {title: "通常同期の前後計測、関連試験、lint、PR の CI を確認する", realizes: ["R-01", "F-01"], status: "done", after: ["S-01"]}
}

// テスト。番号（T-01、…）をキーにする。title と verifies（確かめる要件・失敗の条件の番号）が必須。
// standard 以上では、すべての要件に、strict 以上では、すべての失敗の条件に、確かめるテストが要る。
tests: {
	"T-01": {title: "取得と依存追加・解除・親移動・新規作成・別の取得を重ね、再読と次の全取得を確認する", verifies: ["R-01"]}
	"T-02": {title: "循環の検出と競合時の CLI の書き込み停止を確認する", verifies: ["F-01"]}
}

// 検証のしかた、戻し方、終わりの条件（任意）。critical では、手順があれば rollback が要る。
verification: "関連236件と make lint が成功。合成100件・偽の GitHub・31回の中央値は全取得6.68→5.59ms、変更なしの周期同期1.93→1.84ms。PR #891 の 6ccfddc94 で Provider CI、Commit identity、SpecDock check が成功。"
// rollback:     "..."
// exit:         "..."

// 実行の割り当て（任意）。手順の session は、実装のセッション（impl）を指す。
// セッションのモデルと推論は起動のときに決まるので、計画で選べるのは、計画の後に起動するセッション（実装担当）の値。
// 計画を書いたセッション（spec）の値は、事実として記録する。
// レビューの after は、どの手順の後かを指す。モデルと推論の名前は、どんな文字列でもよい。
// execution: {
// 	sessions: {
// 		spec: {task: "仕様化（起動した側が選んだ値の記録）", model: "...", effort: "...", rationale: "<起動した側と根拠>"}
// 		impl: {task: "実装", model: "...", effort: "...", rationale: "..."}
// 	}
// 	reviews: code: {role: "コードのレビュー", after: "S-01", model: "...", effort: "..."}
// }
