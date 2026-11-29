package spec

schema: "specdock/v1"

assurance: {
	level:  "standard"
	reason: "版の番号、移行の案内、配る資産の一覧を上げる。誤りは配布の不整合にとどまり、前の版に戻せば回復できる"
}

purpose:    "SpecDock 0.9.11（構造の図の『整えて収める』#684（iss-00682）、横断の構造の『整えて収める』#686（iss-00683）、道具の帯のアイコン化と『表示』メニュー #687（iss-00685））を出し、本人の PC に配れるようにする。"
background: "0.9.10（v0.9.10 = 836d52501、PR #680 のマージのコミット）の後に、PR #684、#686、#687 が main に入った（`git log --first-parent v0.9.10..origin/main`、origin/main = bf04b804a）。3つともパッケージが配るダッシュボードの資産（`src/spec_dock/assets/dashboard/`）とそのテストだけを変え、配る静的資産（`src/spec_dock/assets/spec_dock/`、`install_root/`、`static-inventory.json`）とランタイム（`src/spec_dock/runtime/`）は変えていない（`git diff --stat v0.9.10 origin/main -- src/`）。手順は 0.9.10 のリリース（iss-00675、PR #680）と同じ。親は epic-00681。本人の指示（2026-11-29）：反映を設定し、サーバーを再起動し、追加した機能と変えた画面が正しく動くことを確かめる。マージ、タグ、導入、ダッシュボードの再起動、実画面の確かめは統括が行う。"
includes: ["版の番号", "migration.md の 0.9.11 の節（提供側と dogfood の写し）", "static-inventory.json の2行", "0.9.10 の旧資産の fixture（2つ）と統合テスト", "前の版の統合テストの版固定を外すこと"]
excludes: ["機能のコード（ダッシュボードを含む）の変更", "0.9.10 以前の節の変更", "マージ、タグの作成、パッケージの導入、ダッシュボードの再起動、実画面の確かめ（統括）", "`work finish`（統括）"]

requirements: {
	"R-01": {
		title: "版が 0.9.11 になる"
		text:  "`pyproject.toml`、`uv.lock` の spec-dock の版、`system/spec-dock-version`（提供側 `src/spec_dock/assets/spec_dock/system/` と dogfood `spec-dock/system/`）が 0.9.11 になる。0.9.10 の版を固定するテスト（`test_issue675_release_0_9_10.py` の `test_the_version_is_0_9_10_in_every_place`）は外す。"
		acceptance: [
			"4つの場所の版がすべて 0.9.11 で、統合テストが確かめる",
			"`git archive` から作った wheel を隔離した venv に入れると `spec-dock --version` が `spec-dock 0.9.11` を返す",
		]
	}
	"R-02": {
		title: "migration.md が 0.9.11 の変更を説明する"
		text:  "提供側と dogfood の `docs/migration.md`（バイト一致）に「## 0.9.11 への更新」の節が「## 0.9.10 への更新」の直後にある。iss-00682・iss-00683・iss-00685 の report.md と要件に沿って、構造の図と横断の構造の道具の帯の『整えて収める』と『配置を変えずに収める』（`0` キーは配置を変えずに収める）、横断の構造で兄弟のリポジトリが横に並ぶこと、選んだ配置は保存しないこと、範囲『全体』で押した後に止まる時間、道具の帯の文字がアイコンになり名前はホバー（title）と aria-label、PC の形が入れ子・木の2つの選択になること、スマホの『表示』メニュー、『これから』の新しいアイコン、契約が変わらないこと、変わる配布資産は2つ、`installation update` が必須でないこと、常駐の自動の起動し直し、戻し方を書く。0.9.10 以前の節は変えない。"
		acceptance: [
			"見出しの順（0.9.10 の直後に 0.9.11）と、主な語（#684、#686、#687、整えて収める、配置を変えずに収める、`0`、横に並、保存しません、全体、アイコン、ホバー、title、aria-label、入れ子、木、表示、メニュー、これから、契約、installation update、必須ではありません、自動で起動し直、0.9.10 に戻）が節にあることを統合テストが確かめる",
			"0.9.10 の節と、それより前の部分が fixture（v0.9.10 のバイト）と同じであることを統合テストが確かめる",
			"提供側と dogfood の写しがバイトで一致する",
			"`git log v0.9.10..origin/main` でマージ済みでないものは書かれていない",
		]
	}
	"R-03": {
		title: "0.9.10 以前の配布資産を持つリポジトリが受け入れられ、installation update で上がる"
		text:  "`static-inventory.json` の `spec-dock/docs/migration.md` と `spec-dock/system/spec-dock-version` の行が今のハッシュと、0.9.10 のバイト（タグ v0.9.10）を既知の古い版として持つ。0.9.9〜0.9.0 のバイトも既知の古い版に残る。ほかの行は変えない。"
		acceptance: [
			"0.9.10 のバイトの fixture（migration.md、版のファイル）を置いた consumer が `installation update` で2つのファイルだけ変わって成功する",
			"0.9.9〜0.9.0 の consumer の更新のテスト（test_issue675、test_issue670、test_issue663、test_issue645、test_issue634、test_issue623、test_issue609、test_issue599、test_issue594、test_issue585、test_issue580）も通る",
			"inventory の差分は2行の sha256 と known_old_sha256 への追加だけ",
			"隔離した venv の 0.9.11 の wheel で、`canonical check --dry-run --offline` が、この worktree（0.9.11）、spec-dock の main のチェックアウト（0.9.10）、版のファイルが古いほかのリポジトリで valid になる",
		]
	}
	"R-04": {
		title: "マージ、タグ、導入、配布は統括が行い、その手順が report にある"
		text:  "この Issue の PR では、マージ、タグ、道具の環境（uv tool）への導入、ダッシュボードの再起動をしない。マージの後の手順（タグの確かめ、wheel、uv tool install、ダッシュボードの再起動の方法、実画面で確かめること、installation update の要否）を report.md と完了の報告に書く。"
		acceptance: ["PR にタグも機能のコード（src/spec_dock/runtime/、src/spec_dock/assets/dashboard/ など）の変更もない", "report.md にマージの後の手順がある"]
	}
}

failures: {}

constraints: [
	"書いてよいのは、pyproject.toml、uv.lock、src/spec_dock/assets/spec_dock/system/spec-dock-version、src/spec_dock/assets/spec_dock/docs/migration.md、src/spec_dock/assets/static-inventory.json、spec-dock/docs/migration.md、spec-dock/system/spec-dock-version、tests/、この Issue の Scope だけ",
	"0.9.10 の節とそれより前の節は変えない",
	"wheel は利用者の道具の環境（uv tool）に入れない（リリース前の build を入れると他のリポジトリの pre-push が止まる）",
]

decisions: [
	"実装は Codex GPT-6.2 Sol / medium を使い、要件・設計・計画と migration.md の節はタスク担当が書く（統括の依頼書 2026-11-29）",
	"0.9.10 の節には注を足さない。0.9.10 の節の記述（指揮の線、種類の名前、Antigravity）は 0.9.11 で変わらないため（タスク担当の判断、`git diff v0.9.10 origin/main`）",
	"fixture は、0.9.11 で変わる2つの配布資産（migration.md、版のファイル）の v0.9.10 のバイトだけを置く。ほかの配布資産は v0.9.10 から変わらない（`git diff --stat v0.9.10 origin/main -- src/spec_dock/assets/spec_dock src/spec_dock/assets/install_root src/spec_dock/assets/static-inventory.json` が空）",
	"installation update は必須ではない：画面の変更はパッケージが配り、配布資産の変化は文書と版のファイルだけ（0.9.10 の前例）",
]
