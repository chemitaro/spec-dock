package spec

design: {
 "D-01": {title: "左列の状態の直後に条件付きで区切りを入れる", satisfies: ["R-01"], text: "views/gantt/rows.js の rowHtml で id がなく reason が空でないときだけ、details と同じ半角空白付きの · を挿入する。状態と診断の HTML エスケープを保つ。API と判定は変更しない。"}
}
