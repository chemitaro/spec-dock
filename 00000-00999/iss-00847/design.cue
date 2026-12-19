package spec
current: "infra/identity.DirectoryIdentity.identity が保持 fd の fstat から PhysicalIdentity(posix, device, file_id) を作る。application/project_context が Git common dir と root を保持。canonical_work._check_selection → canonical_worktree_rows → read_selection の一件の invalid が start_plan.check_inventory で clone 全体を止める。"
design: {
 "D-01": {title: "保存用の volume 情報を実行中の同一性から分ける", satisfies: ["R-01","R-02","F-01","F-02"], text: """
    infra/identity に開いたディレクトリから UUID を返すアダプタを置く。common dir と root を独立に開き、各 fd の PhysicalIdentity が現在の context と一致し、パスの再検証にも通ることが前提。失敗は交換として停止。保存記録の照合と新規作成の時だけ取得する。
    Darwin は ctypes で libc の fgetattrlist(fd) を呼ぶ。ATTR_CMN_RETURNED_ATTRS と ATTR_VOL_INFO | ATTR_VOL_UUID を要求し、戻り値・長さ・返却ビット・非零16バイトを確認する。各ディレクトリ1回の属性照会。diskutil info -plist は都度プロセス起動とパス再解決が要るので使わない。永続キャッシュなし。取得不能なら新規開始も変更前に停止。
    Linux は /dev/disk/by-uuid の標準 UUID 名で、リンク先がブロックデバイスかつ st_rdev が fd の st_dev に一致する一意のものを使う。マッピングのない overlay 等は従来の device と inode の完全一致のみ（再接続時は明示復旧）。曖昧・読取りエラーなら新規開始を止める。既に UUID を持つ側は OS によらず取得不能時に弱い照合へ落とさない。
    """}
 "D-02": {title: "記録を版別に照合する", satisfies: ["R-01","R-02","R-03","F-01","F-02"], text: """
    domain/work_target の PhysicalIdentity と等値・hash は変えない。WorkTarget の specdock.work-target/v1 は既存7キーのまま。v2（specdock.work-target/v2）は同じ7キーに clone_volume_uuid と worktree_volume_uuid を必須追加。各値は小文字ハイフン付き非零 UUID 文字列又は null（Linux の対応なしのみ）。両方 null なら v1 を書き、両方 null の v2 は拒否。型・キー集合・既存検証を版ごとに厳守し、v1 出力に追加キーを混ぜない。旧 CLI は v2 を invalid とする。
    共通照合は両側の platform と file_id を必ず比較し、UUID 保存側は UUID 一致、未保存側は device 一致を追加で要求。v1 にパスも UUID もなく、inode とパスだけでは別 volume の同番号を識別できないため device 不一致の自動救済はしない。UUID の重複複製、inode 再利用、旧形式での device と inode の同時再利用は識別限界。
    """}
 "D-03": {title: "保存値との比較だけを共通化する", satisfies: ["R-01","R-02","F-01"], text: """
    application/worktree_observation.read_selection、canonical_scope_read.clear_active の invalid 判定、direct_worktrees の captured_selection、canonical_worktrees._capture_source_selection から同じ照合を呼ぶ。物理不一致は invalid、照会不能も一致とせず観測理由を返す。stale、Scope 参照、期待値、観測 handle 比較は保持する。canonical_workspace の一覧も read_selection 経由を確認する。
    canonical_work の開始前検査で新規保存に必要な識別子を確保し、lock 内と公開直前にも同じ値を再確認。checkout 後の失敗は既存の effects と復旧経路を使う。旧記録を外す前に新記録を構築。infra/work_target_store.publish は新規値なので保持 root の device 込み完全一致を残し、UUID も照合。clone は呼出側が lock 下で保証する。
    実行中の比較は全て完全一致を維持する。canonical_work と canonical_workspace の同一 clone・重複排除、start_plan と work_start の行判定・再観測、canonical_pause、canonical_branches、branch_operations、direct_worktrees の削除対象・再検査、direct_bootstrap、direct_static_update、direct_installation、direct_artifact、DirectoryIdentity.verify、start_lock を含む。保存 UUID で現在の fd や handle の交換を許さない。
    """}
 "D-04": {title: "旧記録は対象を確認して解除する", satisfies: ["R-03","F-01","F-02"], text: """
    提供後に対象 root ごとに Scope・branch と作業者の停止を確認し控える。旧版なら installation update --target ROOT --dry-run の差分を確認し、許可された対象だけ installation update --target ROOT --backup-dir ABS --yes で静的資産の版を揃える。ABS は全 worktree・Git 管理領域・インストール環境外にある既存の親の下で対象ごとに未使用の絶対パス。変更競合や未知の資産があれば止める。active clear --project ROOT --all --dry-run --json で観測対象を確認し、同 --yes（--dry-run を外す）でその root の選択を解除。--expect-current や --from は使わない。安全に観測できないものは残す。解除で empty を確認すれば障害記録の復旧は完了。全不一致を解消すれば、版の合う clean な別の作業先で開始できる。静的更新は追跡ファイルに未コミット差分を残す。元の branch で再開する場合だけ、別途その管理者が承認された通常の変更手順で静的更新だけをその branch にコミットするか、更新済みの先端を取り込む。自動コミットは禁止。許可がなければ選択を空のまま残す。先端の版印と CLI の一致、git status --porcelain が空、対象の他の開始条件を確認してから work start ID --branch NAME で復元する。解除は in-progress を外さないので、再開警告時は他端末の作業を確認する。
    """}
}
