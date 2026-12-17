package spec

current: "runtime/application/todo_commands.py の update_todo は None を未指定として除外し、--option は KEY=TEXT だけを受ける。空配列や明示的な null を渡せない。"
design: {
	"D-01": {title: "update にだけ引数なしの解除を追加", satisfies: ["R-01", "R-02", "F-01"], text: "src/spec_dock/runtime/cli/catalog.py の todo update に _flag で --clear-options と --clear-recommendation を追加。反復は1回と同じ。前者は推奨の参照先もなくなるため両欄解除。--option と前者の併用は _invalid の options、--recommend 又は --reason といずれかの解除は recommendation のエラー。両競合なら options を先に検出。順序・空値に依存せず、既存の値変換より前に検査。後者と --option だけなら併用可。子の制限を先に適用し subtask で拒否。_UPDATE_TASK_ONLY の既存判定は False も指定と扱うので、解除は別途真の時だけ判定する。"}
	"D-02": {title: "1回の更新として確定", satisfies: ["R-01", "R-02", "R-03", "F-02", "F-03"], text: "update_todo の build で未指定を除いた changes に前者なら options=[]、どちらかなら recommendation=None をキー付きで明示する。空値の事前除去や保存後の再編集をしない。changes のキーで check_decision を立てる既存処理から domain/todo_record.py の transition に渡す。pending は同値でも拒否、collected は親の title/body/kind/options/recommendation の実差分で拒否（閉鎖・再開後を含む）。その後、実差分または note があれば履歴を構成。同値でも解除指定は require_valid で更新後の decide の本文・異なる2案以上・有効な推奨と理由を検査。人・agent、旧記録、全状態で同じ。現行 resolution.choice の整合性も検査し、過去の reopened 履歴は変更しない。通常の _write、ロック、スナップショット照合、公開、診断、JSON とテキスト表示を再利用。"}
	"D-03": {title: "入口と配布資料を揃える", satisfies: ["R-04"], text: "catalog の usage と preconditions、src/spec_dock/assets 配下の spec_dock/docs/todo.md、reference_cli.md の C65、install_root/.agents/skills/spec-dock/SKILL.md を更新。static-inventory.json の対象3件の SHA-256 を更新し旧値を known_old_sha256 に保持。使い捨ての配布先で確認し、既存の利用先は更新しない。"}
}
compatibility: "specdock.todo/v1 の既存値を使用。自動移行なし。--option='' や空の推奨対は解除の別名にしない。新指定を旧 CLI に渡すと USAGE_ERROR になる。"
