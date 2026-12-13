---
種別: レポート（Issue）
ID: "iss-00731"
関連GitHub: ["#731"]
最終更新: "2026-12-13"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

## Outcome

**推奨は (f)「統括が完了まで追う手順 (e) ＋ 独立した読み取り専用の照合 (d)」**。マージを「完了条件を確かめる時点」にする。条件がすべて揃った Issue はその場で担当が `work finish` まで進める。後続の開始条件は今のままにする。本人がマージする場合も、後から本人がもう一度指示する必要をなくす。

10件とも関連 PR のマージ後に Issue が開いている時間があった。一方、SpecDock #715 には最初のマージ後にも修正 PR がある。マージだけで前提を満たす扱いにすると、確認が残る仕事まで後続を通してしまう。統括への注意書きだけでも、本人が後でマージしたときやセッション終了時に取りこぼす。この両方に対処する。

### 6案の比較

| 案 | 効く場面と利点 | 失敗する場面、費用と判断 |
|---|---|---|
| (a) 最終 PR に closing keyword | GitHub 側だけで、人・エージェントのどちらがマージしても即時に閉じられる。追加の Actions 用秘密は不要。 | 途中の PR、手動リンク、コミット文でも早く閉じ得る。実機・本番確認や report が残る場合は不可。CUE 検査、保存待ち、ラベル・選択解除を経ない。PR なしには効かない。既定の Refs 規則の改定も必要。将来、マージ前に全条件を保証できる範囲だけ再検討。 |
| (b) Actions でマージ後に処理 | 常駐の統括がいなくてもイベントを受け取れる。人によるマージの通知に向く。 | 単に API で閉じると (a) と同じ。runner の CLI は作業 PC の未同期原稿や直接選択を扱えず、canonical の書込・同期環境も必要。複数 PR の最終性や本番受入はイベントから分からず、PR なしも対象外。fork、権限不足、重複・欠落の対策が各 repo で要る。まず通知に限定。 |
| (c) マージ済み関連 PR で依存を満たす | 必要条件がコード統合だけなら、Issue を開いたまま次へ進める。 | Issue は未完のまま。途中 PR、単なる言及、再 open、revert、report 未保存でも開始する危険。PR なしは従来経路が必要。別 repo の閲覧権限、キャッシュ鮮度、API 費用と全表示の整合が課題。必要なら統合と本番確認を別 Issue に分け、後続が本当に必要とする方に依存させる。 |
| (d) 検知・警告 | 誤って閉じず、過去分や人のマージも再発見できる。読み取り権限から始められる。 | 単独では依存を解消しない。途中 PR と意図した保留は警告疲れを招く。PR なしは成果受領記録、選択・未保存は作業 PC の照合が別途必要。 |
| (e) マージ後の手順に追加 | 担当が受入条件と report を確認し、今の CLI の安全策を利用できる。新しい bot 権限は不要。 | エージェントのマージ直後には強いが、本人の後日マージ、担当離脱、別 PC で抜ける。PR なしは成果受領を契機とする。 |
| (f) (e) ＋ (d) | 即時処理と再発見を分担。複数 PR・検証待ち・分析にも同じ受入判断を使える。 | 責任者、次回確認時刻、照合の実行機会が必要。観測不能を正常扱いせず、未処理が残れば担当へ戻す。追加の書込権限は不要。 |

### 導入の順序（提案。今回の変更対象外）

1. **まず運用だけで試す。** SpecDock で統括（対話なら進行担当）を完了確認の責任者に固定し、PR を渡す前に Issue の完全な URL、必要な PR 群と最終候補、残条件、作業 PC・worktree、実行担当、次回確認時刻を引継ぎに残す。担当交代時にも読める記録にする。マージ権限は変えない。エージェントは CI 通過後、実際のマージを確認して続行。本人がマージする場合は統括が引継ぎを保持し、次の巡回で確認する。PR なしは成果の受領を契機にする。
2. **受入と処理を分ける。** PR 番号・対象 repo・base・マージ SHA、必要な全 PR、計画の受入条件、実機・本番結果、必要な canonical report の記入を照合する。「開いた PR がゼロ」だけでは未作成の後続を除けない。未了なら理由・担当・期限を残し open 維持。再 open や差し戻しは過去のマージで再完了しない。要件が揃ったら元の作業環境で対象を再確認し、`spec-dock work finish <ID> --yes --json`。直接選択がその対象なら `--expect-current <ID>` で競合も検出できる。元環境が消えた場合は別 PC の未同期分と所有者を確かめるまで保留。
3. **同じ試行で独立に棚卸しする。** 統括の起動・引継ぎ・終了時と後続が止まった時に、作業一覧と GitHub の最新状態を読み直す。①マージ済み＋open、②completed＋進行中ラベルや元 worktree の選択残り、③成果受領済み＋open、④権限不足・情報不足を分ける。Refs・ブランチ名は候補抽出だけに使う。repo と Issue 番号でまとめ、保留中は期限まで再通知を抑え、期限超過は代行担当に戻す。終了済みセッションに依存しないよう次の統括が一覧を引き取る。誰も起動しない間の遅延は残る。
4. **数を測ってから別 Issue で自動化。** 人がマージする Product でも同意を得て試し、対象数、受入済みなのに翌巡回まで残った数、マージから close までの時間、誤警告・誤解除・観測不能数を記録する。誤解除があれば拡大を止め、再 open 要否と既に始まった後続を点検。読み取り専用の専用一覧とダッシュボード表示を優先し、無人時間が問題なら定期照合や (b) の通知で補う。Business・Product は各 repo の責任者、既定ブランチ、閲覧範囲、マージ規則を登録した所から個別導入。共通 skill、配布 CLI、各 repo の workflow は別々の変更。停止時は手順と手動照合に戻せる。

## Verification

### 何が起きたか

2026-12-13 に GitHub の PR 本文・base・mergedAt、Issue の状態・close/reopen 履歴を照合。表は [taikyohiyou_project](https://github.com/chemitaro/taikyohiyou_project) の日本時間。全 PR で本文に該当する Refs があり、現在の既定ブランチ develop が取り込み先。右列は照会時（同日22時01分頃）の観測で、現在値を保証しない。

| Issue | PR | マージ月日・時分 | Issue の完了時刻 |
|---|---|---|---|
| #2589 | #2597 | 12/12 21:58 | 12/13 21:56 |
| #2599 | #2602 | 12/12 11:02 | 12/13 21:58 |
| #2600 | #2601 | 12/12 11:02 | 12/13 22:00 |
| #2473 | #2612 | 12/12 21:45 | open |
| #2474 | #2607 | 12/13 01:21 | open |
| #2398 | #2626 | 12/13 09:26 | open |
| #2476 | #2628 | 12/13 14:12 | open |
| #2479 | #2613 | 12/13 21:51 | open |
| #2629 | #2631 | 12/13 14:26 | open |
| #2630 | #2635 | 12/13 16:07 | open |

- 21:52 には10件が同時に該当。最短の例はマージ直後で、全件が忘れだったとは判定できない。[#2631](https://github.com/chemitaro/taikyohiyou_project/pull/2631) は実機への配布を別保守と明記。未実施という語だけで保留とも決められない。
- [#2590](https://github.com/chemitaro/taikyohiyou_project/issues/2590) の blocked_by に #2589 が12/11から存在。[#2627](https://github.com/chemitaro/taikyohiyou_project/pull/2627) は12/13 00:49 作成、21:57 マージ。#2589 完了まで約24時間のずれがあり、PR 作成済みでも前提 open なら判定は止まる。当時の READINESS_BLOCKED は依頼元の報告で、過去の端末ログの再現ではない。
- [SpecDock #715](https://github.com/chemitaro/spec-dock/issues/715) は #728 が18:40、追加修正 #730 が21:31 にマージ、21:34 に completed。[company-os #29](https://github.com/chemitaro/company-os/issues/29) は別 repo の [agents #23](https://github.com/chemitaro/agents/pull/23) が18:40 にマージ、21:35 に completed。手作業の経緯は依頼元報告。GitHub の時刻や同一アカウントだけで、誰がどの CLI を使ったかは断定できない。

### 現行の判定と手順

基準は SpecDock の `b8f279b0b7acc7112f5917fcb161ddcc7af7d277`、外部 CLI の help と手元の skill。以下の実装パスは `src/spec_dock/runtime/` から。

- `application/canonical_work.py:690–849,915–1089`。finish は対象と直接選択を読み、種類、状態、子孫を検査。子孫は completed または not-planned なら終結済みだが、対象自身の not-planned は再 open が必要。開いた CUE Scope の検査エラーは停止。Markdown 等は対象外。対象と子孫の未保存分をまとめ、同期とリモートへの反映を最大180秒待ち、再読する。保留・未確認なら閉じない。dry-run は保存完了の証明にならない。
- GitHub Issue を closed / completed にし、`spec-dock:in-progress` を外す。start 時の assignee は外さない。この worktree で捕捉した対象または子孫の直接選択だけを解除し、リンクを戻す。ブランチは維持。対象外の選択や他 PC はそのまま。ラベル失敗は警告、選択解除失敗は completed でも partial になり得る。既に completed なら再 close を省き、CUE エラーは警告になっても保存確認やラベル処理は残る。先に GitHub で閉じると検査の効き方まで変わる。
- `spec-dock/docs/authoring/report.md` のとおり report の充実度は完了条件として機械判定しない。finish は PR、実機受入、report の本文を作成・保証しない。担当が必要な結果を先に書き、保存対象に含める。
- `application/canonical_scope_read.py:133–180` と `canonical_work.py:285` は `domain/canonical_readiness.py:evaluate_readiness` を共有。自身と祖先は open、そこから継承する前提 Scope は `domain/lifecycle.py:observe_github_state` で closed かつ理由 completed が必要。not_planned や理由不明は不可。同じ repo の非 Scope の外部依存は open の間ブロック。情報欠落・異常も ready にしない。表示が DOING でも ready は別判定。PR や report を見ない。古い観測を疑うときは `spec-dock dependency check <後続ID> --source github --json` で他の blocker も確認する。
- `~/.agents/skills/github-pr-creator/SKILL.md` の Workflow 4 と Boundaries は Refs を指示し、自動 close を禁止。作成権限の範囲を守り完了判断を分離するためと読めるが、制定理由自体は明記されていない。`coding-task/references/merge.md` §§1–5 は、許可された統括・対話担当のマージ前に github-pr-checks 等を要求。§4 はマージコミット、PR、条件の証跡を状態ファイルと報告に残し、追跡対象の report をマージ後に変更しない。finish の明記はない。schema 4 の canonical report は PR の追跡対象外。追跡対象は変更せず、必要な後日確認を canonical に記録する。本人のマージ権限や strict 等の禁止を変更する提案ではない。
- 現行の `todo check` は ToDo ファイル検査、`canonical status` は保存・リンク等の診断。どちらも通常の実行でマージを照合しない。既存のローカル検査に無断でネットワーク要件を足さない。

### GitHub 一次資料と外部分析

- [PR と Issue のリンク](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/linking-a-pull-request-to-an-issue) と [自動 close 設定](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/managing-repository-settings/managing-auto-closing-issues)。既定ブランチ宛て PR の説明の Closes 等や手動リンク、既定ブランチに入るコミット文を区別。別 repo は owner/repo#番号で明示。Refs は closing keyword ではない。設定は変更可能。各 repo の設定や自動 close 後の reason は今回実験していない。
- [イベント](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#running-your-pull_request-workflow-when-a-pull-request-merges) は pull_request の types を closed にし、merged == true を確認。単なる close を除外し、base、対象、マージ結果を再照合。情報が取れなければ更新しない。[GITHUB_TOKEN](https://docs.github.com/en/actions/concepts/security/github_token) は workflow 所属 repo に限定。[Issue 更新](https://docs.github.com/en/rest/issues/issues#update-an-issue) は issues: write、照合は必要な pull-requests: read 等、canonical push まで行うなら別に contents: write とブランチ規則の確認が必要。fork PR は原則読み取りのみで通常の secrets も渡らない。別 repo は対象限定の GitHub App 等の別認証が要る。PR 本文だけを更新対象の根拠にせず、書込権限で未信頼コードを実行しない。
- ChatGPT Use（Latest 選択確認、Extra High 指定・強度の選択証跡は未確認）は「統括に忘れを移すだけ」「close 後の部分失敗」を指摘。実装の順序と照合し、独立の棚卸しと二種類の漏れを採用。公開仕様の Deep Research は起動せず通常回答を同一会話から回収。公式文書を直接確認した。
- Gemini Task（Neon 選択、Desktop Commander 接続確認、分析のみ）は最終 PR、再 open、別端末、PR なしの受領を指摘。依存一覧の構造と実際の判定関数を分けて確認した。「既 close なら解放のみ」は保存確認・ラベル処理も残るため修正。どちらの助言も採否の決定ではない。

## Residual Risks / Follow-ups

### 本人が決める点

| 選択 | 推奨 |
|---|---|
| 全マージ即完了／明示した最終 PR だけ自動／受入後に finish | 当面は受入後。マージが最後の条件ならその場で実行。 |
| 本人が後処理／各担当に任せる／統括が回収まで追う | 統括が追い、作業環境の担当が実行。本人マージでも同じ。 |
| 依存を PR 統合で解除／completed を維持 | completed 維持。統合だけ必要な場合は作業を分割。 |
| 手動巡回のみ／専用の読み取り一覧／Actions に書込も許す | 手動試行から一覧へ。まず翌巡回で未処理を拾い、無人時間の許容幅を測る。 |
| 一括適用／repo ごとに参加 | SpecDock、本人マージの Product、別 repo をまたぐ Business の順に個別合意。 |

分析だけを完了対象とする。未決定の運用・実装は本人判断後に別 Issue で扱う。今回、他の Issue の解消、コード・ワークフロー・設定変更、実環境の自動 close 試験は行っていない。
