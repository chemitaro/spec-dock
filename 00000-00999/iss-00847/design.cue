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
 "D-04": {title: "旧版では物理不一致だけを局所的に解除する", satisfies: ["R-03","F-01","F-02"], text: """
    統括の改訂指示（ctx_a7093d7c7d41）。commands/runtime_dispatch の canonical change で、通常の change_guidance が SPEC_DOCK_VERSION_MISMATCH、relation=checkout_older と確定した場合に限り、元の拒否診断を保持したまま専用判定へ渡す。対象は明示 --project ROOT の active clear --all で --dry-run 又は --yes、--from・--expect-* なしだけ。両フラグ併記は dry-run 優先。通常の project・実験保護・writer 検査を維持。版一致時の通常解除、package_older、判定不能、他 leaf の VERSION_POLICY（読み取り警告を含む）は変更しない。
    canonical_scope_read に旧版専用の計画・実行を置く。通常 clear_active の包括的な破損解除や sync_selection_links へ流さない。保持した root fd から WorkTargetStore を作り、既存の名前・単一リンク通常ファイル・サイズ・JSON・版別検証を使って全件の (record, SelectionHandle) を列挙する。通常 read の複数 invalid 契約は不変。空・未知エントリ・一件でも検証不能なら不許可。各実ファイルは Git index と HEAD の両方で未追跡かつ git check-ignore で無視を確認する。Git 照会失敗も不許可。
    D-02 の照合結果を一致・確定不一致・観測不能に分け、両側が観測でき、少なくとも片側が確定不一致の記録だけを候補にする。理由文字列だけで許可しない。物理判定が先に返って隠れる stale も排除するため、read_selection の物理判定後の検査を独立させ各件で Scope の一意性・github_ref・祖先解決が成立することを別途要求する。load_canonical_scopes(link=False) の共通の構造観測を使い、構造が取得不能なら拒否。GitHub への変更なし。複数でも全件がこの条件を満たすときだけ可。条件不成立なら一件も外さず元の version_stop。
    dry-run は全 handle の selection.clear planned のみ。適用は毎回新規に全件判定し、最初の削除直前に版・root/common dir・全 handle 集合・無視と追跡状態・物理判定を再確認する。各削除も残集合の変化を検出したら中止し、照合した handle だけを remove_observed に渡す。競合で新しい記録は消さない。着手後の I/O 異常・競合は通常解除の effects と partial（適用済み又は結果不明なら終了6）に従い、残りを処理しない。最後に再読し empty を確認。計画・適用には版診断を警告として付け、next_step は解除に更新不要と示す。リンク、静的資産、追跡ファイルは一切書かない。
    作業者の停止と各 ROOT の対象を確認して dry-run、次に --yes。解除で復旧完了。元の旧版 branch 自体の work start は引き続き版の制約を受ける。
    """}
}
