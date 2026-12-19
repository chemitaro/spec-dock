package spec
schema: "specdock/v1"
assurance: {level: "light", reason: "通知の件名と本文だけを変えるため"}
requirements: "R-01": {title: "回答者と中継元を明示する", acceptance: ["件名と本文から本人の回答を SpecDock Dashboard が中継したと分かり、対象とリンクを確認できる。"]}
failures: {}
