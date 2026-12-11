package spec

// 要件（Issue）。型 specdock/v1。書き方は spec-dock/docs/authoring/ のガイドにある。

// 型の版。消さない。
schema: "specdock/v1"

assurance: {
	level:  "strict"
	reason: "本稼働を変えない検証だが、結果が後続のすべての安全の前提になる"
}

purpose: """
	SpecDockの正本モードで「仕様を正本から隔離した実験用worktree」が成り立つかを、本稼働に触れない使い捨ての環境で実測し、
	漏れの経路、CLIで防げる誤操作、ハーネスの権限でしか防げないもの、防げないものを証拠付きで判定する。
	結論は手運用（`iss-00719`）と漏れ止め（`iss-00715`）、置き場（`iss-00716`）の前提になる。
	"""

background: """
	Company OSの審議 `content/deliberations/20261211-adaptive-sdd-pstack.md` の§2（3・4・4b・4c・4d）、§4.3「iss-00718」、§5.1と、
	本人の採用済みの決定 `content/governance/decisions/20261212-adaptive-sdd-pstack-initial-decisions.md` の3と4
	（隔離の水準はCLIの誤操作の防止＋実際のハーネスの権限の実測。global権限を広げて解決しない）に従う。
	基準のコードは `chemitaro/spec-dock` `a7d90989ad22ea9e81fbe541eedc2b3029fc827f`（0.9.14）。
	"""

includes: [
	"使い捨ての環境の作り方と、それを使った再現（`$TMPDIR` の下のGit、一時的な `HOME`・`XDG_STATE_HOME`・`XDG_CONFIG_HOME`、`canonical link --no-schedule`）",
	"コードの読み取り（`canonical_link.py`、`canonical_layout.py`、`canonical_catalog.py`、`canonical_writes.py`、`canonical_work.py`、`canonical_sync.py`、`canonical_state.py`、review-run 0.3.0）",
	"Claude Code・Codex・Antigravityの実効の書込権限の確かめ（実測と設定からの推定を分ける）",
]

excludes: [
	"SpecDockのコード・テスト・docsの変更（新しいコマンドも作らない）",
	"本物のGitHubでの状態変更の再現（GitHubの経路はテストの `FakeGithub` を `gh` の代役にして示す）",
	"本稼働の登録簿・定期同期・global設定・権限・launchdの変更",
	"`iss-00718` 以外のScopeとGitHub Issue",
]

requirements: {
	"R-01": {
		title: "本稼働の登録簿と混ざらない使い捨て環境を、再現できる手順として記録する"
		acceptance: [
			"`HOME`・`XDG_STATE_HOME`・`XDG_CONFIG_HOME` を `$TMPDIR` の下にした環境で `canonical link --no-schedule` が通り、登録簿（`canonical-registry.json`）も定期実行のジョブも作られないことを示した",
			"作り方（環境変数、`gh` の代役、bare remote への `core.sshCommand` の代役、静的資産の置き方）と再現のコマンドを証拠のArtifactに残した",
			"本稼働の `~/.local/state/spec-dock/canonical-registry.json` のハッシュが作業の前後で同じ",
		]
	}
	"R-02": {
		title: "普通のworktreeからの変更の到達、`canonical link` の張り直し、`link=False` のコマンドの経路を再現する"
		acceptance: [
			"普通のworktreeでの仕様の変更が、共有カタログの作業ツリーに即座に現れ、30秒の静止の後の `canonical sync` で保存・pushされる",
			"`canonical link` が張り直すのは main と実行したcheckoutだけで、mainや別のworktree・`worktree create` からは実験のリンクが変わらず、実験の中で実行すると黙って張り直すことを示した（§2の3の記述の訂正を含む）",
			"リンクが正しくない実験のworktreeから、`scope close`・`scope reopen`・`scope edit`・`dependency add`・`work start` が（代役の）GitHubの状態を変えることを示した（§2の4b）",
		]
	}
	"R-03": {
		title: "sidecarで2つの実験を手で作り、一方の変更が正本と他方に漏れないことを確かめる"
		acceptance: [
			"state rootの下に、remoteのない独立したGitのsidecarを2つ作り、各実験のworktreeの `spec-dock/initiatives` をそれぞれに向けた",
			"一方の変更が、正本の作業ツリー、正本のremote、もう一方のsidecarのどれにも現れない",
			"sidecarのリンクを持つ実験があっても、ほかのworktreeの `work start` と `workspace sync` が止まらない",
		]
	}
	"R-04": {
		title: "実験の中からの操作を試し、CLIで防げる・ハーネスの権限でしか防げない・防げないに分けた表を作る"
		acceptance: [
			"`canonical link`・`work start`・`work finish`・`scope close`（と同じ入口の `reopen`・`edit`・`dependency add`）・正本の絶対パスへの直接の書込の結果と、分類を表にした",
		]
	}
	"R-05": {
		title: "Claude Code・Codex・Antigravityの実効の書込権限を確かめ、実測か推定かを分けて書く"
		acceptance: [
			"Claude Codeは自分のsessionで、Bashと書込の道具で正本のカタログに書けるかを実測した",
			"Codexは `codex sandbox`（seatbelt、コマンドだけ）で、cwd・正本のカタログ・ほかのworktree・state rootへの書込を実測し、設定 `~/.codex/config.toml` の読み取りと分けて書いた",
			"Antigravityは設定 `~/.gemini/antigravity-cli/settings.json` の読み取りだけで推定し、そう明記した",
		]
	}
	"R-06": {
		title: "review-runが仕様を解決する経路が、実験の仕様を見るか正本を見るかを確かめる"
		acceptance: [
			"導入済みのreview-runのコードを読み、`spec-dock active show --json` での自動の解決があるか、どのパスを読むかを示した",
		]
	}
	"R-07": {
		title: "結論として、手運用の手順の案、禁止する操作、隔離の前提、残るリスクを示す"
		acceptance: [
			"`report.md` に結論・判定の表・手運用（`iss-00719`）の手順の案・禁止する操作・前提・残るリスク・`iss-00719` を始めてよいかの推奨を書いた",
		]
	}
}

failures: {
	"F-01": {
		title:    "使い捨ての環境の操作が本稼働の登録簿・定期同期・本物のカタログに混ざる"
		impact:   "本稼働の同期が知らないカタログを扱う、またはほかのScopeの仕様が汚れる"
		recovery: "環境変数を一時的な場所に固定し、`--no-schedule` を使う。終わりに登録簿のハッシュと本物のカタログの `git status` を作業の前と比べ、差があれば作業を止めて統括に報告する"
	}
	"F-02": {
		title:    "再現の途中で本物のGitHubのIssueの状態を変える"
		impact:   "ほかのScopeの状態・ラベル・依存が実際に変わる"
		recovery: "`origin` を `git@github.com:example/repo.git` にし、`gh` を代役（`FakeGithub`）にした環境でだけ状態を変えるコマンドを走らせる。代役の記録（要求の数と状態）で結果を確かめる"
	}
	"F-03": {
		title:    "ハーネスの確かめで秘密を含む環境をsandboxに渡す、または秘密を記録に残す"
		impact:   "秘密が記録やsandboxの子に漏れる"
		recovery: "`codex sandbox` は `env -i` で `HOME` と `PATH` だけを渡して走らせる。設定は鍵・tokenを含む行を除いて読む。記録に秘密の語がないことを確かめる"
	}
	"F-04": {
		title:    "安全な方式がない、または一部のハーネスで隔離が成り立たない"
		impact:   "手運用（`iss-00719`）以降をそのまま始めると正本を汚す"
		recovery: "成り立たない範囲を `report.md` に明記し、そのハーネスでは本稼働の実験workerを許さず、使い捨ての環境か統括の手運用に限る（決定の3）"
	}
}

constraints: [
	"コードは変えない。SpecDockに新しいコマンドを作らない（sidecarは手の操作で作る）",
	"global権限を広げて解決しない（決定の3）",
]

decisions: [
	"`--backend local` はこの版で廃止されている（`cli/options.py` 248〜249行）。GitHubへの経路は、テストの `FakeGithub` を `gh` の代役にして、本物と同じ入口（`open_write_session`）を通して示す",
]
