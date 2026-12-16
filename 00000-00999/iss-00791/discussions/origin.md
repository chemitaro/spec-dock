# 起こり（2026-12-16、SpecDock の統括）

- 事故：iss-00783 の最終品質ゲートの作業者が、`.workbench/final-quality-gate/iss-00783/escalation/test_repro.py`（tests/ の外）を pytest で動かした。tests/conftest.py の launchctl・systemctl・loginctl の身代わり（suite-wide の保護）が効かず、本物の `launchctl bootstrap` が gui の領域で `io.github.chemitaro.spec-dock.canonical-sync` を置き換えた（09:33Z ごろ）。全14リポジトリの仕様の自動保存が止まった。
- 前にも iss-00782 の作業者の試験で、本物の `launchctl bootstrap` が呼ばれた（失敗に終わった）。
- 統括が bootout と元の plist の bootstrap で戻したが、戻したジョブは外付けボリュームの許可待ちで止まっている（本人の todo t-csz2）。
- CTO の了承：再発防止の Issue を、次の案で進める。tests/ の外の試験でも保護が効くようにする（例：ルートの conftest や pytest の plugin で保護を置く）か、launchd の adapter が pytest の下で本物の bootstrap を拒む。
- 求めること：どこから pytest を動かしても、本物の launchctl・systemctl・loginctl が呼ばれない。常駐の Dashboard と canonical-sync の本物の label を、試験が bootstrap・bootout できない。
