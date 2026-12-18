package spec

current: "一時 Git の遅い clean filter で add 中に subprocess.run を時間切れにすると3/3で空の lock が残り、SIGTERM では0/3。これは発生経路の証明。save_commit の stage は GIT_INDEX_FILE=.runtime/index.tmp を使う。実 index を扱う reset_index（reset -q）は同期前処理や update-ref 後にあり、過去の原因コマンドは未特定。"
design: {
 "D-01": {title: "run_catalog_git で直下の Git に終了を求める", satisfies: ["R-01","F-01"], text: """
 runtime/infra/canonical_git.py の subprocess.run を Popen と communicate(input, timeout) に置き換える。既定30秒、push 60秒と明示値を維持。環境の浄化、hooks・署名無効、read_only、NUL pathspec と finally、stdin は入力時だけ PIPE、両出力は PIPE、OSError と許可終了値の契約を保つ。
 TimeoutExpired で単調時計を使い直下の生きた子だけに terminate、入力を再送せず最大2秒 communicate。再度期限なら生存中の直下だけ kill、wait で回収する。終了競合は poll で確認。孫が pipe を保持しても無期限に読み直さず最後の部分出力を重複なく使い閉じる。例外時も子の回収と記述子解放を保証。プロセス群や他の Git に信号を送らない。孫の停止は保証せず、残存の可能性を復旧判断に含める。
 期限を越えたら常に GitProcessError（R-01）。update-ref 後でも巻き戻し・即時再試行を追加しない。次周期は既存の検査を経て HEAD から再評価する。
 """}
 "D-02": {title: "既存の停止を維持し、管理者が排他下で復旧する", satisfies: ["R-02","R-03","F-02"], text: """
 application/canonical_sync.py の operation_in_progress の優先順と、切れたリンクも存在とみなす意味を保つ。lexists は OS エラーも False にするため、各候補に lstat を用い FileNotFoundError だけを不存在とする。index.lock の場合だけ read_gitdir で得た管理ディレクトリ配下の絶対パス（末尾を解決しない）と専用案内を last_error に渡す。canonical_errors.py の共通文から lock 削除を除き、merge 等では当該操作の確認だけを案内。検査の OS エラーを不存在扱いせず既存 IO 診断で止める。アプリは lock を開いて書かず、移動・削除せず、所有者を推定しない。
 案内は直前の観測と明示。全担当、定期同期、外部 Git の新規開始を止め排他を維持し、管理者が対象 gitdir と作業場所について全ユーザーの ps（引数・作業場所・子孫を含め照合）と lsof（lock と作業場所）を併用。片方の空結果だけで判断しない。権限不足、他の操作、持ち主あり、不明、リンク、非通常、消失・差し替えなら触らない。排他下で未保存分を保全し、直前にも同じ通常ファイル（device/inode）で使用なしと確認できた場合だけ管理者が lock 単体を正本外へ退避。canonical sync、status、HEAD の内容と送信結果を確認後に定期処理を戻す。
 canonical_status_sync.py は保存済みの旧 CANONICAL_GIT_IN_PROGRESS の next_step も表示用コピーで置換し、last_error と各診断に古い削除指示を漏らさない。旧形式で操作を識別できなければ安全な一般案内と再確認に限定。保存状態の書換えや新たなライブ判定はしない。
 """}
 "D-03": {title: "同期ログに失敗した呼び出しの識別情報を残す", satisfies: ["R-03","F-01"], text: """
 対象は手動・登録・常駐とも sync_catalog が _cycle に入ってから戻るまでの全 run_catalog_git 呼び出し。Git の版確認など別の実行系は含めない。同期側は _cycle 呼出しを infra の期限通知用コンテキストで囲み、初期状態の initial_baseline から _record までを含める。通知先は ContextVar（既定なし）で各実行に束縛し、例外や早期 return も finally で token を reset する。他の正本や同期外の呼出しに漏らさない。
 run_catalog_git は D-01 の時間切れ確定時、子の回収後、GitProcessError を投げる前に、1呼び出しにつき1回だけ計測値を通知する。受け手はエラーを変更せず、GitProcessError.details の形を保つ。開始から回収までの単調経過秒、timeout 設定、kill を送ったか、既知のサブコマンドの固定名（未知は other）を渡す。同期側の通知先が _log_line で timed_out=true git=… timeout_s=… elapsed_s=… forced=true|false を対象と時刻に紐付けて追記し、既存のエラー分類と _log の集計行は維持。_git_error や個別の except では重ねて記録しない。例外を別診断に変換、抑制、継続する場合も記録済みとなる。_merge の fast_forward・reset_keep が timed_out の場合は CANONICAL_SYNC_BLOCKED を保って理由と next_step を時間切れ・結果未確定、status と同期ログの確認にする。上書きや編集中と断定しない。通常失敗にこの行は出さない。index.lock 停止時も専用行に operation=index.lock next=canonical_status と spec-dock canonical status を記す。ログ書込不能で本来の失敗を隠さない。
 """}
}
compatibility: "正本形式、同期状態の構造、CLI の終了値とエラーコード、既存の排他を維持。猶予は呼び出し単位で最大2秒を追加し、OS の回収待ちは別。"
