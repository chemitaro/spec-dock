# 起こり

- iss-00807 の最終品質ゲート（2026-12-17、追加審査 GPT-6.3 Astra high の FQG-001）で見つかった。統括の判断で iss-00807 では直さず、この Issue で扱う。
- 優先：通常。0.9.20 以降。

## 起きること

- `direct_static_update.py` の `_check_external` は、退避先の実親の祖先と保護する根の識別子（dev/ino）を照合する。
- Linux で、保護する根の子から始まる既存の bind mount が別の経路に見えていると、その経路の祖先には保護する根が現れず、重なりを検知できない。`experiment_store.py` の `check_mounts` にも同じデバイスについての限界の記載がある。
- iss-00807 より前の字面の検査もマウントを見ないので、iss-00807 で弱まったわけではない。

## 審査者の案

- Linux で `/proc/self/mountinfo` のデバイス・ルート・マウント位置に基づく照合を加える。情報が読めず外部であることを保証できないときに拒否するか、その案内をどうするかは仕様で決める。実のマウント操作はせず、合成データで試験する。
- 根拠の記録：iss-00807 の worktree の `.workbench/final-quality-gate/iss-00807/review-response.md`。
