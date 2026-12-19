package spec
schema: "specdock/v1"
assurance: {level: "standard", reason: "worktree の同一性の検査は安全の境界で、付け直しには耐えつつ、本当の差し替え・別の volume への移動では止まり続ける必要がある"}
purpose: "外付け volume を同じ場所に付け直した後も、同じ clone の別の worktree で作業を開始できるようにする。"
background: "discussions/origin.md（2026-12-19）。デバイス番号が 16777244 から 16777240 に変化。iss-00820 の inode は 104177483 のまま。7 件の旧記録が残り iss-00846 の開始が PRECONDITION_FAILED になった。うち4件は 0.9.18 で解除にも版の壁がある。他 repository は影響の見込み。"
excludes: ["版変更と配布・実導入（0.9.20 は iss-00846）","worktree の削除、実データの移行、Dashboard の変更"]
requirements: {
 "R-01": {title: "再接続後も新しい記録を選択済みとして読める", acceptance: ["安定した volume UUID を取得できる環境で common dir と root の片方又は両方の device だけが変わっても active show --json は元の Scope を selected と返す。記録の内容・名前は不変。","同一 clone の別 worktree で競合しない Scope の work start --json が終了0。既存の選択は残り、新しい target-*.json は clone と root の UUID・inode を別々に保持する。"]}
 "R-02": {title: "差し替えと移動を拒否する", acceptance: ["同じ場所の別 inode、又は inode・device が同じでも UUID が違う場合は、どちらの側でも invalid。work start は PRECONDITION_FAILED で止まり、checkout・選択変更・GitHub 更新なし。","同じ Scope の重複開始、実行中の root や common dir の交換も従来どおり拒否する。"]}
 "R-03": {title: "旧記録を手編集なしで復旧できる", acceptance: ["v1 は従来の完全一致時だけ受理する。古い device の場合は selection physical identity mismatch で止まり、対象ごとの明示解除後は active show で empty、ここで旧記録の復旧完了。別途、再開先の branch 先端の版が CLI と一致し作業ツリーが clean なら再選択で新規記録になる。","0.9.18 と 0.9.19 相当の旧静的資産が混在しても、版を揃えて解除できる。作業ファイル、branch、他の worktree の記録を解除で変えない。"]}
}
failures: {
 "F-01": {title: "保存済み UUID の再取得不能、未知の形式、欠損、複数記録は有効扱いしない。自動削除・書換え禁止。"}
 "F-02": {title: "安定 ID を提供しない Linux 環境でも既存の厳密な検査と明示復旧を維持する。"}
}
