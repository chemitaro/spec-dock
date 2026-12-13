---
種別: レポート（Issue）
ID: "iss-00734"
関連GitHub: ["#734"]
最終更新: "2026-12-14"
依存: ["requirement.cue", "design.cue", "plan.cue"]
---

# Result Summary

詳細: [Report Guide](../../../docs/authoring/report.md)

## Outcome

統括は R-01〜R-03 の実測を受け、iss-00735 以降へ進むことを採択した（msg_d1549d81e2c1）。既定 develop・自動クローズ有効の条件で、本文と手動リンクはどちらも1件として取得でき、マージで対象が closed/completed になった。公開定義の SHA 固定呼出に成功し、限定した GITHUB_TOKEN で依存・祖先・関連付け・仕様の読取、ラベル操作、別 PR の現 HEAD への投稿ができた。赤から緑への変化を同じ PR の画面で確認した。

後続の仕様と実装で扱う論点は次の3点。

1. コミットメッセージだけの `Fixes #5` で Issue が閉じた。マージ前の `closingIssuesReferences` は空だったため、コミットの閉鎖指示も別に検査する。
2. 本文変更直後の `closingIssuesReferences` は変更前の値を返すことがある。今回の再照会では4〜5秒後に新しい値を確認した。固定時間で反映を保証せず、不整合時の再確認を扱う。
3. 月換算1,310分は想定した無料枠2,000分の65.5%。1回2分で2,620分に達し、枠を超える。製品版の実行時間と既存利用分を含め、導入前に再評価する。

## Verification

### R-01 / T-01　事前確認と初期状態

時刻は UTC。2026-12-13 に外部 CLI 0.9.15 で `spec-dock canonical link`、`spec-dock work start iss-00734 --base main` を実行。直接選択は iss-00734、ブランチは iss-00734、HEAD は Phase A と同じ。開始前の CUE 3件は末尾の SHA-256 と一致。設定変更なし。

- 本人の許可「許可します。実施してください。」を含む依頼 ctx_100f8ca68508 に基づき、検証先変更前に統括に質問 msg_d76245781586、回答 msg_6c497c753108 で承認。両方とも事前の `gh repo view` で未解決。`gh api user` は chemitaro、User、plan=null。Free は統括指定の比較条件で、実際の契約・残枠の確認には使えない。
- private の合成データ、既定 develop、自動クローズ切替・復元、親子・依存、ラベル、PR 編集・試験マージ、再開、dispatch・イベント・別 HEAD への投稿と、public の無害な再利用定義を対象とした。合計 Linux 30分以内、各 job 上限1分。月換算は10件 ×（100イベント＋31日）と2,000分を比較。画面操作は統括。証跡取得後または中断時に作成時 ID を照合し、この2件だけを削除。権限不足は統括へ返す。
- `gh api -X POST user/repos -f name=specdock-merge-gate-probe -F private=true -F auto_init=true` で 14:46:18 に chemitaro/specdock-merge-gate-probe（ID 1495138596）を作成。main の改名は HTTP 403。`gh api repos/chemitaro/specdock-merge-gate-probe/git/refs -f ref=refs/heads/develop -f sha=3111f8a2097ecaf178ac0604fbc2ee582a7d2d4a` で main と同じ位置に作成。既定変更の PATCH と GET actions/permissions、actions/permissions/workflow は HTTP 403。
- 同じ POST で name=specdock-reusable-probe、private=false、auto_init=false として 14:46:52 に chemitaro/specdock-reusable-probe（ID 1495139197）を作成。`gh api -X PUT repos/chemitaro/specdock-reusable-probe/contents/.github/workflows/probe.yml --input -` で workflow_call、permissions 空、ubuntu-latest、1分制限、true のみを登録。main の commit は `8565a6c3cad7b1bca45cf6e59dc4c39b83e726b1`。`gh api repos/chemitaro/specdock-reusable-probe/git/trees/8565a6c3cad7b1bca45cf6e59dc4c39b83e726b1?recursive=1` の唯一の blob は承認済み `773cae362214ee1606fc3070462bb9cbc2368afe`。
- 14:47:12 から `gh api repos/{owner}/{repo}`、同 branches、actions/runs を再照会。順に private/main（develop 作成済み）、public/main、実行各0件。

- 統括の画面記録 msg_8e1bba3e905d で private の既定を develop に変更。14:49:05 に API で ID、private、develop を確認。自動クローズは初期オン、Actions は Allow all actions and reusable workflows、SHA 強制と fork PR 実行はオフ、既定の workflow 権限は contents/packages 読取、PR 作成・承認はオフ、Access は Not accessible。Actions 設定は変更なし。上記公開 commit の固定呼出は同回答で承認済み。S-01 完了。

### R-02 / T-02　関連付け、マージ、再開

以下は 2026-12-13 UTC。以降の `R` は `chemitaro/specdock-merge-gate-probe`。PR 画面は `https://github.com/chemitaro/specdock-merge-gate-probe/pull/<番号>`。検証はすべて使い捨ての合成データ。例外・競合等の製品判定は実装していない。

- `gh api repos/$R/issues -f title="Probe $case"` で #1〜10、`POST git/refs` と `PUT contents/<case>.txt` で検証枝とコミット、`POST pulls` で #11〜20 を作成。#13 には POST labels と POST issues/13/labels で spec-dock:no-close を設定。
- `gh api graphql -f query='query{repository(owner:"chemitaro",name:"specdock-merge-gate-probe"){databaseId pullRequest(number:12){state baseRefName headRefOid body closingIssuesReferences(first:100,excludeUserLinked:false){totalCount pageInfo{hasNextPage} nodes{repository{databaseId} number state}} manual:closingIssuesReferences(first:100,userLinkedOnly:true){totalCount pageInfo{hasNextPage} nodes{number}}}}}'` を各番号で照合。全件が1ページ、hasNextPage=false、件数一致、全参照先の repository.databaseId=1495138596。C は全件、手動は manual。14:50:27 時点で #12 は両方空。統括の画面記録 msg_5a9166f8e7a2 で #12 の Development は None yet から歯車で同じリポジトリの Probe manual だけを選択、再表示で1件。本文は空のまま。14:52:12 の API と各画面を下表に照合。
- `gh api -X PUT repos/$R/pulls/$n/merge -f sha=$head -f merge_method=merge` 直前にも C を確認。`gh api repos/$R/pulls/$n` の merged_at、`gh api repos/$R/issues/$i` の state、state_reason、closed_at、同 /events の closed、reopened を取得。既定宛ては develop。時刻の左がマージ、右が Issue の closed イベント。open の初期理由は null。

|PR・入力|C / 手動|Development|時刻・Issue 結果|マージ SHA|
|---|---|---|---|---|
|#11 本文 Closes #1|1 / 空|Probe body|14:52:16 → 14:52:17 closed/completed|fa725930377128c3f6db4edf02e3b541d31fe0ea|
|#12 手動のみ|2 / 2|Probe manual|14:52:20 → 14:52:21 closed/completed|4d20cc4bb0f49cc9fffac1e765c4fd65edb287f8|
|#13 例外 Refs #3|空 / 空|なし|14:52:23 → 14:52:46 も #3 open|449efbc5cfffcccc7e7a8ba15fc68a373e4471b0|
|#15 コミットのみ Fixes #5|空 / 空|なし|14:52:27 → 14:52:28 closed/completed。closed.commit_id は 0f93dbad8110766f87c9cfb2ca0da69d96699889|ce3386fd33d5be612dbf6e6c851cd93386a2e4a9|
|#16 非既定 main 宛て Closes #6|空 / 空|なし|14:52:30 → 14:52:47 も #6 open|f7e3c81bbcf6134bdb286e28a03f5f6ff0f6fba7|
|#17、#18 競合 Closes #3|各3 / 空|両方 Probe exception|両方 OPEN を確認後 PATCH pulls で未マージ close|両方 merged_at=null|

- #11 の本文を `gh api -X PATCH repos/$R/pulls/11 -f body=...` で2周変更。2周目は 14:50:40 に Closes #6 でも C=[1]、14:50:45 に [6]。14:50:46 に本文空でも [6]、14:50:50 に空。14:50:52 に Closes #1 でも空、14:50:56 に [1]。本文と C の反映に時間差があり、即時の結果だけでは判定を誤り得る。これは待ち時間の上限を示さない。
- 14:52:44 に `gh api -X PATCH repos/$R/issues/1 -f state=open` で #1 が open/reopened、closed_at=null、reopened イベントあり。14:52:45 に #11 は MERGED のまま C=[1 OPEN]。#12 は MERGED、C=[2 CLOSED]。ここまで workflow 未設置、実行0件。

- #14 の対照。統括の画面記録 msg_95cadff3298c で自動クローズのみオフ（issues_auto_close が checked=false）、Development は Probe disabled のまま。14:53:59 に本文 Closes #4、C=[4 OPEN]、手動なし。14:54:01 に develop にマージ（`48b0c0c0a1f6e9e6c94a0f647c637873eb5061a2`）。14:54:03 と 14:54:15 に #4 は open/null、closed イベントなし。14:54:16 に MERGED かつ C=[4 OPEN]。統括が同設定を初期オンに復元、再表示で checked=true（msg_4ebd33779ea6）。14:54:53 にも #4 は open/null。関連付けだけでは完了を保証できない。
- 同回答の画面記録と 14:54:54 の API で #19 は Probe dependent（C=[10]）、#20 は Probe blocker（C=[7]）、ともに手動なしを確認。

### R-03 / T-03　権限、別 PR の現 HEAD、時間

2026-12-13 UTC。各 run の URL は下表の ID にリンクした。削除後も判定を追えるよう観測値を本文に残す。

1. `gh api repos/$R/issues/{親}/sub_issues -F sub_issue_id={子のDB番号}` で #8 → #9 → #10 の親子関係、`gh api repos/$R/issues/{9または10}/dependencies/blocked_by -F issue_id=6982040408` で両方に #7 の依存を作成。GET で #8 は空、#9 と #10 は [7]。POST git/refs と PUT contents で spec-dock/canonical に合成ファイル `00000-00999/iss-00010/requirement.md` を作成。
2. develop に PUT contents/.github/workflows/{call,deny,gate}.yml で3定義を置いた。個別 commit は順に `314dfd9277b8bd0e20ef061135bb1baa575347f3`、`c041005dca6957428daa8fe54d1081b8a8791408`、`db3680642b2c16fa6a3d559d11631b62c3c04427`。最後の SHA で `gh api repos/$R/actions/workflows/{ファイル名}/dispatches -f ref=develop` を各1回実行。すべて Linux、各1 job、timeout-minutes=1。公開側と権限不足の対照は permissions 空。公開定義は何もせず、private 側の独立した gate で権限を実測した。追加秘密、PR の checkout、外部 Action なし。
3. `gh run view $id -R "$R" --json jobs,conclusion,url`、`gh api repos/$R/actions/runs/$id` と同 /timing、/jobs、`gh api repos/$R/actions/jobs/$job/logs` の必要箇所を照合。call の referenced_workflows.sha は承認済み `8565a6c3cad7b1bca45cf6e59dc4c39b83e726b1`。deny は statuses 書込 POST が HTTP 403、対照用の status は増えなかった。
4. gate のログの付与権限は Contents read、PullRequests read、Issues write、Statuses write。各回とも GITHUB_TOKEN で GraphQL により #19 の C=[10]（同一 repo、全1件）、#10.parent=#9、#9.parent=#8、#9 と #10 の blockedBy=[7]、#8 は0件を確認。REST の blocked_by も順に #8=[]、#9=[7]、#10=[7]。#7 は閉じても辺が残り、状態が OPEN → CLOSED → OPEN → CLOSED に変化。GET git/ref/heads/spec-dock/canonical で取得した `5b9dd112804d8d1ee2561b471a10b1d2bb18ee9a` に固定した GET contents で本文が Synthetic probe 10 と一致。
5. 同トークンで POST labels により spec-dock:no-close-probe と spec-dock:in-progress を新規作成、後者を #7 に付与（14:56:28）。既存の例外用ラベルは #13 で使用済みのため試験名を分けた。#20（HEAD `6ebe67a8377a244212996efcd430670013ffa88d`）を14:57:41 にマージし、develop は `14e3ff87f9bd8f9012d323e0780d5e0d63e52068`。#7 は closed/completed、closed_at=14:57:42、closed イベント 14:57:43。issues: closed の job が状態を読み、DELETE issues/7/labels/spec-dock%3Ain-progress で除去、14:57:52 に unlabeled。再開後も再付与なし。
6. 各 gate は GET pulls/19 で現 HEAD `c51cc35defea706423f19aa7d46fe006e6fe0de7` を再取得し GraphQL と照合。GITHUB_SHA と異なるこの HEAD へ POST statuses/{sha} で context=spec-dock/pr-gate、target_url=各 run の URL を設定。`gh api repos/$R/commits/$sha/statuses` で pending と確定値の計8件を照合。全 run 自体の conclusion は success。

|run / job ID|起動|job 開始〜終了 UTC|秒 / 切上分|観測結果（時刻 UTC）|
|---|---|---|---|---|
|[49124494678](https://github.com/chemitaro/specdock-merge-gate-probe/actions/runs/49124494678) / 151113073839|dispatch call|14:56:22〜14:56:24|2 / 1|call / probe 成功|
|[49124497306](https://github.com/chemitaro/specdock-merge-gate-probe/actions/runs/49124497306) / 151113074513|dispatch deny|14:56:22〜14:56:24|2 / 1|14:56:23 HTTP 403|
|[49124499904](https://github.com/chemitaro/specdock-merge-gate-probe/actions/runs/49124499904) / 151113075782|dispatch gate|14:56:23〜14:56:32|9 / 1|14:56:30 pending → 同秒 failure|
|[49124640850](https://github.com/chemitaro/specdock-merge-gate-probe/actions/runs/49124640850) / 151113520682|issues closed|14:57:47〜14:57:56|9 / 1|14:57:53 pending → 14:57:54 success|
|[49124732515](https://github.com/chemitaro/specdock-merge-gate-probe/actions/runs/49124732515) / 151113817339|issues reopened|14:58:42〜14:58:48|6 / 1|14:58:46 pending → 14:58:47 failure|
|[49124776579](https://github.com/chemitaro/specdock-merge-gate-probe/actions/runs/49124776579) / 151113958799|issues closed|14:59:09〜14:59:18|9 / 1|14:59:15 pending → 14:59:16 success|

- 統括による #19 の画面確認（msg_c1e970e197ff、msg_b46147f2c1ad）。マージ欄は All checks have failed / 1 failing check（赤の×、49124499904）から All checks have passed / 1 successful check（緑、49124640850）に変化。各1件の spec-dock/pr-gate のリンク先は上表と一致し、最新コミット行の印も変化。両方とも Checks 0 で、赤でもマージボタンは有効。
- その後 `gh api -X PATCH repos/$R/issues/7 -f state=open`、同 `-f state=closed -f state_reason=completed` で 14:58:38 に再開、14:59:04 に再完了。最後の2行はログと API で確認。全 issues 実行の GITHUB_SHA は #20 のマージ SHA。
- job 合計37秒。/timing の run_duration_ms は表順に 9000、7000、13000、11000、8000、12000。billable.UBUNTU.total_ms は全て0で確定請求量は判断できない。統括指定の job 実測秒を各分単位で切り上げる方法で **6分 / 上限30分**。14:59:43 時点で private 6件、public 側0件。1回1 job、1分換算なら **10 ×（100＋31）× 1 = 1,310分/月**。指定の2,000分に対し65.5%、差690分。ほかの用途を含む実残枠は未確認。毎回2分なら2,620分で超過するため、製品版の所要時間は再測定する。

### 後始末

14:59:43 UTC に `gh repo view` と `gh api repos/{owner}/{repo}` で両方の作成時 ID・公開範囲・作成時刻を再照合。実行中の job なし。ホストが `gh repo delete --help` を含むコマンドを「リポジトリ削除は不可逆なため禁止。」として実行前に拒否。担当から統括に両対象を返した（msg_427840c288f4）。統括が作成時の ID 1495138596、1495139197 を照合して `gh repo delete` を試行したところ HTTP 403（Resource not accessible by personal access token）。画面では本人確認が必要となった（msg_d1549d81e2c1）。認証と権限は変更していない。

本人の最新指示（統括からの引継ぎ msg_fcb6c7b6a5c0）により、当初の削除予定を取り消し、**2件ともそのまま残した**。統括は本人確認画面で操作を止め、画面からの削除は実行していない。

> リポジトリの削除は良いです。そのまま残置してください。

2026-12-13 15:29:29 UTC（12月14日 00:29:29 JST）から両方を `gh repo view "$repo" --json id,nameWithOwner,visibility,defaultBranchRef,url` で事後照合。両件とも存在し、GraphQL の id が `gh api repos/$repo` の node_id と一致、数値 ID は作成時と一致した。`gh api repos/$repo/actions/runs --jq .total_count` でも実行数に増加なし。

|残したリポジトリ|公開範囲|既定|数値 ID|ノード ID|実行数|
|---|---|---|---|---|---|
|[chemitaro/specdock-merge-gate-probe](https://github.com/chemitaro/specdock-merge-gate-probe)|PRIVATE|develop|1495138596|`R_kgDOWR4BJA`|6|
|[chemitaro/specdock-reusable-probe](https://github.com/chemitaro/specdock-reusable-probe)|PUBLIC|main|1495139197|`R_kgDOWR4DfQ`|0|

private 側には合成データ、PR、ログ、手動起動と Issue の完了・再開で動く定義が残る。定期実行は設定していない。公開側には無害な再利用定義だけが残る。

## Residual Risks / Follow-ups

- #735 は本文と手動を同じ集合で扱い、競合、コミットのみの閉鎖、本文変更後の反映遅延を考慮する。#736 は現 HEAD の status と run の成功を区別し、マージ欄と対象 URL を照合する。#737 は dispatch の受付と完了を分ける。
- #738 は自動クローズ無効時と再開後に MERGED かつ open が生じる点を監査に反映する。#739 では実際の一体化した workflow で再測定し、設定と既存利用分を含む予算を確認する。ここでは実製品の検査や全 PR 走査の性能、利用先の設定、契約・請求額を検証していない。


## レビュー記録

2026-12-13 に epic-00733 の Phase A で一括レビューに合格。開始時点と検証時点の main は `b8f279b0b7acc7112f5917fcb161ddcc7af7d277`。正本は下の SHA-256 で固定し、自動保存を使用。8 Scope の scope check はエラー・警告ともにゼロ。

- 合否担当の第2回は `.workbench/spec-review/epic-00733/round-2.json`。exit 0、P0〜P3 各0件。
- 追加担当の第2回は `.workbench/spec-review/epic-00733/secondary/round-2.json`。exit 0、P0/P1 各0件、P2 2件、P3 0件。
- 第1回の追加 P1 は例外 PR の Epic・Initiative 識別漏れ。判定表と検査条件を修正し両担当が解消を確認。第1回を含む P2 は重複を除き3件（非既定宛ての定義、投稿直前のタイトル・本文照合、再発時の増分監査）。記録のみ。
- 両担当とも --resume を指定。合否担当は前セッションを取得できず review-run が同じモデルで指摘を引き継いで新規実行。追加担当は再開。両結果を validate-review.py で再確認。
- `.workbench/spec-review/epic-00733/packet.json` の SHA-256 は `f6a49f3518235749dc6c8aab411fefb470fcd89d795ca1df6f065cd6a062f675`。実機確認と製品実装は未実施。

| Scope | 正本 | SHA-256 |
|---|---|---|
| iss-00734 | requirement.cue | `a073956f006531ef14c6c17f45a4fdb3030a6442b5cc8da586c807173b193667` |
| iss-00734 | design.cue | `e6c2700224f614bbbdec37ff5ffb31bb6591cbfe9d00e03b09cba4ab925cd5b4` |
| iss-00734 | plan.cue | `a0a52b932f5d5835fec4a13dea725539ac40162929b89e6cfce82738a98eed93` |
