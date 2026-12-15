# 本人の決定：iss-00761 は今の版でマージし、同時同期は後続で直す（2026-12-15）

- 受領：CTO（orca_session_id:698a1674…）の status msg_36276fa08b6e。統括の質問 msg_e32a21039d92 への答え。
- 原文（本人、チャット）：「今の版でマージして、同時同期は後続で直してください」
- CTO の指示：回復のコミット f96a0121a を git revert で取り消し、revert 後の HEAD で全 pytest と主審を1回確かめてからマージする。同時実行の同期の競合は epic-00080 の下に後続 Issue を立て、仕様から設計で直す。757〜759 の版の公開を止める条件にはしない。
- 後続 Issue：iss-00770（#770）。
- 残る追加審査の P1（attempt 02 の FQG-001・FQG-003 と attempt 03 の 003〜005、P2 006）は、campaign `.workbench/final-quality-gate/iss-00761/` の review-secondary.json と escalation/ にある。iss-00770 の入力にする。
