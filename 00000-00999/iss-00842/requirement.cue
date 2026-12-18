package spec

schema: "specdock/v1"
assurance: {
 level: "standard"
 reason: "Dashboard の画面と配布文書の両方を変え、実ブラウザーでの確認が要る"
}
purpose: "本人が判断の根拠を横に見比べ、依頼者が配布ガイドだけで同じ形の問いを書けるようにする。"
background: "discussions/origin.md。0.9.19 の本文枠は最大760px。配布ガイドの判断例は表や図を含むが、部品の構文を示していない。"
includes: ["0.9.20 向け。種類を問わず Dashboard の親 todo 詳細の本文と配布の todo.md、同じ判断例を載せる配布 SKILL.md と両方の写し、その検証。"]
excludes: ["版上げ、共有 questions.md、新しい構文、回答・保存・通知の仕様変更、常駐環境への適用"]
requirements: {
 "R-01": {
  title: "広い画面で表、図、複数案を見比べられる"
  acceptance: [
   "標準設定の実ブラウザーで幅1440 CSS px の詳細を開くと本文枠は760pxを超え、左の読む列を満たす。iframe 内の直下の cards、compare、通常表、PlantUML の図枠は各々760pxを超えて本文内幅を使う。通常段落は46rem以下で折り返す。",
   "1024px でも読む列の幅を使い、1440px と同様に回答欄は右に残る。幅が狭いとき部品は本文内に収まる。長い表・コードや拡大図は局所的にスクロールでき、ページや iframe 全体に横スクロールが出ない。"]
 }
 "R-02": {
  title: "スマートフォンで今の順序と操作を保つ"
  acceptance: ["幅390px で変更前と同じ一列、本文の後に回答欄が続き、本文枠と段落と部品の幅が変更前と同じ。下部の回答導線から入力欄へ移動でき、原文も開ける。"]
 }
 "R-03": {
  title: "配布ガイドから部品を書ける"
  acceptance: ["todo.md に D-02 の全種類の用途、開始・終了行、必要な中身と写せる最小例があり、それぞれを既存描画器に渡すと対応する DOM ができる。未対応の記法を有効と案内しない。"]
 }
 "R-04": {
  title: "判断例をそのまま保存して読める"
  acceptance: ["既存の判断例1件に部品を組み込み、6見出し、図、根拠、選択肢、推奨と理由を保つ。隔離環境で例の todo add が終了0で親 ID を返し、todo show の JSON の本文に例の Markdown が残る。詳細に要点と案の比較が描かれ、原文でも記号を読める。"]
 }
 "R-05": {
  title: "配布先にも同じ案内が届く"
  acceptance: ["新しい wheel の新規導入先と対象 worktree の spec-dock/docs/todo.md と .agents/skills/spec-dock/SKILL.md がそれぞれ配布元とバイト一致し、両文書の判断例（本文とコマンドを含む）が全文一致し、inventory の検査と写しの一致試験が通る。"]
 }
}
failures: {
 "F-01": {title: "描画できない場合も既存の原文表示に戻れる。長い入力でも回答欄を押し出さない。"}
}
decisions: ["文章を横に引き延ばすと行を追いにくい。html-explain の文章と図表で幅を分ける考え方を採用する。"]
