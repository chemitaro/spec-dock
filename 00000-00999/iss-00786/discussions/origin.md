# 起こり：iss-00786

- 受領：CTO（orca_session_id:698a1674…）の status msg_dd4a2dfb8657（2026-12-16）。Corporate 経由で本人が承認した決定（company-os の content/governance/decisions/20261216-no-block-on-owner.md「本人による追加（2回目）」）。
- 決定：本人への問いは、判断に要る情報・分析・推奨を1枚にそろえた spec-dock todo（判断シート）にする。6項目は `~/.agents/skills/coordinate/references/questions.md` §4（agents #46、1203135）：①何を決めるか、②背景と事実（根拠・リンク）、③選択肢ごとの影響、④分析と推奨・理由、⑤止まる仕事と進める仕事、⑥期限と答えた後に誰が何をするか。

## CTO の依頼（道具の側の1）

- 検査：`spec-dock todo add` で `--kind decide` のとき、本文（`--body` / `--body-file`）、選択肢（`--option`）、推奨（`--recommend` と `--reason`）のどれかが欠けたら受け付けない。`spec-dock todo check` でも、題だけの既存の todo（本文が空、decide で選択肢や推奨がない）を警告する。
- 小さいので、0.9.18 を遅らせない範囲で、別の Issue にして早めに出してよい（入れる版は統括が決める）。今、題だけの todo が実際にある（例：退去費用の t-6g01、t-dy6z）。

## 今の契約との差（統括が確かめたこと）

- `spec-dock/docs/reference_cli.md` の C62：エージェント（`--by agent`）は役割、種類、本文、答える場所、所要時間（`decide` は選択肢2つ以上と推奨）が要る。人（既定）は題名だけで登録できる。今回の依頼は、`--kind decide` なら登録者によらず本文・選択肢・推奨を求めるもので、人の登録の自由を decide に限って狭める。
- 道具の側の2（判断シートを1枚で読んで答える画面）は init-00780 / epic-00781 に含める。

## 統括の判断

- 版：0.9.18 は iss-00767・776・779 を待っているので、この Issue がそれより先にマージできれば 0.9.18 に入れる。間に合わなければ 0.9.19。0.9.18 を遅らせない。
