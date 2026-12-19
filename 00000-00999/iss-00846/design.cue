package spec
design: {
 "D-01": {title: "版", satisfies: ["R-01"], text: "pyproject.toml、uv.lock、双方の版ファイルを合わせる。"}
 "D-02": {title: "案内", satisfies: ["R-02"], text: "migration.md の新規導入の直前に #819、#839、#842、#832、#847 の節を挿入し利用側へ複製する。"}
 "D-03": {title: "更新", satisfies: ["R-03"], text: "132c1013d の配布物を fixture にし、inventory に各旧ハッシュを一度だけ残す。"}
}
