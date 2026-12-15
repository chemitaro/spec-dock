package spec

schema: "specdock/v1"
assurance: {level: "light", reason: "表示の文字列1か所の区切りの修正で、データや判定には触れないため"}
purpose: "工程表の左列で、欠落した Issue と外部の Issue の状態と診断を読み分けられるようにする。"
requirements: {
 "R-01": {title: "状態と診断の間だけに区切りを置く", acceptance: ["欠落行では unknown · DEPENDENCY_NOT_IN_SNAPSHOT #999 と読める。外部行も同じ規則で、診断なしなら状態だけを示す。", "複数の診断は従来の順序と読点を保つ。Scope 行と右列は変えない。"]}
}
