# 起こり（2026-12-16、SpecDock の統括）

- 事故：iss-00783 の最終品質ゲートの作業者が、`.workbench/final-quality-gate/iss-00783/escalation/test_repro.py`（tests/ の外）を pytest で動かした。tests/conftest.py の launchctl・systemctl・loginctl の身代わり（suite-wide の保護）が効かず、本物の `launchctl bootstrap` が gui の領域で `io.github.chemitaro.spec-dock.canonical-sync` を置き換えた（09:33Z ごろ）。全14リポジトリの仕様の自動保存が止まった。
- 前にも iss-00782 の作業者の試験で、本物の `launchctl bootstrap` が呼ばれた（失敗に終わった）。
- 統括が bootout と元の plist の bootstrap で戻したが、戻したジョブは外付けボリュームの許可待ちで止まっている（本人の todo t-csz2）。
- CTO の了承：再発防止の Issue を、次の案で進める。tests/ の外の試験でも保護が効くようにする（例：ルートの conftest や pytest の plugin で保護を置く）か、launchd の adapter が pytest の下で本物の bootstrap を拒む。
- 求めること：どこから pytest を動かしても、本物の launchctl・systemctl・loginctl が呼ばれない。常駐の Dashboard と canonical-sync の本物の label を、試験が bootstrap・bootout できない。

## 2回目（2026-12-16 11:18Z）

- 仕様化の作業者（iss-00795 か iss-00796）が、手で再現するために、入れた spec-dock を一時の HOME・state root・偽の gh で動かした（canonical link か work start）。CLI が本物の launchctl を呼び、本物の label を一時の plist で bootout・bootstrap した。一時の場所が消えて、ジョブは EX_CONFIG（78）で止まった。統括が元の plist で戻した（11:28Z）。
- 分かったこと：一時の HOME は launchd を隔離しない。pytest の保護だけでは防げない。範囲に入れる案：CLI の scheduler の adapter が、本物の label を、利用者の本物の HOME 以外の plist や state root で登録し直すことを拒む（または label を state root ごとに分ける）。
