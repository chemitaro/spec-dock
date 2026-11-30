package spec

schema: "specdock/v1"

assurance: {
	level:  "standard"
	reason: "版の番号、移行の案内、配る資産の一覧を上げる。誤りは配布の不整合にとどまり、前の版に戻せば回復できる"
}

purpose:    "SpecDock 0.9.12（常駐のダッシュボードの自動の起動し直しの直し #694（iss-00691）、スマホの直し #695（iss-00690）、幅に合わせて並べ直すボタン #697（iss-00692）、横断の構造の「整えて収める」の速さと空き #698（iss-00693）、横断の構造「全体」を軽く #699（iss-00696））を出し、本人の PC に配れるようにする。"
background: "0.9.11（v0.9.11 = 6630d8b84、PR #689 のマージのコミット）の後に、PR #694、#695、#697、#698、#699 が main に入った（`git log --first-parent v0.9.11..origin/main`、origin/main = 2d0b70f55）。#694 はランタイム（`dashboard serve` の版の確認）と配る文書 `docs/reference_cli.md`（「版の更新」の項）と `static-inventory.json` の reference_cli.md の行（v0.9.11 のバイトを known_old_sha256 に追加済み）を変えた。ほかの4つはパッケージが配るダッシュボードの資産（`src/spec_dock/assets/dashboard/`）とそのテストだけを変えた（`git diff --stat v0.9.11 origin/main -- src/`）。手順は 0.9.11 のリリース（iss-00688、PR #689）と同じ。親は epic-00681。本人の指示（2026-11-29）：反映を設定し、サーバーを再起動し、追加した機能と変えた画面が正しく動くことを確かめる。マージ、タグ、導入、ダッシュボードの再起動、実画面の確かめは統括が行う。"
includes: ["版の番号", "migration.md の 0.9.12 の節（提供側と dogfood の写し）", "static-inventory.json の2行（migration.md と版のファイル）", "0.9.11 の旧資産の fixture（3つ）と統合テスト", "前の版の統合テストの版固定を外すこと"]
excludes: ["機能のコード（ダッシュボード、ランタイムを含む）の変更", "0.9.11 以前の節の変更", "reference_cli.md の変更（#694 で済み）", "マージ、タグの作成、パッケージの導入、ダッシュボードの再起動、実画面の確かめ（統括）", "`work finish`（統括）"]

requirements: {
	"R-01": {
		title: "版が 0.9.12 になる"
		text:  "`pyproject.toml`、`uv.lock` の spec-dock の版、`system/spec-dock-version`（提供側 `src/spec_dock/assets/spec_dock/system/` と dogfood `spec-dock/system/`）が 0.9.12 になる。0.9.11 の版を固定するテスト（`test_issue688_release_0_9_11.py` の `test_the_version_is_0_9_11_in_every_place`）は外す。"
		acceptance: [
			"4つの場所の版がすべて 0.9.12 で、統合テストが確かめる",
			"`git archive` から作った wheel を隔離した venv に入れると `spec-dock --version` が `spec-dock 0.9.12` を返す",
		]
	}
	"R-02": {
		title: "migration.md が 0.9.12 の変更を説明する"
		text:  "提供側と dogfood の `docs/migration.md`（バイト一致）に「## 0.9.12 への更新」の節が「## 0.9.11 への更新」の直後にある。iss-00690・iss-00691・iss-00692・iss-00693・iss-00696 の要件と report.md に沿って、各 PR（#694、#695、#697、#698、#699）の利用者に見える変化、契約が変わらないこと（前面の `serve` の `installed_version` が `null` になりうること）、変わる配布資産は3つ、`installation update` が必須でないこと、常駐の自動の起動し直しの直しは 0.9.12 のサーバーから効き 0.9.11 → 0.9.12 の更新では古いサーバーが起動し直さないことがあることとそのときの手順（`launchctl kickstart -k`、`systemctl --user restart`）、戻し方を書く。0.9.11 以前の節は変えない。"
		acceptance: [
			"見出しの順（0.9.11 の直後に 0.9.12）と、主な語（#694、#695、#697、#698、#699、15秒、5秒、終了コード75、別の Python、0.9.12 を動かしているサーバーから、kickstart、systemctl、transition、高さだけ、今の幅と倍率に合わせて並べ直す、title、aria-label、Web Worker、先回り、捨てず、触れて操作する端末、契約、`installed_version`、`null`、reference_cli.md、installation update、必須ではありません、0.9.11 に戻）が節にあることを統合テストが確かめる",
			"0.9.11 の節と、それより前の部分が fixture（v0.9.11 のバイト）と同じであることを統合テストが確かめる",
			"提供側と dogfood の写しがバイトで一致する",
			"`git log v0.9.11..origin/main` でマージ済みでないものは書かれていない",
		]
	}
	"R-03": {
		title: "0.9.11 以前の配布資産を持つリポジトリが受け入れられ、installation update で上がる"
		text:  "`static-inventory.json` の `spec-dock/docs/migration.md` と `spec-dock/system/spec-dock-version` の行が今のハッシュと、0.9.11 のバイト（タグ v0.9.11）を既知の古い版として持つ。`spec-dock/docs/reference_cli.md` の行は #694 のまま（今のハッシュ、v0.9.11 のバイトを known_old_sha256 に持つ）。0.9.10〜0.9.0 のバイトも既知の古い版に残る。ほかの行は変えない。"
		acceptance: [
			"0.9.11 のバイトの fixture（migration.md、版のファイル、reference_cli.md）を置いた consumer が `installation update` で3つのファイルだけ変わって成功する",
			"0.9.10〜0.9.0 の consumer の更新のテスト（test_issue688、test_issue675、test_issue670、test_issue663、test_issue645、test_issue634、test_issue623、test_issue609、test_issue599、test_issue594、test_issue585、test_issue580）も通る",
			"この Issue の inventory の差分は2行の sha256 と known_old_sha256 への追加だけ",
			"隔離した venv の 0.9.12 の wheel で、`canonical check --dry-run --offline` が、この worktree（0.9.12）、spec-dock の main のチェックアウト（0.9.11）、版のファイルが古いほかのリポジトリで valid になる",
		]
	}
	"R-04": {
		title: "マージ、タグ、導入、配布は統括が行い、その手順が report にある"
		text:  "この Issue の PR では、マージ、タグ、道具の環境（uv tool）への導入、ダッシュボードの再起動をしない。マージの後の手順（タグの確かめ、wheel、uv tool install、常駐の再起動と確かめ方（0.9.11 のサーバーが自動で起動し直さないときを含む）、実画面で確かめる項目、installation update の要否）を report.md と完了の報告に書く。"
		acceptance: ["PR にタグも機能のコード（src/spec_dock/runtime/、src/spec_dock/assets/dashboard/ など）の変更もない", "report.md にマージの後の手順がある"]
	}
}

failures: {}

constraints: [
	"書いてよいのは、pyproject.toml、uv.lock、src/spec_dock/assets/spec_dock/system/spec-dock-version、src/spec_dock/assets/spec_dock/docs/migration.md、src/spec_dock/assets/static-inventory.json、spec-dock/docs/migration.md、spec-dock/system/spec-dock-version、tests/、この Issue の Scope だけ",
	"0.9.11 の節とそれより前の節は変えない",
	"wheel は利用者の道具の環境（uv tool）に入れず、常駐のサービスに触れない（リリース前の build を入れると他のリポジトリの pre-push が止まる）",
]

decisions: [
	"実装は Codex GPT-6.2 Sol / medium を使い、要件・設計・計画と migration.md の節はタスク担当が書く（統括の依頼書 2026-11-30）",
	"0.9.11 の節の「60秒ごとの版の確認で自動で起動し直す」には注を足さない。前の節は変えない規則に従い、0.9.12 の節で直しと、0.9.11 のサーバーが起動し直さないことがあることを書く（タスク担当の判断）",
	"fixture は、0.9.12 の consumer の更新で変わる3つの配布資産（migration.md、版のファイル、reference_cli.md）の v0.9.11 のバイトを置く。ほかの配布資産は v0.9.11 から変わらない（`git diff --stat v0.9.11 origin/main -- src/spec_dock/assets/spec_dock src/spec_dock/assets/install_root` は reference_cli.md だけ）",
	"installation update は必須ではない：直しと画面の変更はパッケージが配り、配布資産の変化は文書と版のファイルだけ（0.9.11 の前例）",
]
