package spec
schema: "specdock/v1"
assurance: {level: "standard", reason: "worktree の同一性の検査は安全の境界で、付け直しには耐えつつ、本当の差し替え・別の volume への移動では止まり続ける必要がある"}
purpose: "外付け volume を同じ場所に付け直した後も、同じ clone の別の worktree で作業を開始できるようにする。"
background: "discussions/origin.md（2026-12-19）。デバイス番号が 16777244 から 16777240 に変化。iss-00820 の inode は 104177483 のまま。7 件の旧記録が残り iss-00846 の開始が PRECONDITION_FAILED になった。うち4件は 0.9.18 で解除にも版の壁がある。他 repository は影響の見込み。"
excludes: ["版変更と配布・実導入（0.9.20 は iss-00846）","worktree の削除、実データの移行、Dashboard の変更"]
requirements: {
 "R-01": {title: "再接続後も新しい記録を選択済みとして読める", acceptance: ["安定した volume UUID を取得できる環境で common dir と root の片方又は両方の device だけが変わっても active show --json は元の Scope を selected と返す。記録の内容・名前は不変。","同一 clone の別 worktree で競合しない Scope の work start --json が終了0。既存の選択は残り、新しい target-*.json は clone と root の UUID・inode を別々に保持する。"]}
 "R-02": {title: "差し替えと移動を拒否する", acceptance: ["同じ場所の別 inode、又は inode・device が同じでも UUID が違う場合は、どちらの側でも invalid。work start は PRECONDITION_FAILED で止まり、checkout・選択変更・GitHub 更新なし。","同じ Scope の重複開始、実行中の root や common dir の交換も従来どおり拒否する。"]}
 "R-03": {title: "旧版の作業先でも静的更新なしに物理不一致だけを解除できる", acceptance: [
  "v1 は従来の完全一致時だけ受理。古い device を自動受理せず、旧版 0.9.18・0.9.19 の各 ROOT で全記録が物理不一致だけなら active clear --project ROOT --all --dry-run --json は終了0、selection.clear の予定だけを返し無変更。同 --yes（--dry-run を外す）は終了0、対象のローカルな Git 無視記録だけを除去し empty を返す。両方の warnings に SPEC_DOCK_VERSION_MISMATCH と details.relation=checkout_older、両版を表示。",
  "installation update は不要。追跡ファイル、静的資産、版印、リンク、作業ファイル、index、branch、他の作業先、GitHub の作業中表示は不変。全不一致の解消後、版の合う clean な別の作業先で競合しない Scope の開始に成功する。",
  "有効・物理以外の stale・破損・読取不能・判定不能・追跡対象・無視対象外が一つでも混在、又は空なら旧版の例外なし。両操作は終了3、SPEC_DOCK_VERSION_MISMATCH、削除ゼロ。--from、確認なし、他の変更コマンドも従来の版拒否を維持する。"
 ]}
}
failures: {
 "F-01": {title: "保存済み UUID の再取得不能、未知の形式、欠損、複数記録は有効扱いしない。自動削除・書換え禁止。"}
 "F-02": {title: "安定 ID を提供しない Linux 環境でも既存の厳密な検査と明示復旧を維持する。"}
}
