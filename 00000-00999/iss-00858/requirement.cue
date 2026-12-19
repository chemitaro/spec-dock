package spec
schema: "specdock/v1"
assurance: {level: "light", reason: "既存の配布手順に沿った版更新"}
purpose: "0.9.20 の利用者が変更を把握し、更新と復旧を行えるようにする。"
background: "a07de5ceb から 31be364f6 までの変更を配布する。"
requirements: {
 "R-01": {title: "版の統一", acceptance: ["パッケージ、ロック、提供側と利用側の版が 0.9.21"]}
 "R-02": {title: "移行案内", acceptance: ["5件の変更、todo の実行者指定、更新、再起動と復旧を記載し旧節を保持する"]}
 "R-03": {title: "旧版からの更新", acceptance: ["5資産のみ更新し、旧版の全バイトを退避できる"]}
}
excludes: ["実環境の切替、タグ、PR のマージ"]
