package spec

design: {
 "D-01": {
  title: "本文枠と iframe 内の行幅を別々に決める"
  satisfies: ["R-01","R-02","F-01"]
  text: """
   src/spec_dock/assets/dashboard/views/todos.css の .td-body だけを app 幅900px超で幅100%、上限なしにする。共有の .sd-page の --ds-wide-max（1640px）、.td-decision の既存2列（1.65fr と最小320pxの1fr、間隔24px）、sticky と下部導線は維持。1440px では余白48pxと間隔を除いた左列が概算852px、枠の左右34pxを引いて約818px。1024px では約593px。固定幅を割り当てない。
   frame.js の /todo-body は別文書。views/todos/body.css で main.ds-flow 直下の p、見出し、引用、通常のリストを左揃えで max-inline-size: var(--ds-measure) にする。幅が従来の内幅以下なら従来通りにする（iframe 幅による条件）。通常のリストから .ds-steps と .ds-sources を除く。直下の部品・表・図の外枠は利用可能幅いっぱい、入れ子は親の中に収める。図そのものは引き伸ばさない。表のスクロール領域、pre、図の拡大操作を保つ。共有 ds.css と本文解析には手を入れない。ds-bleed を直接使うと iframe を越せず欠けるため使わない。
   """
 }
 "D-02": {
  title: "本文で使える記法を実際のパーサーに合わせる"
  satisfies: ["R-03","R-04"]
  text: """
   src/spec_dock/assets/spec_dock/docs/todo.md の判断例の前に一覧と例を置く。最小例はバッククォートで囲み、最初の ~~~markdown は従来通り判断例専用とする。views/todos/body.js の scan、component に合わせ行頭の :::名前 と同数の : だけの終了行を示す。注意書き（callout）は note、tip、warning、danger、success の5つが実名で :::callout は使えない。details は要約と本文、decision、cards、proscons は同じ深さの見出しで項目を区切る（proscons は2項目）。compare は表1個、summary、steps、flow、sources はリスト1個で例示。PlantUML は別のコードフェンス。未対応の部品は原文表示。秘密を書かない。
   統括承認（2026-12-19、msg_425706a8b057）に基づき src/spec_dock/assets/install_root/.agents/skills/spec-dock/SKILL.md の判断例も同時に同文で更新する。一覧は todo.md のみに置く。両方の既存の障害通知の例で第1節に summary、第3節の比較表を compare にする。decide の --option a/b と --recommend a、--reason は CLI で別に指定し続ける。decision は本文の装飾で回答欄を作らない。todo add/update --help は引数と必須条件だけで書式の解説がなく、変更不要。
   """
 }
 "D-03": {title: "配布元から写しへ反映", satisfies: ["R-05"], text: "src/spec_dock/assets/static-inventory.json の spec-dock/docs/todo.md と .agents/skills/spec-dock/SKILL.md の両エントリのダイジェストを配布元から更新する。Dashboard の CSS は wheel 内で検証。dogfood は S-03 だけで更新する。"}
}
compatibility: "既存データの移行なし。iframe の sandbox、CSP、メッセージ、原文への復帰、回答の経路は維持する。"
