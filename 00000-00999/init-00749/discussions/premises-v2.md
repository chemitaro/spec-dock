# Milestone の前提の直し（第2版）

- 書いた日：2026-12-15
- 拠りどころ：本人の答え（第1回）`owner-answers-01.md`。事前調査 `investigation.md`（固定点 main `221949d5b`）と前回の資料 `artifacts/milestone-decisions.html` は書き換えない。この文書が両者の前提を上書きする。
- コードの確認：main `3a730c5b0099c1a87b8b7158bee7d566bb42222d`（読み取りだけ）。GitHub は読み取りの `gh api` と公式文書だけ。
- 表記：**[事実]** はコード・公式文書・実測による。**[推測]** はまだ確かめていない。
- 新しい資料：`artifacts/milestone-inheritance.html`（順序の決め方と Q3 の比較・推奨）。

---

## 1. 本人の答えで変わった前提

| # | 前の前提（依頼書・事前調査・前回の資料） | 新しい前提（本人の答え） | 出所 |
|---|---|---|---|
| P1 | Milestone は owner（Initiative か Epic）が所有し、owner ごとに系列を作る（依頼書7.1、調査 B1） | **owner はない。** Milestone は「ある時期・ある単位」の Issue・Epic（場合により Initiative）を入れる箱。系列はリポジトリに1つだけ | Q1 |
| P2 | description の HTML コメントに `owner`・`order` を置く（依頼書7.2、前回 Q1 の推奨） | **description に機械の情報を置かない**（人が書き換えると壊れる）。description は人のための文章だけ | Q1 |
| P3 | 順序は独自の `order`（10, 20, 30…）。期限・番号・作成順から推定しない（依頼書7.3） | **順序は GitHub がもともと持つ情報で決める**（本人の語「GitHub の実行順」）。推奨は期限 `due_on` の早い順（資料の「順序の決め方」の章） | Q1 |
| P4 | order で開始を止めるかは未定（依頼書4.2、前回 Q2） | **止めない。** Milestone は目安・整理術。守らせるのは Issue の依存だけ。先行して実行してよい | Q2 |
| P5 | 親（Epic・Initiative）への直接の付与は警告にし、子に受け継がない（依頼書8章「自動継承を仮定しない」、前回 Q3 の推奨） | **本人の仮案：親に付けた Milestone を、Milestone のない子孫が受け継ぎ、子に付いていれば子が優先する。** 推奨は「最も近い祖先が勝つ受け継ぎと上書き」（資料の「親子での Milestone の付け方」の章） | Q3 |
| P6 | 依頼書8章「直接所属と集計上の所属を区別する」 | **残る。** 直接の所属と、受け継いだ所属（実効の所属）を、表示と数え方で区別する | 依頼書8章（変更なし） |

依頼書の次の文は、本人の後の答えで上書きされた（依頼書は書き換えない）。

- 7.1・7.4・8.1 の owner と系列ごとの検査
- 7.2 の description のメタデータ
- 7.3 「期限などから順序を推定しない」
- 8章 「親の所属が子に自動継承されると仮定しない」（推奨の方式では、明示した規則として受け継ぐ）
- 12.4 「order の昇順で配置」→ 推奨の方式では「期限の昇順で配置」
- 20章 Phase 4 の「必要に応じた後続 Milestone の実行開始制御」は不要になる

## 2. 「統括が決めたこと」の直し

前回の資料の「統括が決めたこと」と事前調査3章の推奨を、P1〜P6 に合わせて直す。

| 前の決めごと | 直し |
|---|---|
| (a) order は表示だけ（A1）、A2（work start の警告）は後で判断 | **A1 で確定。A2 も入れない。** Q2 の答え。矛盾（前の Milestone の Issue が後の Milestone の Issue を待つ）は Roadmap と `milestone check` の注意として見せるだけ。readiness・work start・PR ゲートは変えない。A3・A4（強制）は捨てる |
| (b) owner ごとの別系列（B1）。所属は owner の子孫だけ。親への付与は警告にして数えない | **B1〜B4 はすべて無効。** 系列はリポジトリに1つ。所属の問いは「実効の Milestone の決め方」に置き換わる（資料の「親子での Milestone の付け方」の章） |
| description の HTML コメントの形（`<!-- spec-dock:milestone v1 … -->`） | **捨てる。** 「GitHub の本文に何も置かない」原則（epic-00424 design.md:180,250-251）の例外を作らずに済む |
| 管理外の Milestone（メタデータのないもの）は読むだけ | **区別がなくなる。** リポジトリのすべての Milestone を同じに扱う。Scope の所属が1つもない Milestone は「Scope の所属なし」の印で見せる（リリース用の Milestone か、まだ Issue のない将来の段かは、機械では分からない。資料の問い Q-C） |
| ID は `ms-00007` | **変えない** |
| 進捗は GitHub の値と SpecDock の値を分けて見せる。自動で閉じない | **変えない。** SpecDock の値は「実効の所属」の葉の Scope で数える。GitHub の値は直接の所属だけで、PR を含む。両方を並べる |
| Roadmap の段の計算は Python のドメインで、readiness と同じ前提の集合 | **変えない。** Milestone への配置には実効の Milestone を使う |
| CUE の `deferred` は Phase 4 | **変えない。** キーは Milestone 番号（`ms-00002`）のままでよい |
| Milestone ごとの canonical の仕様書は作らない | **変えない** |

## 3. Issue の案（A1〜A5、B1〜B3）の直し

| 案 | 前の範囲 | 直した範囲 | 大きさ |
|---|---|---|---|
| A1 実測 | description の長さ・HTML コメントの見え方・保存で文字が変わるか・題名の一意性・番号の再利用・push 権限がないときの捨て方 | **縮む。** description の長さ・HTML コメント・空白の保存は不要。残るのは (1) 期限の保存の形（時刻と時差、Web 画面で付けた期限と API の値）、(2) 期限を消せるか（`due_on: null`）、(3) push 権限がないとき黙って捨てられる応答の形、(4) 削除した番号の再利用。A5 の最初の手順に含めてもよい | 小（light） |
| A2 ドメインと検査 | `ms-` の ID、メタデータの解析と生成、系列の異常（order の重複・欠け、owner の欠け・不在・種類違い、版、壊れ、管理外、owner の外の所属、親への割り当て） | **メタデータの解析・生成は不要。系列の検査は別の検査に変わる。** `ms-` の ID、期限による順（同じ日付は同順、期限なしは順序未定）、実効の Milestone の解決（受け継ぎと上書き）、注意の検出：同じ期限、期限なし、閉じた Milestone を実効に持つ open の Scope（持ち越し）、順序に逆らう依存（実効の所属で判定）、スナップショットにない Milestone 番号 | 中→小（standard） |
| A3 スナップショット | `milestone{number}`、Milestone 一覧の問い合わせ、probe、版3、取得の状態 | **ほぼ同じ。** 一覧で読む項目は `number title description state dueOn closedAt createdAt updatedAt url openIssueCount closedIssueCount`。description は表示のためだけに読み、解析しない | 変わらず（strict） |
| A4 読む CLI | `milestone list/show/check`、`scope show/list` に所属 | **同じ構成。** `list` は期限順で、同順・期限なしの印を出す。`show` は直接の所属と受け継いだ所属を分けて出す。`scope show` は直接の Milestone と実効の Milestone（どこから受け継いだか）を出す | 変わらず（standard） |
| A5 書く CLI | `create/edit(--order,--title,--due)/assign/unassign/close/reopen`、`scope create --milestone` | **`--owner` と `--order` が消える。** `create --title --due --description`、`edit --title --due`。`assign` は Epic・Initiative も受ける（受け継ぎの元になる）。dry-run で、受け継ぐ子孫の数と上書きされている子孫を示す。書いた後の確かめ（黙って捨てられた場合）は残る | 中→やや小（strict） |
| B1 段の計算 | 系列の選択、前提の集合、Milestone の中の段、order によるずらし、未詳細の仮の枠、矛盾 | **系列の選択がなくなり、Scope の部分木で絞る形になる。** ずらしは期限の順。同順の Milestone は同じ帯に並べる（互いに並列）。期限なしの Milestone は最後の「順序未定」の帯。配置は実効の Milestone。親（Epic・Initiative）の要約のバーを子孫の範囲から描く | 変わらず（standard） |
| B2 画面 | 一覧、バー、帯、矢印、たたむ・広げる、絞り込み | **足すもの：** 直接と受け継ぎの印、上書きの印、同順・順序未定の帯、GitHub の数と SpecDock の数の並記 | 少し増える（standard） |
| B3 大きい計画 | 仮想の描画、線の切り替え | 変わらず | — |

依存の順は変わらない：`A1 → A2 → A3 → {A4, A5, B1}`、`B1 → B2 (→ B3)`。A1 を A5 に含めるなら `A2 → A3 → {A4, A5, B1}`。

Phase 3（構造グラフへの重ね表示、E-C）には、直接と受け継ぎを区別する印が加わる。Phase 4（E-D）からは「後続 Milestone の実行開始制御」が消える。

## 4. 変わらないこと

- GitHub が構造の唯一の正本。ローカルに Milestone の台帳を持たない（依頼書4.3）。
- 所属の正本は GitHub の Issue の `milestone` 属性（直接の所属）。受け継いだ所属は保存せず、毎回スナップショットから計算する。
- 1つの Issue が持てる Milestone は1つ（GitHub の制約）。
- Milestone は ScopeKind に入れない。
- Milestone を使わないリポジトリの動作は変わらない。Milestone が0件なら、すべての Scope は「未割当」で、readiness・work start・Dashboard の構造グラフは今のまま。

## 5. 未確認のこと

- [推測] Web 画面の Milestone の一覧の既定の並び。2026-12-15 に microsoft/vscode の一覧のページを読むと、期限の遠い順（期限なしが最後）に並んでいたが、番号の降順とも一致していて区別できなかった。並べ替えのメニューは静的な HTML に出ていない。
- [事実] REST の一覧は既定で `sort=due_on`・`direction=asc`（公式文書）。実測では期限なしが**先頭**に来た（vscode の #8・#27・#107）。GraphQL の `orderBy:{field:DUE_DATE, direction:ASC}` も同じ。SpecDock は API の並びに頼らず、自分で並べる（期限なしは最後）。
- [事実] vscode の期限は `2026-12-21T00:00:00Z` のように時刻が0時だった。[推測] Web 画面で付けた期限が別の時刻（例：太平洋時間の0時）で保存される可能性がある。比べるのは日付の部分だけにする。A1 で確かめる。
