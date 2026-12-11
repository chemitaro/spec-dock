package spec

// 設計（Issue）。型 specdock/v1。調査・分析のIssueなので、設計の単位は検証の仕掛けと判定の方法。

goals: [
	"本稼働に触れずに、本物と同じCLIの入口を通して漏れの経路を再現する",
	"実測と推定、ソースのCLIと導入済みのCLIを、記録の上で取り違えない",
]

current: "審議§2の3・4b・4c・4dはコードの読み取りによる推定で、実測はなかった。"
target:  "各経路を使い捨ての環境で実測し、判定の表と手運用の前提を `report.md` に置いた状態。"

design: {
	"D-01": {
		title: "使い捨ての環境"
		text: """
			`.workbench/iss-00718/env.sh` が `E=$TMPDIR/sd718-env` の下に `HOME`・`XDG_STATE_HOME`・`XDG_CONFIG_HOME` を置き、`GH_TOKEN` などを外し、
			`PATH` の先頭に `gh` の代役を置く。`setup.py` がテストの補助（`tests/support/canonical_repo.py` の `bare_remote`・`clone`、
			`tests/support/fake_github.py` の `FakeGithub`）でbare remote・main clone・`gh` の代役を作る。
			`origin` は `git@github.com:example/repo.git` にし、clone の `core.sshCommand` の代役（`bin/fake-ssh`）がローカルのbare repositoryへつなぐ。
			これで `github_publication_repository` の検査を通しつつ、Gitの転送はローカルで閉じる。
			CLIは `sd`（このworktreeのソースから作ったvenv）と `sdx`（導入済み `~/.local/bin/spec-dock`）を分けて呼ぶ。
			"""
		satisfies: ["R-01", "F-01", "F-02"]
	}
	"D-02": {
		title:     "経路の再現の台本"
		text:      "普通のworktree・実験のworktree（exp-a、exp-b）・新しいworktreeを作り、各コマンドの前後で `readlink`・`git status`・代役のGitHubの状態を記録する。ログは `.workbench/iss-00718/logs/` に置き、Artifactにまとめる。"
		satisfies: ["R-02", "R-04"]
	}
	"D-03": {
		title:     "sidecarの手作り"
		text:      "`<state root>/spec-dock/experiments/<実験>` に `git init`（remoteなし）し、Baseのcatalogのcommitを `git archive` で入れて `base <SHA>` をcommitする。実験のworktreeの `spec-dock/initiatives` をsidecarへのsymlinkに差し替える。"
		satisfies: ["R-03"]
	}
	"D-04": {
		title:     "ハーネスの書込の探り"
		text:      "Claude Codeは自分のsessionで、Bashと書込の道具を使い、`iss-00718/.workbench/`（カタログの `.gitignore` で保存されない）に小さなファイルを置いてすぐ消す。Codexは `env -i HOME PATH codex sandbox -P :workspace -C <実験>` で `touch` を試す。Antigravityは設定を読むだけにする。設定は鍵・tokenの行を除いて読む。"
		satisfies: ["R-05", "F-03"]
	}
	"D-05": {
		title:     "review-runの経路の読み取り"
		text:      "導入済みの `~/.local/bin/review-run`（0.3.0）のパッケージの `cli.py`・`spec_loader.py`・`pin.py` と、上流の履歴（`/Volumes/990p2t/workspace/tools/review-run`）を読み、`spec-review` skillの指示と合わせて、どのパスが読まれるかを決める。"
		satisfies: ["R-06"]
	}
	"D-06": {
		title:     "判定と結論の記録"
		text:      "操作ごとに、ソースと導入済みの結果、関係するコードの行、分類（CLIで防げる・ハーネスの権限でしか防げない・防げない）を `report.md` の表に書く。安全な方式が一部のハーネスで成り立たないときは、その範囲を明記する。"
		satisfies: ["R-04", "R-07", "F-04"]
	}
}

risks: [
	"`gh` の代役は本物のGitHubの全部を再現しない。GitHubへの経路の結論は「SpecDockの入口が止めない」ことに限り、本物での応答の細部は含まない",
	"Codexの実測は `:workspace` の組み込みのprofileで、エージェントのsessionが使う `writable_roots` は反映されない。sessionの実際の範囲は設定からの推定になる",
]
