import { stateIcon, STATES } from "../../core/ui.js";
import { HL } from "../graph/draw.js";
import { edgePaths } from "../graph/router.js";

export function legend() {
  const states = ["ready","doing","blocked","unknown","done"].map(st =>
    `<span data-st="${st}">${stateIcon(st,false)} ${STATES[st].label}</span>`);
  const marks = Object.entries({working:"作業中・監視中",blocked:"許可待ち",waiting:"入力待ち",done:"完了",sleeping:"スリープ",unknown:"不明"})
    .map(([mark,label])=>`<span><i class="gt-dot" data-mark="${mark}"></i>${label}</span>`);
  const lines = [1,2].flatMap(level => [false,true].map(done =>
    `<span><svg class="gx-edges gt-sample" width="52" height="14"><g class="e is-p${level} ${done ? "is-done" : "is-wait"}">${edgePaths([{x:1,y:7},{x:50,y:7}])}</g></svg>
    ${level===1 ? "直接" : "間接"}・${done ? "終了" : "待ち"}</span>`));
  return `<div class="gt-help" id="gt-help" role="region" aria-label="工程表の凡例" tabindex="0">
    ${states.join(" ")}　マージ待ち（${HL[3][2]}・${HL[4][2]}）
    <p>枠線は親自身の状態色。上辺が太い枠は Initiative、細い枠は Epic。完了した親の中は薄く表示。帯は表示範囲の列ごと、左の円は全範囲の配下 Issue の内訳。上から（円は12時から時計回りに）終了・作業中・着手可・待ち・不明。数字は終了数（取りやめを含む）／総数。破線は対象なし。「閉じ待ち」は配下が全件終了し、親はまだ開いている状態。← は未終了の先行数、→ は全後続の直接依存数、人は止めているタスク数。</p>
    <p>数字は着手の順を示す表示列。親の完了だけの計算段は詰め、親の帯は配下の最初から最終列まで。帯を押すとその列、キー操作では末列を選択します。元の計算段は行情報に表示。未定は順序不明、! は診断。網掛けは行・列の照合、光の輪は選択、◎は大もと。前提は実線枠が直接、破線枠が間接。前提の細線は最初の確定前提から本人まで。</p>
    ${lines.join(" ")}<p>矢印は先行から後続へ。集約した相手や順序未定の端は代理バーで表示。灰色は依存、黄色の点線は選択した Scope に直属するエージェントと親・子の指揮関係。</p><p>1点が1体。左の印・残数から一覧を開けます。? は配置不明。 ${marks.join(" ")}</p></div>`;
}
