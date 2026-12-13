package spec

slices: {"epic-00733": {covers: ["R-01","R-02","F-01"], text: "配布可能な PR 検査と完了の一連の流れを実測と結合試験で受け入れる。", session: "coord"}}
verification: "通常・途中の完了結果と、後付け依存の赤から解除後の緑までを照合する。"
rollback: "不成立なら展開を停止して既存手順を維持する。"
exit: "子の統合証拠を基に利用先への展開可否を判断できる。個別導入は別作業。"
execution: sessions: {
	spec: {provider: "codex", task: "仕様化の記録", model: "gpt-6.3-astra", effort: "xhigh", rationale: "統括が起動。2026-12-13 policy §2 と dispatch ctx_07d63ca0a261 の effective を照合"}
	coord: {provider: "claude", task: "子の受入と次の着手判断", model: "claude-opus-5-5", effort: "medium", rationale: "policy §2 の統括。実装は各子の別セッション"}
}
