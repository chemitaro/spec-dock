package spec

current: "src/spec_dock/runtime/domain/pr_gate.py の _association は labels 欠落かつ例外未観測で reason と target を消す。application/pr_gate.py の evaluate_batch は incomplete の不明分を READ_FAILED に置き換える。一方、拒否で Pull が残ると commands/pr.py は例外未観測を close と表示する。"
design: {
	"D-01": {
		title: "通常と例外の拒否条件を同じ観測に適用する（AC1・AC2）"
		satisfies: ["R-01","F-01","F-02"]
		text: """
			infra/pr_gate.py が作る Pull で、missing に labels があり、かつ no_close が偽のときだけモード未確定。空の完全な一覧は通常、断片でも spec-dock:no-close を確認済みなら例外。確定モードは従来の規則・理由・順序をそのまま使う。
			_association で本文・コミット・生成文面を一度だけ解析する。共通の拒否は従来順（FORK、INDEPENDENT_DIRECTIVE、AMBIGUOUS_DIRECTIVE、FOREIGN_REFERENCE）で優先する。以下は未確定で共通の拒否がない場合。domain/pr_link.py の branch_target を通常と例外それぞれの引数で使い、ValueError と対象なしの正常な None を区別する。
			両方でブランチ不正なら、他の関連付けや宛先を問わず INVALID_BRANCH。これ以外では、同一 repo の本文の閉鎖指示 B と手動リンク M の観測済みの和集合を L とする。例外の拒否は L が空でないこと。通常の拒否は次のいずれか。通常のブランチ不正（ID なし、epic、init を含む）、非既定宛て、有効な iss の番号以外を L に含む。双方が拒否なら、この列挙順で通常側の INVALID_BRANCH、NON_DEFAULT_BASE、WRONG_LINK を代表理由にする。これは通常に戻しても残る修正点を示す規約で、実際のモードの断定はしない。
			それ以外は関連付けだけでは拒否しない。終了対象 C だけの差は反映遅延でも起きる。欠落や不一致のまま C 単独、またはリンクの不在を拒否の根拠にしない。観測済みの B・M は相互の欠落や C の欠落にかかわらず使える。単純に通常を仮定すると正しい例外を拒否し、一律に不明にすると再現例を失う。
			"""
	}
	"D-02": {
		title: "一括の判定を既存の公開形式で伝える（AC3・AC4）"
		satisfies: ["R-02","R-01","F-01","F-02"]
		text: """
			未確定時の Association.target は従来どおり None。モード別の仮の対象は判定の内側だけで使う。missing、consistent=false、ambiguous、claims（C、M、B、独自指示など既存の全経路）を保つ。assess は個別理由がまだない PR に他 PR との重なりがあれば CONFLICT を付ける。競合相手も個別理由か CONFLICT で拒否。未確定を理由に claims を捨てない。
			evaluate_batch の既存の順序を使う。確定した拒否は Pull と理由を保ち unknown=false。残る当該 PR は Verdict(None, None, "READ_FAILED", True)。Batch.complete=false のまま後段の依存・仕様検査へ進めない。他 PR の既存の不明理由を一律に置き換えない。
			commands/pr.py でも同じ未確定条件を参照し、Pull が残る拒否でも mode=null とする。head と base は Pull があれば取得した SHA、なければ null。例外が既知の拒否で Pull があれば mode=no-close、既知でも READ_FAILED で Pull がなければ既存どおり null。verdict、reason、error.code、終了値は AC1・AC2 の組で返し、修正と再取得の既存メッセージを使い分ける。新しい診断名・フィールド・通信は不要。
			"""
	}
}
compatibility: "完全取得時の挙動と読み取り専用の契約を維持。モード未確定の既存の拒否でも誤った close 表示を null に直す。"
