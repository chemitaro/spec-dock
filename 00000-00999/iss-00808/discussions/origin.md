# 起こり

- CTO の決定（2026-12-17、CTO の item 119、msg_98187d3d94a5）。0.9.19 に入れる。

## 起きたこと

- 配布の spec-dock の SKILL.md の「版と凍結」の節は、変更の前に、所管の GM・PM の Scope の `discussions/freeze-ledger.json` の最後の行を確かめることを求め、「未確認」を停止として扱う。
- 今、台帳を持つ Scope はない（Company、housing-lifecycle、taikyohiyou_project、sem-refactor のどれにもない）。
- 2026-12-17 に3回、作業者が止まった：sem-refactor の作業者、taikyohiyou の iss-02731 と iss-02740。

## CTO の決定

- 所管の Scope に freeze-ledger.json がなければ、その repository は凍結していないとして、変更を進める。
- 止まるのは、台帳があり、その repository の最後の行が凍結のとき、または台帳が壊れている・矛盾しているときだけ。
- 配布のスキルの文言に明記する。migration.md や reference_cli.md、help（`src/spec_dock/runtime/cli/catalog.py` の installation update の Preconditions）が同じことを繰り返していれば、そちらもそろえる。
- ほかの repository に台帳を作らない。

## 関係する場所（2026-12-17 の観測）

- `src/spec_dock/assets/install_root/.agents/skills/spec-dock/SKILL.md` の「版と凍結」（22行目付近）
- `src/spec_dock/assets/spec_dock/docs/migration.md` の「1. 凍結の台帳を確かめる」（425〜441行目付近）
- `src/spec_dock/assets/spec_dock/docs/canonical.md` 588行目、`reference_cli.md` 271行目
- `src/spec_dock/runtime/cli/catalog.py` 1183行目（help の文）
