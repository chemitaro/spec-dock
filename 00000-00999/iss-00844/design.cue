package spec
goals: ["本人の通常入力を短く保ち、誤記録を保存前に止める。"]
design: {
 "D-01": {title:"CLI の操作主体を一か所で解決", satisfies:["R-01","R-02","F-01"], text:"runtime/application/todo_commands.py の _actor で by があればそのまま role と返す。なければ cli/options.py 正規化後の json または non_interactive または yes が真なら拒否。それ以外は sys.stdin.isatty() が真の時だけ human。None、閉鎖、属性なし、OSError・ValueError は非端末と同じ。stdout のリダイレクト単独、環境変数、role、依頼内容から推定しない。dry_run 単独は条件を変えない。"}
 "D-02": {title:"既存の失敗経路と保存を使う", satisfies:["R-01","R-02","F-01"], text:"add_todo、update_todo、_transition_command の既存呼出しで _write・_publish より前に _invalid(対象 --by、操作した者を選ぶ案内、missing=True) を送出。todo_handler が変換する。構文・プロジェクト・先行する子 ID 等のエラーは既存順。欠落時は本文ファイル読込、変更ロック内の build、保存へ進めない。明示後は現行の必須項目、子の制約、状態、変更なし判定を通す。"}
 "D-03": {title:"固定主体には引数を増やさない", satisfies:["R-03"], text:"dashboard_answer 経由の save_answer と collect_todo は _actor を通さない。従来の回答版、最新の --expect-collection と --record による反映確認を維持。読取・設定など対象6操作以外の構文と結果は変更しない。"}
 "D-04": {title:"ヘルプと移行案内を揃える", satisfies:["R-04"], text:"runtime/cli/catalog.py の6操作の Preconditions と例を更新。--by はその呼出しを実行した者。親 add の agent 例には --title、--role、--kind、本文、--reply-to、--effort を含め、子は --parent と --title と主体を使う。assets/spec_dock/docs と assets/install_root/.agents/skills/spec-dock を先に修正し static-inventory.json を同期。全例で実行者を示し、対応6操作ではエージェントは端末でも毎回明示、collect と読取には付けない。"}
}
compatibility: "警告だけでは読み飛ばされ誤記録が残る。全面必須は本人の短い入力を壊す。環境による自動判定は端末の共有・継承で誤る。そこで実行条件で明示を要求する。人も --yes やパイプ、JSON 利用時は --by human を足す。既存スクリプトは新 CLI 導入前に明示へ移す。旧 CLI も6操作で明示値を受け取れる。"
risks: ["擬似端末でフラグなしのエージェント、虚偽の明示値は検出できない。skill・help で補う。過去の記録から実行者は復元できない。"]
