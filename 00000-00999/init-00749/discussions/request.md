Spec-DockへのMilestone機能および依存関係駆動型Gantt Chartの導入

1. 依頼事項

現在のSpec-Dockに、GitHub標準のMilestone機能を活用した中長期計画管理機能と、MilestoneおよびIssue Dependenciesを基にしたGantt Chart形式の工程表の可視化機能を追加したいと考えています。

本依頼の内容を理解した上で、まず現在のSpec-Dockのソースコード、アーキテクチャ、ドメインモデル、CLI、GitHub連携、canonicalモード、CUEスキーマ、Dashboardの実装を調査してください。

その上で、既存の設計思想と整合する形で、要件定義、設計、実装計画、実装、テスト、レビューを進めてください。

以下は、これまでの議論を通じて整理した要求事項および設計方針です。実装方法の細部まで固定するものではありません。現行実装を調査した結果、より適切な方法が存在する場合は、根拠とトレードオフを示した上で改善してください。

ただし、後述する基本原則は維持してください。

⸻

2. 背景と問題意識

現在のSpec-Dockでは、Initiative、Epic、Issueの三階層によって、開発対象の機能や責務を分解し、要件・設計・計画を管理しています。

また、GitHubのSub-issuesおよびIssue Dependenciesを活用し、親子関係と実装上の依存関係を管理しています。

この仕組みは、開発対象の構造を整理し、具体的なタスクを実行する上で有効です。

一方で、長期間にわたる大規模なInitiativeやEpicを実行する場合、以下の問題があります。

* 初期段階ですべての要件・設計・計画を詳細化すると、実行前に計画が陳腐化する可能性がある。
* AIモデルの性能、利用コスト、利用可能なツール、開発手法、外部環境などが短期間で変化する。
* 前段階の実装結果や実験結果によって、後続の設計方針が変わる可能性がある。
* 長期計画を大量のIssueに分解すると、未実行のIssueや仕様書の更新・再レビューに余計なコストが発生する。
* InitiativeやEpic全体の進捗だけでは、中期的な達成目標に対して現在どの段階にいるのか把握しにくい。
* 既存の構造グラフは機能階層や依存関係を把握するには有効だが、全体の実行順序や並列実行可能な作業を工程表として把握する用途には最適化されていない。

これらを解決するために、Milestoneを導入したいと考えています。

⸻

3. Milestone導入の目的

Milestoneは、単に複数のIssueをグルーピングして進捗率を表示するための機能ではありません。

長期的な計画を複数の中期的な達成目標に分割し、それぞれの段階で必要な要件・設計・計画を具体化するための機能です。

プロジェクト管理におけるRolling Wave Planning（ローリングウェーブ計画法）、Progressive Elaboration（段階的詳細化）に相当する考え方です。

例えば、以下のように計画します。

* Milestone 1：共通基盤の確立
* Milestone 2：基本機能の完成
* Milestone 3：実用的な品質の達成
* Milestone 4：一般公開可能な状態の達成

最初の段階では、すべてのMilestoneの達成目標と概略的な範囲を定義します。

ただし、具体的な要件・設計・実装計画・Issueへの分解については、直近のMilestoneを中心に行います。

Milestone 1を実行し、その結果を踏まえてMilestone 2の要件・設計・計画を再評価・具体化します。

これを順次繰り返します。

将来のMilestoneに関しては、詳細な設計やIssueがまだ存在していなくても、それ自体を正当な計画状態として扱えるようにしてください。

⸻

4. 基本設計原則

4.1. 既存のScope階層を維持する

現在の以下の階層構造を維持します。

* Initiative
    * Epic
        * Issue

Milestoneを第4のScopeとして追加したり、InitiativeとEpicの間、EpicとIssueの間に新たな階層を挿入したりすることは、原則として行いません。

Initiative、Epic、Issueは、開発対象の機能・責務・成果を分解するための構造です。

一方、Milestoneは、ある段階でどこまで達成するかを定義するための計画上の分類です。

両者は異なる軸であり、直交する概念として扱います。

例えば、一つのEpicに所属するIssueが、Milestone 1とMilestone 2に分かれて所属することを許容します。

また、一つのMilestoneが、複数のEpicにまたがるIssueを含むことも許容します。

Milestoneのために既存Epicを分割したり、既存Issueの親子関係を変更したりする必要がない設計としてください。

4.2. Milestone間は直列とする

Milestone間の並列実行を表現する必要はありません。

同一の計画系列に属するMilestoneは、単純な順序を持つ直列構造とします。

例えば、以下のとおりです。

Milestone 1 → Milestone 2 → Milestone 3 → Milestone 4

Milestone間については、以下の機能を導入する必要はありません。

* DAGによる依存関係管理
* 複数の前提Milestone
* 分岐・合流
* Milestone間の並列実行
* 独自のMilestone Dependencies

単純な順序情報によって実行段階を表現できれば十分です。

一方、各Milestone内部のIssueについては、現在のGitHub Issue Dependenciesを利用し、直列実行と並列実行の双方を表現します。

つまり、マクロレベルの計画は直列、ミクロレベルの実行計画は依存グラフによる並列・直列混合構造とします。

なお、後続Milestoneの調査や概略計画の策定まで禁止する意図はありません。直列性は、主に各Milestoneの達成および実装段階に関するものです。

実装開始をCLIで強制的に制限するかについては、既存のwork startやreadiness判定との整合性を調査した上で設計してください。単なる表示順序と実行禁止の制約を暗黙に混同しないでください。

4.3. GitHubを唯一の構造情報の正本とする

現行Spec-Dockの設計思想を維持し、Milestoneの構造情報についてもGitHubをSingle Source of Truthとします。

ローカル環境、各Worktree、各クローン、複数のPCなどに、独立したMilestone管理台帳を持たせないでください。

GitHub上の情報を取得し、それぞれの環境で同じ情報を可視化できるようにします。

ローカルにキャッシュや構造スナップショットを保持することは許容しますが、それらはGitHub上の情報の投影であり、独立した正本ではありません。

Milestoneの所属、順序、状態などを、GitHubとローカルファイルの両方で重複管理しないでください。

一方、要件・設計・計画などの詳細な仕様書については、現行のcanonicalモードの責務分離を維持してください。

4.4. GitHub Projectsへの依存を必須にしない

Milestone管理の基盤には、GitHub標準のNative Milestonesを利用します。

GitHub Projects、Iteration、独自のProject Custom Fieldsなどを必須とする設計は避けてください。

現在のSpec-DockがGitHub Issueを中心とした比較的シンプルな設計を採用していることを尊重してください。

4.5. Milestoneの利用は任意とする

すべてのInitiative、Epic、Issueに対してMilestoneの設定を強制しないでください。

小規模な開発では、従来どおりInitiative、Epic、Issueだけで開発できるようにします。

Milestoneを必要としない既存プロジェクトの動作を変更しないでください。

⸻

5. Milestoneのドメインモデル

それぞれの概念の責務を、以下のように整理します。

概念	責務
Initiative	長期的な目的・事業上の成果
Epic	機能・能力・まとまった成果の実現
Issue	具体的な実行単位
Milestone	中期的な達成目標・計画の詳細化範囲
Dependency	作業間の実行上の前提条件
Specification	要件・設計・計画・検証結果
Worktree	実際の作業環境

MilestoneはScopeとは独立した概念とし、既存のScopeKindに無理に追加しないでください。

Milestoneの実体にはGitHub Native Milestoneを利用します。

⸻

6. GitHub Native Milestoneの活用

GitHub Native Milestoneには、少なくとも以下の情報があります。

* GitHubが発行するMilestone番号
* タイトル
* 説明文
* 達成期限
* Open / Closedの状態
* 所属するIssueおよびPull Request
* Open / Closed件数
* 進捗情報
* 作成日時・更新日時など

これらの標準機能を可能な限り活用してください。

Milestoneの作成、更新、参照、所属変更、完了などについて、独自の代替機能を構築するのではなく、GitHub標準APIを利用してください。

現行Spec-DockのGitHub APIクライアントや認証、エラーハンドリング、書き込み後の検証の仕組みを可能な限り再利用してください。

具体的なAPI仕様については、実装時点のGitHub公式ドキュメントを確認してください。

⸻

7. Milestoneの所有関係と順序の管理

7.1. 所有Scope

MilestoneはInitiativeまたはEpicの計画に対して設定できるようにします。

例えば、以下のような利用方法を想定しています。

Initiative単位のMilestone：

* M1：共通基盤の構築
* M2：基本機能の実装
* M3：製品としての品質向上

Epic単位のMilestone：

* M1：基本機能の実装
* M2：例外ケースへの対応
* M3：精度・品質の検証

ここでいう所有関係は、GitHub Sub-issuesによる親子関係とは別のものです。

Milestoneの所有Scopeと、Milestoneに所属するIssueの関係を区別してください。

7.2. 順序の管理

GitHub Native Milestoneには、任意の順序を管理するための専用のorderやpositionフィールドが存在しないという前提で検討しています。

そのため、GitHub MilestoneのDescriptionにSpec-Dock用の最小限の構造化メタデータを保持する方式を第一候補とします。

概念的には、以下の形式を想定しています。

<!-- spec-dock
version: 1
owner: init-00100
order: 20
-->
## 達成目標
基本機能を完成させ、一連の操作が可能な状態にする。
## 完了条件
- 基本APIの実装完了
- フロントエンドとの統合完了
- 統合テストの成功

HTMLコメント部分に機械処理用の情報を保持し、それ以外の部分には人間やエージェント向けの達成目標・完了条件を記述します。

このメタデータ形式は設計案です。GitHub APIにおけるDescriptionの保存・取得・表示仕様を検証し、既存Spec-Dockの設計思想に沿った形式を確定してください。

タイトルに順序番号を埋め込む方式も技術的には可能ですが、タイトルと構造情報を分離できるため、Description内のメタデータ方式を優先します。

7.3. 順序番号と識別子の分離

Milestoneの識別子にはGitHubが発行するMilestone番号を使用します。

例えば、Spec-Dock上では以下のような表記が考えられます。

* ms-00007
* ms-00012
* ms-00015

ただし、識別子の具体的な形式は現行のID設計に合わせてください。

GitHub Milestone番号と計画上の順序は別の情報として扱います。

例えば、次の状態を許容します。

Milestone ID	order	タイトル
ms-00007	10	共通基盤構築
ms-00012	20	基本機能実装
ms-00009	30	精度改善
ms-00015	40	一般公開

GitHub Milestoneの作成順序、番号順、更新日時、期限などから、計画上の順序を推定しないでください。

順序番号は10、20、30のように間隔を設ける方式を想定します。

途中にMilestoneを追加する場合は、例えばorder 25を設定できるようにします。

必要に応じて順序を変更・再採番することも可能としてください。

7.4. 順序の整合性

順序番号の一意性は、原則として同一ownerの計画系列内で保証します。

以下の状態を検出してください。

* 同一owner内でのorderの重複
* orderの欠落
* 不正な型・値
* ownerの欠落
* 存在しないowner
* 不正なScope種別のowner
* 削除されたMilestoneへの参照
* 未対応のメタデータバージョン
* メタデータの破損

順序が確定できない場合、GitHub番号順などで暗黙に補完して、正常な工程表として表示しないでください。

不整合を明示し、修正可能な情報を提供してください。

GitHub上にSpec-Dock管理外の通常のMilestoneが存在しても、それらを破壊・変更しないでください。

⸻

8. MilestoneへのIssueの所属

IssueのMilestone所属には、GitHub標準のmilestone属性を利用してください。

独自の所属関係テーブルやCUE上の所属一覧を正本として管理する必要はありません。

一つのIssueが所属できるGitHub Native Milestoneは一つであるという制約を前提とします。

基本的には、実際の実行単位であるIssueをMilestoneに直接割り当てることを想定しています。

一つのEpicに所属する複数のIssueが、異なるMilestoneに所属することは許容します。

また、Initiative単位のMilestoneの場合、異なるEpicに所属するIssueを同一Milestoneに割り当てることも許容します。

Epic単位のMilestoneについては、原則としてそのEpicの配下のIssueを対象とします。

GitHubではInitiativeやEpicに相当する親IssueにもMilestoneを直接割り当てられますが、親への割り当てと子Issueへの割り当てを混同しないでください。

親ScopeのMilestone所属が、その配下のIssueに自動継承されると仮定しないでください。

また、直接所属と、子孫Scopeから算出した集計上の所属を明確に区別してください。

8.1. Initiative単位とEpic単位のMilestoneの重複

GitHub Native Milestoneには、一つのIssueが複数のMilestoneに同時所属できないという制約があります。

そのため、Initiative単位のMilestoneとEpic単位のMilestoneを同一Issueに同時設定することはできません。

初期実装では、この制約を受け入れ、無理に独自の多重所属機能を導入しない方針とします。

Initiative単位とEpic単位のMilestoneはいずれも利用可能としつつ、それぞれの計画系列を区別してください。

異なるownerのMilestone系列間に、暗黙の順序や依存関係を生成しないでください。

将来的に上位Milestoneへの集計やMilestoneのネストが必要になった場合は、別途検討します。

⸻

9. 正本と派生情報の責務分離

以下の責務分離を基本としてください。

管理対象	正本
Initiative / Epic / Issueの識別子	GitHub Issue番号
Scopeの種類	現行のGitHub管理方式
Scopeの親子関係	GitHub Sub-issues
Scope間の依存関係	GitHub Issue Dependencies
Milestoneの識別子	GitHub Milestone番号
Milestoneのタイトル	GitHub Milestone
Milestoneの所有Scope	GitHub Milestone Description
Milestoneの順序	GitHub Milestone Description
Milestoneへの所属	GitHub IssueのMilestone属性
Milestoneの状態	GitHub Milestone
Milestoneの期限	GitHub Milestone
達成目標・概要	GitHub Milestone Description
詳細な要件・設計・計画・検証結果	canonicalブランチ
各Milestoneの進捗集計	GitHub情報からの派生
Gantt Chartの配置座標	依存関係・順序情報からの派生

Milestoneの順序や所属を変更する場合、GitHub上の情報を更新します。

Gantt Chartのバーの位置や長さ、表示順序などを、独立した永続化データとして保存する必要はありません。

⸻

10. 段階的詳細化への対応

Milestoneは、まだ所属するIssueが一件も存在しない状態でも作成・管理できるようにします。

将来のMilestoneについては、達成目標と概略的な完了条件だけを定義し、具体的なIssueや詳細設計をまだ作成していないことを許容します。

例えば、以下のような状態を同時に管理できることを要求します。

* Milestone 1：実装・検証完了
* Milestone 2：詳細計画策定済み、実装中
* Milestone 3：概略計画のみ、Issue未発行
* Milestone 4：達成目標のみ定義済み

詳細計画の未策定と、進捗率0%を混同しないでください。

Issueが存在しないMilestoneについては、未詳細化、未計画、Issue未割当など、適切な状態を表示してください。

ただし、これらはGitHub Native Milestoneの公式状態ではありません。GitHubのOpen / Closedと、Spec-Dockが表示する計画の詳細化状態を区別してください。

10.1. CUEスキーマとの整合性

現行Spec-Dockでは、InitiativeおよびEpicの計画について、plan.cueのslicesを用いて子Scopeへ要件を割り当てる設計が採用されていると理解しています。

この仕組みとRolling Wave Planningを両立できるか調査してください。

長期的な要件の一部について、まだ具体的なEpicやIssueに分解していないが、将来のMilestoneで詳細化する予定である、という状態を表現できることが望ましいです。

例えば、概念的には以下のような管理方法が考えられます。

slices: {
    "epic-00101": {
        covers: ["R-01"]
    }
}
deferred: {
    "ms-00002": {
        covers: ["R-02", "R-03"]
    }
    "ms-00003": {
        covers: ["R-04"]
    }
}

このCUEは現行仕様ではなく、将来の設計案です。

要件と計画のトレーサビリティを維持しながら、まだ詳細化していない将来計画を許容できる方法を検討してください。

重要なのは、計画の完全性と詳細度を分離することです。

将来計画の留保を理由に要件の取りこぼしを許容するのではなく、詳細化されていない要件が、どのMilestoneで扱われる予定なのか把握できるようにします。

また、InitiativeやEpicを完了する際に、未解消の留保計画が残っていないことを検証できる設計が望ましいです。

10.2. Milestone単位の仕様書

必要に応じて、Milestone固有の要件・設計・計画・検証結果をcanonicalブランチで管理できるようにすることも検討してください。

ただし、すべてのMilestoneに対してRequirement、Design、Plan、Reportの四文書を作成することを強制する必要はありません。

小規模なMilestoneでは、GitHub Milestoneの説明欄と既存Scopeの仕様書だけで十分な場合もあります。

Milestone専用の仕様書を追加する場合は、現行canonicalモードの同期・検証・ファイル配置の仕組みを再利用し、Milestoneの所有Scopeや順序などの構造情報を重複保存しないでください。

既存のCUEスキーマへの影響が大きい場合は、MilestoneおよびGantt Chartの基本機能を先行して導入し、段階的詳細化に関するCUE拡張を別の実装単位に分離してください。

⸻

11. Dashboardにおける可視化方針

Dashboardについては、以下の二つのビューを設ける方針とします。

1. Structure View：既存の構造グラフ
2. Roadmap View：新規のGantt Chart形式の工程表

この二つは、同一のGitHub情報を異なる観点から可視化するものです。

別々の管理データを持つものではありません。

11.1. Structure Viewの維持

現在のInitiative、Epic、Issueをネストした四角形で表現する構造グラフを維持してください。

既存のIssue Dependenciesを線や矢印で表現する方式も維持してください。

Milestoneを新たなネスト階層の箱として挿入しないでください。

Milestone情報については、既存グラフに対するオーバーレイとして表示します。

具体的には、以下の方式を第一候補とします。

* 各Issueノードに所属Milestoneの識別子または短いラベルを表示する。
* ノードのアクセント色や枠線、ヘッダーなどによってMilestone所属を区別する。
* Milestoneごとの一覧・凡例を表示する。
* 特定のMilestoneを選択した場合、そのMilestoneに所属するIssueを強調表示する。
* 選択対象外のIssueは淡色化する。
* 選択対象のIssueが依存している外部Issueは、対象外であっても必要に応じて表示・強調する。
* EpicやInitiativeには、必要に応じて子孫IssueのMilestone所属の集計を表示する。

Milestoneの直接所属と、子孫Issueから算出した関連情報を視覚的に区別してください。

Milestoneを選択するたびに、既存の構造グラフのノード座標が移動する必要はありません。

既存の親子関係とレイアウトを維持したまま、強調表示を切り替える設計を優先してください。

半透明の領域で離れたノード群を囲むBubble Setsのような高度な可視化方式も考えられますが、初期実装では必須としません。

また、既存のステータス色とMilestoneの色が競合しないようにしてください。色だけに依存せず、ラベルやアイコンなどでも識別できるようにします。

⸻

12. Roadmap View：依存関係駆動型Gantt Chart

12.1. 基本コンセプト

新たにRoadmap Viewを追加します。

このビューでは、一般的にExcelなどで作成される階段状の工程表、いわゆるGantt Chartに近い形式で、開発計画を可視化します。

縦軸には作業項目を表示します。

横軸には作業の実行順序を表示します。

各Issueを横方向のバーとして表示し、依存関係に応じてバーの開始位置を右方向にずらします。

同時に実行可能なIssueについては、同じ横軸上の位置にバーを配置します。

依存関係があるIssueについては、前提となるIssueよりも後続の位置にバーを配置します。

これにより、階段状の工程表を自動的に生成します。

12.2. 横軸は実時間ではない

一般的なGantt Chartでは、横軸は具体的な日時や期間を表します。

しかし、今回の初期実装では、具体的な日時、開始予定日、終了予定日、推定工数を設定する必要はありません。

横軸は、依存関係に基づく論理的な実行段階とします。

例えば、以下のような軸です。

Step 1、Step 2、Step 3、Step 4、Step 5

横軸の1単位は、1日や1時間を意味しません。

Issueのバーの長さも、原則として一定とします。

推定工数、実際の実行時間、残り時間などを根拠なく推定しないでください。

将来的に実績時間や推定工数を利用した時間軸ベースのGantt Chartを追加することは可能ですが、今回の必須要件には含めません。

12.3. 工程表の具体的なイメージ

以下のような工程表を想定しています。

Milestone / 作業項目	1	2	3	4	5	6	7
M1：共通基盤構築	━	━	◆				
DB設計	■						
認証基盤	■						
API基盤		■					
基盤統合テスト			■				
M2：基本機能実装				━	━	◆	
費用計算機能				■			
AI診断機能				■			
機能統合					■		
統合テスト						■	
M3：公開品質達成							▧
詳細計画未確定							▧

* ■：具体的なIssue
* ━：Milestoneの概要バー
* ◆：Milestoneの計画上の達成点
* ▧：未詳細化の将来計画

実際のUIでは、セル単位の記号ではなく、Excelの工程表のような連続した横方向のバーや依存関係を示す矢印で表現してください。

上記は説明用の例であり、実際のSpec-Dockのデータではありません。

12.4. Milestone間の配置

Milestoneはorderの昇順で配置します。

各Milestoneは横軸上で直列に配置し、異なるMilestoneの工程が並列実行される形にはしないでください。

例えば、Milestone 1の工程がStep 1からStep 3までであれば、Milestone 2の工程は原則としてStep 4以降に配置します。

Milestone 2の工程がStep 4からStep 6までであれば、Milestone 3はStep 7以降に配置します。

Milestone内部のIssueについては、依存関係に基づき、自動的に直列・並列配置します。

Milestone間の順序を表現するためだけに、すべてのIssue間に実体のあるGitHub Issue Dependencyを作成する必要はありません。

表示上の順序制約は、Milestoneのorderから導出してください。

12.5. Milestone内の依存関係

例えば、以下のようなIssue Dependenciesが存在するとします。

* Issue Aには前提Issueがない。
* Issue Bには前提Issueがない。
* Issue CはIssue Aに依存する。
* Issue DはIssue Bに依存する。
* Issue EはIssue CとIssue Dに依存する。

この場合、工程表は以下のように配置します。

Issue	Step 1	Step 2	Step 3
Issue A	■		
Issue B	■		
Issue C		■	
Issue D		■	
Issue E			■

Issue AとIssue Bは並列実行可能です。

Issue CとIssue Dも並列実行可能です。

Issue EはIssue CとIssue Dの双方の完了を必要とします。

ただし、同じStepに配置されることは、依存関係上同時実行可能であることを意味するだけです。

実際のAIエージェント数、CPU、メモリ、利用枠、排他的なリソース、Gitの競合などを考慮した同時実行の保証ではありません。

⸻

13. Gantt Chartの自動レイアウト

13.1. トポロジカルレイヤリング

Gantt Chartのバーの開始位置は、既存のIssue Dependenciesから自動算出してください。

DAGに対するTopological SortおよびTopological Layeringを利用する方法を第一候補とします。

基本的には、前提Issueを持たないIssueのレベルを0とします。

前提Issueを持つIssueのレベルは、すべての前提Issueのレベルの最大値に1を加えた値とします。

概念的な計算式は以下のとおりです。

level(issue) =
    0                                // 前提Issueなし
    max(level(prerequisites)) + 1    // 前提Issueあり

同一レベルのIssueは、同じ横軸上の位置に配置します。

Milestone内部のレイヤー計算に加え、前段階のMilestoneの必要レイヤー数から横方向のオフセットを算出します。

概念的には以下のとおりです。

global_start(issue) =
    milestone_offset + local_dependency_level(issue)

これにより、Milestone間は直列、Milestone内部は依存関係に応じた階段状の配置となります。

13.2. 既存の依存関係セマンティクスを尊重する

現行Spec-Dockでは、対象Scope自身だけでなく、祖先Scopeに設定された依存関係もreadiness判定に影響すると理解しています。

そのため、単純にIssue自身のblocked_byだけを取得してレイアウトすることで、現行の実行可能性判定と矛盾しないか確認してください。

既存の依存関係の解決処理やドメインロジックを可能な限り再利用してください。

可視化専用の依存関係ロジックを別途構築し、既存のwork startやreadiness判定と意味が異なる状態を避けてください。

13.3. Milestoneをまたぐ依存関係

前段階のMilestoneに所属するIssueが、後続MilestoneのIssueの前提になることは正常です。

その依存関係を維持し、必要に応じて工程表上の矢印として表示してください。

一方、後続Milestoneに所属するIssueが、前段階のMilestoneに所属するIssueの実行上の前提となっている場合、Milestoneの直列順序と矛盾する可能性があります。

例えば、M1のIssue AがM2のIssue Bの完了を必要とする場合です。

このような矛盾を検出し、明示的に警告してください。

可視化処理が勝手にMilestoneの順序を入れ替えたり、GitHub上の依存関係を削除・変更したりしないでください。

Milestoneに未割当のIssueや、表示範囲外のIssueへの依存関係についても無視しないでください。

既存の実行可能性判定において前提条件となる場合は、外部依存として表示・通知できるようにしてください。

13.4. 不正なグラフへの対応

以下の状態を検出・処理してください。

* 循環依存
* 存在しない依存先
* 自己参照
* 取得できていない外部依存
* Milestone順序との矛盾
* 不完全な構造スナップショット

このような状態で、正常な実行計画が成立しているかのように表示しないでください。

既存Spec-DockのUNKNOWNやエラー判定、構造異常の扱いと整合する方法を採用してください。

13.5. 決定的なレイアウト

同じGitHub構造情報、同じMilestone順序、同じ依存グラフからは、原則として同じ工程表が生成されるようにしてください。

APIの取得順序や辞書の反復順序などに依存して、表示順序が不必要に変化しないようにします。

同一レベルに複数のIssueが存在する場合の安定した表示順序についても定義してください。

⸻

14. Roadmap ViewのUI要件

14.1. 基本レイアウト

左側に作業項目の一覧、右側にGantt Chartのバーを表示します。

左側の一覧には、少なくとも以下の情報を表示します。

* Milestone名
* Milestoneの順序
* Epic名または所属Epicへの参照
* Issue ID
* Issueタイトル
* Issueの状態

右側には、以下の情報を表示します。

* 論理的な実行段階
* Issueのバー
* Milestoneの概要バー
* 依存関係を示す矢印
* Milestoneの計画上の達成点
* 未詳細化のMilestoneのプレースホルダー

14.2. 折りたたみ・展開

Milestone単位で作業項目を折りたたみ・展開できるようにすることが望ましいです。

折りたたみ時には、Milestone全体の概要バー、順序、達成状態、進捗などを表示します。

展開時には、所属するEpicやIssueの詳細な工程表を表示します。

これにより、長期計画の全体像と直近の具体的な実装計画を同じビューで切り替えて把握できます。

14.3. 未詳細化のMilestoneの表示

所属Issueが存在しない将来のMilestoneも、工程表から除外しないでください。

破線の枠や概略的なプレースホルダーなどを用いて表示します。

例えば、以下の情報を表示します。

* Milestoneの順序
* タイトル
* 達成目標
* 詳細計画未確定
* Issue未割当

未詳細化のMilestoneについては、所要レイヤー数が不明です。そのため、具体化済みのMilestoneと同じ精度で後続の配置位置や期間が確定しているように見せないでください。

プレースホルダーの表示幅は説明上の便宜的なものであり、工数や期間を意味しないことを明確にします。

14.4. ステータス表示

既存Spec-Dockの状態管理と整合させ、必要に応じて以下の状態を表示してください。

* 完了
* 実行中
* 実行可能
* 前提条件待ち
* 未着手
* 不明・情報未取得

バーの色はMilestoneの所属を表し、バーの模様、アイコン、テキストなどでIssueの状態を区別する方式を候補とします。

Milestoneの色とIssueの状態色を混同しないようにしてください。

14.5. フィルタリング

以下の表示単位を検討してください。

* Initiative単位
* Epic単位
* 特定のMilestone
* Open / Closed
* 実行状態

Milestoneに未所属のIssueについても、必要に応じて未割当グループなどから参照できるようにします。

Milestone未所属のIssueをすべて最終段階の作業とみなすなど、根拠のない順序を付与しないでください。

14.6. 大規模な計画への対応

大規模なInitiativeでは、多数のIssueと依存線が存在する可能性があります。

以下の操作性も考慮してください。

* 横方向・縦方向のスクロール
* 作業項目列の固定
* 軸ヘッダーの固定
* Milestone単位の折りたたみ
* 選択したIssueに関連する依存線の強調
* 必要に応じた依存線の表示切り替え
* 安定したノード・バーの配置
* Issue詳細への導線
* GitHub上のIssue・Milestoneへの導線

初期実装からすべての高度な操作機能を導入する必要はありませんが、大規模データで利用できない設計にはしないでください。

⸻

15. Structure ViewとRoadmap Viewの連携

二つのビューは以下のように役割を分担します。

項目	Structure View	Roadmap View
主目的	開発対象の構造把握	開発計画・実行順序の把握
主軸	Initiative / Epic / Issue	Milestone / 実行段階
親子関係	ネストされた箱	作業項目のグルーピング
依存関係	グラフの矢印	工程表のバーと矢印
並列実行可能性	依存グラフから把握	同じ横軸位置で把握
Milestone	オーバーレイ	主要なグルーピング単位
未詳細化の将来計画	補助的な情報	プレースホルダーとして表示

可能であれば、両ビューで同じScopeやMilestoneを選択できるようにしてください。

Structure ViewでMilestoneを選択し、Roadmap Viewに切り替えた際に、そのMilestoneにフォーカスできるような連携も有用です。

ただし、既存Dashboardの設計や状態管理を調査し、過剰な複雑性を導入しない方法を採用してください。

⸻

16. Milestoneの進捗と完了判定

GitHub標準のMilestone進捗率を活用しつつ、Spec-Dockとしての完了条件と区別してください。

GitHub上のIssueやPRのClosed件数に基づく進捗率は、必ずしも実際の成果達成率を意味しません。

以下の概念を混同しないでください。

* GitHub MilestoneのOpen / Closed
* 所属Issueの完了率
* Milestoneの要件・設計・計画の詳細化状況
* Milestoneの達成条件の充足
* 品質レビューや受け入れテストの完了

また、親Epicと子Issueの双方が直接Milestoneに所属する場合や、PRが所属する場合などに、Spec-Dockの実行タスク数を二重計上しないようにしてください。

GitHub標準の進捗率と、Spec-Dock管理対象のIssueだけを集計した進捗率が異なる場合は、それぞれの意味を区別して表示してください。

キャンセルされたIssueやnot_plannedで閉じられたIssueを、正常に実装完了したIssueと同一視しないでください。

Milestone内のIssueがすべてClosedになったという理由だけで、Milestoneの達成条件が満たされたと判断し、自動的にMilestoneを閉じないでください。

完了操作については、既存Spec-Dockの完了確認の設計を参考に、必要な検証と明示的な操作を経て実施する方式を検討してください。

⸻

17. CLIの設計方針

現在のCLIの設計思想に合わせて、Milestone専用のコマンドグループを設けることを第一候補とします。

以下のような操作を想定しています。

spec-dock milestone create \
  --owner init-00100 \
  --order 10 \
  --title "共通基盤構築"
spec-dock milestone list \
  --owner init-00100
spec-dock milestone show ms-00001 --json
spec-dock milestone assign ms-00001 iss-00123
spec-dock milestone unassign ms-00001 iss-00123
spec-dock milestone reorder ms-00001 --order 20
spec-dock milestone check ms-00001
spec-dock milestone close ms-00001 --yes
spec-dock milestone reopen ms-00001 --yes

これらは新規CLIの設計案であり、現行のコマンドではありません。

コマンド名、引数、出力形式、エラーコード、確認フローなどは、現在のCLIの規約を調査して決定してください。

既存のScope作成時に、オプションとして所属Milestoneを指定できることも検討してください。

spec-dock scope create issue \
  --backend github \
  --parent epic-00101 \
  --milestone ms-00001 \
  --title "基本計算機能の実装" \
  --assurance standard \
  --assurance-reason "基本機能" \
  --yes

Milestoneの操作はGitHub上の情報を変更する操作として扱ってください。

ローカルファイルの編集だけでMilestoneの作成・所属変更・順序変更が完了したとみなさないでください。

既存のJSON出力、dry-run、書き込み後の検証、部分失敗時の処理、権限管理などの規約を可能な限り再利用してください。

順序変更で複数Milestoneの更新が必要な場合、GitHub APIによる複数リソースの更新が原子的に実行できるとは仮定しないでください。

部分失敗や複数環境からの同時変更を考慮し、実際のGitHub上の状態を再取得して確認できるようにしてください。

⸻

18. 同期・キャッシュ・複数環境への対応

既存Spec-DockのGitHub構造取得および構造スナップショットの仕組みを調査し、Milestone情報をその中に統合する方法を検討してください。

独立したMilestone専用の同期基盤、デーモン、データベース、ローカル台帳などを新規に構築することは、原則として避けてください。

例えば、以下の情報を既存の構造スナップショットへ追加する方式が考えられます。

* GitHub Milestone番号
* タイトル
* Description
* owner
* order
* State
* Due date
* IssueのMilestone所属
* GitHub上の進捗情報

取得したデータから、各環境で同じMilestone一覧、Structure Viewのオーバーレイ、Roadmap Viewを生成します。

GitHubのWeb UIから直接MilestoneやIssue所属が変更された場合も、次回の適切な同期・取得によって反映されるようにしてください。

古いキャッシュしか利用できない場合は、情報が古い可能性を明示してください。

Milestone情報の取得に失敗した場合、すべてのMilestoneが存在しない状態と誤認しないようにしてください。

GitHub APIのページネーション、レート制限、権限不足、リポジトリの識別子、部分的な取得失敗についても、現行の処理方式との整合性を確認してください。

⸻

19. 実装時の調査対象

現行ソースコードの調査では、少なくとも以下を確認してください。

* ScopeKindおよびScope IDのドメインモデル
* GitHub構造スナップショット
* GitHub APIクライアント
* GitHub Issue Dependenciesの取得・検証・更新
* 親子関係の検証
* readiness判定
* work start / work finish
* canonicalモードの保存・同期・検証
* CUEスキーマおよびslicesの検証
* CLIのコマンド登録・引数・JSON出力
* Dashboardのデータモデル
* Dashboardの構造グラフの描画方式
* Dashboardのレイアウトアルゴリズム
* Dashboardの状態管理・フィルタリング
* 既存のテスト・CI

以前の調査では、0.5.0のcanonicalモードにおいて、GitHubがScopeの構造を管理し、canonicalブランチが仕様本文を管理していることを確認しています。

ただし、現在の実装がさらに変更されている可能性があるため、以前の情報をそのまま現在の仕様として扱わず、実際のコードと設計文書を確認してください。

⸻

20. 実装の優先順位

すべての機能を一度に実装するのではなく、以下の単位に分割することを推奨します。

Phase 1：Milestoneの基盤機能

* GitHub Native Milestoneの取得
* Milestoneの識別子とドメインモデル
* owner / orderの構造化メタデータ
* 同一owner内の順序管理
* MilestoneへのIssueの割り当て
* 既存の構造スナップショットとの統合
* 基本的なCLI操作
* 整合性検証
* GitHubとの同期・取得

Phase 2：DashboardのRoadmap View

* Milestone別のグルーピング
* Milestone順序に基づく直列配置
* Issue Dependenciesに基づくTopological Layering
* 階段状のGantt Chartの描画
* 並列実行可能なIssueの同列表示
* 依存関係の可視化
* 未詳細化のMilestoneの表示
* Milestone概要とIssue詳細の展開・折りたたみ

Phase 1とPhase 2を、今回の機能追加の中心となる必須範囲とします。

Phase 3：既存Structure Viewへの統合

* Milestone所属ラベル
* Milestoneオーバーレイ
* 選択時のハイライト
* 親Scopeへの集計表示
* 外部依存の強調
* Structure ViewとRoadmap Viewの連携

Phase 4：段階的詳細化の高度化

* 将来Milestoneへの未詳細化要件の割り当て
* CUEスキーマとの統合
* 必要に応じたMilestone単位の仕様書
* Milestone達成条件の検証
* 既存の完了処理との整合
* 必要に応じた後続Milestoneの実行開始制御

Phase 3およびPhase 4についても導入を想定していますが、既存実装への影響に応じて独立したIssueやEpicに分割してください。

初期導入で不要な機能

* Milestone間のDAG
* Milestone間の並列実行
* Milestoneの多重所属
* Milestoneの複雑なネスト
* GitHub Projectsへの必須依存
* 独自のプロジェクト管理データベース
* 実時間・工数推定ベースのスケジューリング
* リソース制約を考慮したスケジューラー
* AIモデルの自動選択
* 高度なクリティカルパス分析
* 複雑なBubble Setsの領域描画

これらの機能を将来追加できることは望ましいですが、将来の可能性だけを理由に過剰な抽象化や汎用化を行わないでください。

⸻

21. テスト・受け入れ条件

少なくとも以下のケースを検証してください。

Milestone管理

* Milestoneを新規作成できる。
* GitHub上にMilestone情報が保存される。
* 異なる環境から同じMilestoneを取得できる。
* orderの昇順で表示される。
* 順序を変更してもMilestoneの識別子が変わらない。
* 途中にMilestoneを追加できる。
* 同一owner内の順序重複を検出できる。
* 破損したメタデータを検出できる。
* Spec-Dock管理外のMilestoneを破壊しない。
* Issueが存在しないMilestoneも管理できる。
* GitHub Web UIからの変更が取得結果に反映される。
* GitHub取得失敗や書き込みの部分失敗を適切に扱える。

所属関係

* 複数のEpicにまたがるIssueを一つのInitiative Milestoneに所属させられる。
* 一つのEpicのIssueを複数の異なるMilestoneに分けられる。
* Milestoneの所属を変更しても、既存の親子関係は変わらない。
* GitHub Native Milestoneの単一所属制約を守る。
* 親Scopeの直接所属と子孫Scopeからの集計を区別できる。
* 不正な所有関係や参照を検出できる。
* Milestone未所属のIssueも従来どおり管理できる。

Gantt Chart

* 依存関係がないIssueが同一レベルに配置される。
* 直列依存が階段状に配置される。
* 分岐・合流を持つIssue Dependenciesを正しく配置できる。
* 複数の前提Issueを持つIssueが、すべての前提より後ろに配置される。
* Milestone間はorderに従って直列に配置される。
* Milestone間の工程が並列配置されない。
* Milestoneをまたぐ依存関係を適切に表示できる。
* Milestoneの順序とIssue Dependenciesの矛盾を検出できる。
* 祖先Scopeの依存関係を考慮できる。
* 循環依存や不明な依存関係を正常な計画として表示しない。
* 同一データから安定したレイアウトが生成される。
* Issueが存在しない将来のMilestoneも表示できる。
* 横軸が具体的な日時や工数を表すと誤認させない。

Dashboardおよび既存機能

* 既存のInitiative / Epic / Issue構造グラフが維持される。
* Milestoneを利用していない既存プロジェクトに悪影響がない。
* Milestone情報の有無によって親子関係が変わらない。
* Milestoneのオーバーレイを切り替えられる。
* GitHubの状態とDashboardの状態が整合する。
* GitHub標準の進捗とSpec-Dock独自の達成判定を混同しない。
* 大規模なIssue数でも基本的な表示・操作が成立する。
* 既存CLI、work start、work finish、canonical同期、CUE検証などに意図しないリグレッションがない。

ドメインロジック、API連携、レイアウト計算、Dashboard描画について、それぞれ適切な粒度の自動テストを追加してください。

⸻

22. 開発の進め方

今回の機能追加は、既存のアーキテクチャ、CLI、GitHub構造取得、Dashboard、仕様管理にまたがる変更です。

一つの巨大なIssueとして一括実装するのではなく、必要に応じてInitiative、Epic、Issueへ適切に分解してください。

まず以下の作業を実施してください。

1. 現行Spec-Dockの実装・仕様・設計思想を調査する。
2. GitHub Native MilestoneとAPIの実際の制約を確認する。
3. 今回の要求事項と現行実装との差分を整理する。
4. 既存機能の再利用可能性と影響範囲を分析する。
5. 複数の実装方法を比較し、最もシンプルで保守性の高い方式を選択する。
6. 未確定事項、トレードオフ、互換性、運用上のリスクを整理する。
7. Requirement、Design、Planを現行Spec-Dockの規約に従って作成する。
8. 実装単位を分割し、依存関係と実行順序を定義する。
9. 仕様レビューと検証を行った上で、承認された範囲の実装を進める。
10. テスト・レビュー・検証結果を記録する。

現在のSpec-Dockの設計思想に反する部分や、要求事項に潜在的な矛盾がある場合は、そのまま実装せず、問題点と改善案を提示してください。

特に、Milestoneの順序による表示と実行開始制御、Initiative単位とEpic単位のMilestoneの共存、CUEによる未詳細化計画の管理については、実装前にセマンティクスを明確化してください。

既存仕様やデータの破壊的な変更、既存GitHub Milestoneの削除、無断での大規模な再分類などは行わないでください。

⸻

23. 最終的に実現したい状態

最終的には、Spec-Dockにおいて以下の二つの観点から開発計画を把握できる状態にしたいと考えています。

機能・責務の構造

既存のInitiative、Epic、Issueによるネスト構造とIssue Dependenciesを活用し、何を開発するのか、どの機能がどの責務を持つのかを把握できる状態。

ここにMilestone情報をオーバーレイ表示することで、各機能やIssueがどの達成段階に属するかを確認できるようにします。

段階的な実行計画

Milestoneを直列に配置し、各Milestone内部のIssueを依存関係に基づいて階段状のGantt Chartとして可視化することで、どの順番で開発するのか、どの作業を並列実行できるのか、どの段階で何を達成するのかを把握できる状態。

将来のMilestoneについては、詳細なIssueや設計が存在しなくても、達成目標と概略計画を管理できるようにします。

そして、これらの構造情報はGitHubを唯一の正本とし、すべての開発環境で同じ情報を取得・可視化できるようにします。

今回の機能追加の本質は、Spec-Dockを単なる仕様管理・Issue管理ツールから、長期的な目標と短期的な実行計画を結び付け、技術環境や実装結果の変化に応じて計画を段階的に具体化できる開発管理基盤へ発展させることです。

この目的を踏まえ、既存設計を尊重しながら、必要十分な機能をシンプルなアーキテクチャで実現してください。