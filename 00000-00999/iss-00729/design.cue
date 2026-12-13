package spec

design: {
	"D-01": {
		title: "runtime_dispatch.dispatch 内の render で保護エラーを扱う"
		text:  "iss-00715 の D-03 の表示処理を拡張し、既存の実験内分岐に続き CANONICAL_EXPERIMENT_PROTECTED にだけ redirect_link_guidance を適用する。D-12 の置換規則を再利用する。redirect_experiment_guidance は専用の復旧手順を上書きするため、この分岐では呼ばない。印の読取・拒否判定・他の結果には触れない。"
		satisfies: ["R-01"]
	}
}
