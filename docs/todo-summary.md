# 人のタスクをまとめる

個別に回答・完了するタスクを、リポジトリをまたいで順番に並べる。まとめ自体には回答や期限を記録しない。

## 保存と互換性

カタログ直下の `summaries/s-xxxx.json` に保存する。ID はファイル名で、内容は次の形とする。

```json
{"title":"公開の準備","purpose":"公開前の確認を順に進める。","entries":[{"number":1,"repo":"github.com/example/project","id":"t-2345"}]}
```

既存の `todos/` から分離し、0.9.23・0.9.24 のタスク走査と保存に影響させない。既存の checklist と子は引き続き操作できる。新規の手順は本文の `:::steps` に書く。

## CLI

- `todo summary create --title TITLE --purpose TEXT --entry 1=t-2345 --by agent --role worker --json`
- `todo summary edit ID` は題名・目的の変更、`--add 2=github.com/example/project#t-3456`、`--remove t-2345`、`--move 1=t-3456` に対応する。書き込みの本人・役割指定は作成と共通。
- `todo summary show ID` と `todo summary list` は読み取り専用で `--json` に対応する。
- 同番号は並行可能。所属先は最大一つ、まとめの入れ子は一段まで。登録済みの読めるカタログを追加時と `todo check` で検査する。

## Dashboard 向けの読み取り契約

まとめは保存項目と `repo`、`id`、`next`（未完の最小番号の参照配列）、`remaining`、`total`（直接の項目数）、`due`（未完の最短期限、なければ null）、`closed` を返す。各項目の `status` は open、done、cancelled、unknown。読めない参照は remaining に含めて closed を妨げ、unknown 配列に分ける。next は読める未完項目だけから選び、子のまとめはそのまま示す。子の次のタスクは子で見る。canonical 保存は summaries/ もコミット・push し、復元・競合コピーの対象にする。空のまとめは閉じない。

タスクの derived 内の `display_group` は「決める」「確認」「作業」。旧形式は `legacy_checklist` で区別する。`list_group` は「今日まで・仕事が止まっている」「今週」「急がない」の順。日本時間で今日までの期限か開いた Scope を止めるものを先頭にし、今日から6日後までを次に置く。
