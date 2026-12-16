package spec

current: """
  依存先を実読。src/spec_dock/runtime/application/dashboard_http.py の _todo_list → dashboard_todos.py の list_document / repository_document → _document → todo_aggregate.collect → presentation/todo_document.py の list_item は iss-00782 555f80f4f、iss-00783 9b9e8c1e3 の双方で todo: dict(record)。横断・個別の items[].todo.options[{key,text}] と recommendation{key,reason} をそのまま利用できる。詳細を行ごとに取得したり一覧 API を増やしたりしない。
  iss-00783 は assets/dashboard/views/todos.js の statusOf が既定 open、card が格子、oneView の推奨理由は ul 外。本文の mountBody と解放は views/todos/frame.js、隔離内描画は body.js。変更は親側の表示に閉じる。
  """
target: "2段の表示・絞り込み・移動に同じ分類を使い、回答を保存できない段階でも単独で検証する。"
design: {
 "D-01": {title: "集合を一度だけ分ける", satisfies: ["R-01","R-05","F-01"], text: """
   views/todos.js でどちらも status=all を明示。API 省略時の意味は維持。views/todos/logic.js で既存フィルタ後、done/cancelled → effective_status=snoozed → answered/pending → 有効 open かつ collected → 有効 open かつ none の優先順。延期明けは effective_status を使う。782 前の回答履歴なし・answer_state 欠落は none。未知・矛盾は警告し次候補にしない。既存の unreadable・invalid_files・conflict_copies の警告を残す。
   未回答だけを derived.overdue、due_soon、blocking、残りの順に排他的に振り分ける。帯の期限切れ、24時間以内、blocking は未回答全体の対応フラグを独立集計。最長超過は一覧の基準時と最小期限の差、止まる Scope は (repository, scopes.blocks の ID) の異なり数。エージェントの番は pending＋collected。延期・閉は帯に入れない。これは業務上の未完了・blocks 総数を変更しない。空の小群を省略し段は0件と示す。失敗全体を0件にしない。
   """}
 "D-02": {title: "行と詳細で同じ選択肢を参照", satisfies: ["R-02","R-03","R-05","F-02"], text: """
   既存の todo 専用 CSS で行を幅いっぱいの grid とし左2段・右期限、狭幅で縦に戻す。既存の期限表示と子集計を使用。回答後の時刻は history 配列の最後の該当操作、主体は記録の by のみ（担当名を推測しない）。推薦は recommendation.key と option.key の完全一致。ないときは省略。全て esc または textContent。旧問の判定は body が空、options が空、recommendation なしの積で、作成年から推測しない。部分欠落は存在する欄だけ。
   .td-decision の本文・原文の直後に .td-options を置き、該当 li 内に札と理由、resolution.choice は別の印。続く <!-- todo-answer --> を題だけでも維持し、その後に一般情報・経緯。フレームに選択肢や権限は渡さず sandbox・CSP・リンク検査・MessageChannel・破棄処理を維持。見本の右列固定とボタン化は784。app.css、core/api.js、共通部品、静的配布先は変えない。
   """}
 "D-03": {title: "戻り先と次の未回答", satisfies: ["R-01","R-04","F-01","F-02"], text: """
   既存の /todos、リポジトリ別一覧と todoPath の詳細を使用。一覧起点の種類・repository・許可済みフィルタをビュー内メモリに保持して戻り先を組み立てる。任意 URL を受け取らない。単独で直接開いた場合は同じリポジトリの既定一覧。埋込指定を維持。最新の対応一覧を取得し D-01 の表示順の未回答だけを対象に (repository,親ID) で現在の次へ、末尾からは先頭へ、現在が対象外なら先頭へ。自分だけなら出さない。横断を起点にした連続移動でも起点を保つ。
   詳細を一覧取得で塞がない。既存5秒監視と画面復帰時に再評価し、横断起点は横断の変更も追う。要求番号・画面世代で遅着を捨てる。失敗時はリンクを隠し再取得、移動先消失なら通常の読取エラーと一覧導線。詳細の末尾に <!-- todo-answer-dock --> を1個置く。784 が狭幅だけで差し替える。表示中の帯の高さ・安全領域も784が確保する。
   """}
}
compatibility: "783 完了後に実装。782 の合流を前提にせず pending と collected は Epic D-01 の人工応答で試す。784 で実 GET・POST と突合し、Scope 表示も統合。"
risks: ["見本の数値は人工例。推奨文の要約や回答時刻から状態を推測せず実際のレコードに従う。"]
