"""Publish current verified evidence without overwriting historical failures."""
import hashlib,html,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round13'
for name in ['report.html','evaluation-summary.json']:
    old=ROOT/(name.replace('.html','-round12.html').replace('.json','-round12.json'))
    if not old.exists():shutil.copy2(ROOT/name,old)
load=lambda p:json.loads((ROOT/p).read_text())
summary={'date':'2026-11-11','round':13,'general_goal_complete':False,
 'conclusion':'Reusable experimental pipeline now passes Pathetique development page and independently frozen Mozart K545 page1. Original Op53 remains50/51 and1/4 complete cadenzas; no universal zero-error claim.',
 'pathetique_development':load('round13/pathetique-final-evaluation.json'),
 'pathetique_native':load('round13/pathetique-native-final.json'),
 'mozart_frozen_new_work':load('round13/new-work/frozen-test-evaluation.json'),
 'mozart_native':load('round13/new-work/native-verification.json'),
 'moonlight_native':load('round13/moonlight-native-final.json'),
 'schubert_native':load('round13/schubert-native-final.json'),
 'op53_current':load('round13/op53-new-entrypoint-evaluation.json'),
 'community_default':load('round13/community-pathetique/default-evaluation.json'),
 'community_repairs':load('round13/community-pathetique/repairs-evaluation.json'),
 'community_native_raw':load('round13/community-pathetique/native-repairs.json'),
 'community_native_canonical':load('round13/community-pathetique/native-repairs-canonical.json'),
 'pixel_controls':load('round13/pixel-controls/results.json'),
 'regression':load('round13/regression/results.json'),
 'remaining_limitations':['Op53 page14 extra initial A2, cadenzas p4/p7/p14 fail complete sequence/group/onset',
    'Meter and clef context of local source rhythm still model-derived, not independently pixel-certified',
    'Partial triplets limited to explicit3, owned complete monophonic beams, established preceding tail, unique local generator fit; arbitrary polyphony unsupported',
    'No new blind cadenza passed in this round; Mozart new-page positive exercises ordinary notes/rests/clef/naturals, no local repair fired',
    'Cross-page octave context, original Op27 meter6/8, actual clef-erasure counterfactual, ties/slurs/dynamics/beam engraving and whole multi-page scores remain unverified'],
 'free_cadenza_performance_seconds':None,'reference_used_by_inference':False}
(ROOT/'evaluation-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
page='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>通用乐谱识别实测 · 第十三轮</title>
<style>body{max-width:1120px;margin:36px auto;padding:0 24px;font:17px/1.7 system-ui;color:#253249;background:#f6f8fb}section{background:white;padding:24px 30px;margin:22px 0;border-radius:14px}h1{font-size:32px}h2{font-size:24px}table{border-collapse:collapse;width:100%}td,th{padding:12px;border-bottom:1px solid #dce3eb;text-align:left}a{color:#175aab}img{max-width:100%;border:1px solid #dde4ed}code{overflow-wrap:anywhere}.ok{color:#176a4e}.bad{color:#a83d35}.small{font-size:14px;color:#59687b}</style>
<h1>可复用实验流水线，尚不能承诺任意谱无错</h1><p>2026-11-11 · 第十三轮 · 本地实际PDF、冻结后新作、独立MusicXML导入验收</p>
<section><strong>新作莫扎特K.545第一页通过，原Op.53仍未全部通过。</strong><p>下载新作前冻结43项代码、模型与字体，完整入口只输入PDF；跑完后才下载作者LilyPond源码用于评估。第一页14小节230个音符、13个休止，全部音高／谱表／局部起点／时值／书写类型与附点匹配；Verovio实际导入也230/230匹配，总56四分单位。本页没有触发修复。</p><p>《悲怆》第一页之前的失败已通过源码修复，267/267实际导入音符通过；它是开发样本。原Op.53仍50/51检查、1/4完整华彩，不能用旧专用51/51代替当前通用结果。</p></section>
<section><h2>跨作品测试</h2><table><tr><th>谱例</th><th>音高与时序结果</th><th>证据性质</th></tr>
<tr><td>莫扎特K.545第一乐章第1页</td><td class="ok">230/230音符，243/243音符及休止字段；独立导入230/230</td><td>冻结后新作品；14小节全页，其他4页未测；没有新增语义修复</td></tr>
<tr><td>《悲怆》第二乐章第1页</td><td class="ok">267/267音符，272/272事件；独立导入从173/267升至267/267</td><td>本轮开发修复；16小节全页，其他4页未测</td></tr>
<tr><td>《月光》第一乐章第1页</td><td>独立导入200/200，48四分单位</td><td>既有开发回归，事件保持；其他22页未验</td></tr>
<tr><td>舒伯特Op.90 No.2第1页</td><td>独立导入220/220，含弱起共58四分单位</td><td>既有开发回归，事件保持；其他12页未验</td></tr>
<tr><td>用户原Op.53完整14页</td><td class="bad">仍50/51检查，四华彩1/4完整通过</td><td>本轮新后处理回归保持；不是全谱准确率</td></tr></table>
<p class="small">《悲怆》267指记谱声部事件，包含共享同音头的两种时值，不能解释成267个独立物理音头。以上是指定页音高与节奏验收，连线、力度、指法及原梁排版未认证。</p>
<p><a href="round13/new-work/frozen-test-evaluation.json">莫扎特逐项评估</a> · <a href="round13/new-work/native-verification.json">莫扎特独立导入</a> · <a href="round13/mozart-independent-test/page-01/source.candidate.musicxml">莫扎特可编辑整页</a> · <a href="round13/pathetique-native-final.json">悲怆独立导入</a> · <a href="round13/op53-new-entrypoint-evaluation.json">原Op.53真实失败</a></p></section>
<section><h2>本轮修复的通用机制</h2><p>partial_source_rhythm.py读取实际印刷3、完整物理连梁和逐音头墨迹，从已建立的普通伴奏尾部识别局部3:2；只在唯一的局部重放能使小节符合拍号时接受。第二组省略重复3时，要求完整等值邻接组。中间谱号变化不应让同一逻辑伴奏突然换声部。修改符号后重放原生成器，连同低音休止的起点一起更新。</p>
<img src="round13/bar8-source.png" alt="悲怆原谱局部三连音，第二组省略重复3，跨越谱号变化">
<p>dual_stem_values.py证明共享实音头右侧向上双梁、左侧向下无符尾持续符干，同时要求向下符尾侧为真实清晰纸面。只在实际双符干证据下允许第二逻辑声部借用同一音头，不放松全局一对一匹配；C3持续声部从八分恢复四分。</p>
<img src="round12/new-work/bar14-bass-source.png" alt="原谱共享C3头，上行为16分，下行为无符尾四分">
<p>完整入口新增 <code>--local-source-rhythm</code>。最终按完整逻辑声部规范序列化，并独立导入检查。保留候选原音高、变音与表达记号，非目标小节事件集合严格不变。</p>
<p><a href="round13/runner-pathetique-final/page-01/source.candidate.musicxml">悲怆最终整页MusicXML</a> · <a href="round13/pathetique-final-evaluation.json">272事件完整核准</a> · <a href="round13/previews/pathetique-bar08-corrected.musicxml">第8小节可编辑摘录</a> · <a href="round13/previews/pathetique-bar14-corrected.musicxml">第14小节摘录</a></p>
<p class="small">当前局部规则仍以模型拍号／谱号为上下文，尚非原图独立认证。完整单音梁、明确3、先前已建立声部、唯一时序修复是限制条件；其他比例、休止混合连音、任意复调不能自动推广。摘录为节奏核对用，连梁排版未恢复。</p></section>
<section><h2>反证与回归</h2><p>9/9实际像素控制通过：擦印刷3、第一或第二组梁、第二组音头、上符干、下符干，或实际添加下符尾，均拒绝相应修复；全部源几何随图平移后两种修复保留。缓存模型符号与梁候选不替代真实像素。</p>
<p>32页旧样本的新模块回归：仅《悲怆》目标第8、14小节改变，其余31页精确事件集合保持，全部XSD通过。回归页与开发页有重复，不当作32个独立新作。原Op.53第14页首和弦多A2、第4页华彩缺3、第7页多2、第14页分组与起点错误仍保留。</p>
<p><a href="round13/pixel-controls/results.json">9项反证</a> · <a href="round13/regression/results.json">32页回归</a> · <a href="round13/new-work/frozen-before-new-work.json">新作前冻结43项</a></p></section>
<section><h2>GitHub社区方案同输入比较</h2><p><a href="https://github.com/fschuh/homr">fschuh/homr</a>提供连音恢复及共享音头时钟选项。此前已测过原Op.53，本轮再测《悲怆》原图：原配checkpoint396仅推理一次，同一批预测分别生成默认／开启修复结果，二者局部联合正确均254/267，开启修复没有改善。</p>
<p>侧录显示第8小节梁组被 <code>lone_short_neighbour</code> 拒绝，共享音头因 <code>bar_already_adds_up</code> 拒绝。原始导出实际导入仅76/267；加本地声部序列化后123/267仍失败。它用396，当前流水线用509，不能把跨模型差异归因于修复算法。新克隆固定为0b9a9d65ca8623e8e6757f1a83ee39be4542156b；实际测试沿用此前同版本本地源码及配套模型。</p>
<p><a href="round13/community-pathetique/default-evaluation.json">默认评估</a> · <a href="round13/community-pathetique/repairs-evaluation.json">开启修复</a> · <a href="round13/community-pathetique/result.json">实际运行记录</a> · <a href="round13/community-pathetique/source.homr.visual.json">拒绝原因侧录</a></p></section>
<section><h2>复跑与剩余工作</h2><pre><code>F:/workspace/omr-research/.venv-comparison/Scripts/python.exe run_free_cadenza.py 
  --pdf INPUT.pdf --pages 1 --out EMPTY_DIRECTORY
  --glyph-model accidental-cnn/experiment3/model.pt --measured-tuplets
  --source-accidentals --source-clock --short-octaves --local-source-rhythm</code></pre>
<p>命令示意换行需按shell续行规则使用；项目目录F:\\workspace\\omr-research\\general-omr。支持PDF和同图缓存，输出独立候选。程序代码、阈值和字体可复用，仍需逐谱验收。自由华彩保留自由记谱，不宣称固定演奏秒数；真实有量连音保留比例。</p>
<p class="bad">目标仍未完成：原Op.53完整242音华彩、真实谱号／拍号验证、跨页8va/15ma、其他复调和整本曲谱、连线／力度均仍有缺口。新作K.545通过不能代表新华彩通过。</p>
<p class="small">谱源：Mutopia998，Alejandro Sierra，2013，CC BY-SA 3.0；原PDF、作者源码、署名与来源保留。作者源码和人工参考仅用于评估。新增参考手动列项的初始总数预估多1，执行前断言发现后按已列原谱事件改为230音＋13休止；未据识别结果补参考。悲怆源Mutopia295，Chris Sawer/Javier Ruiz-Alma，Public Domain。原谱与全部历史失败保留。</p>
<p><a href="report-round12.html">上一轮报告与当时失败</a> · <a href="evaluation-summary.json">完整机器结果</a> · <a href="round13/REPRODUCE.md">本轮复现说明</a></p></section></html>'''
(ROOT/'report.html').write_text(page,encoding='utf-8')
checkpoint='''## 第十三轮检查点（2026-11-11，优先于以下历史）

本轮通用goal仍active未完成，真实进展是《悲怆》开发页修复和冻结新作Mozart K545第一页通过。实际项目F:\\workspace\\omr-research\\general-omr；cwd旧Audiveris worktree不要改。无模型／测试进程待续。

- 新rhythm/partial_source_rhythm.py：实际印刷3、owned单音完整物理梁／actual stacks／head ink、前普通声部尾部、邻接等值省略重复3，只有唯一生成器重放使溢出局部bar精确匹配meter才接受。六音note16→24为真实3:2，中间谱号后位置upper→upper2保留逻辑流，依赖bassrest同时变准。前组首攻击有额外未owned候选时，只读取其已完整owned尾部作为context，不把模糊攻击重建计数。Hough延长到末stem外空白先裁actual stem span再physical_line，未降低像素门槛。meter/clef仍model context未pixel-certified，任意polyphony不支持。
- 新rhythm/dual_stem_values.py：actual上／下符干，filledhead、shortvoice实梁与下flag侧实际clear纸面；只此证明允许未assigned第二samepitch/onset声部借用owned头，保留全局一对一。持续C3 eighth→quarter。下flag反证通过，任意双向复杂混合声部仍限制。
- run_free_cadenza.py --local-source-rhythm，末自动canonicalize，排除已有cadenza/clock/short修复measure，匹配candidate到baseline所有notes AND rests来源身份，不依XMLordinal。LCMdivision，copy新timing/voice/type/ratio，保留candidatepitch/alter/notations；assert pitch/rest multiset与非target完整events不变。完整实际--case入口输出sha517609b23943a2ed700c8eaf8d88211eec6f33225ba0332e021eda2fa9e04948。
- 悲怆最终round13/runner-pathetique-final/page-01/source.candidate.musicxml：267/267pitch/rhythm，272/272含rest字段；round13/pathetique-native-final.json实际Verovio267/267，endpoint32。旧173/267失败保留。这是development，其他4页未测，slur/dynamics/beam engraving未认证。预览因fitz对SVG字体空白，已用sharp真正栅格并目视核查；普通音梁仍baseline旗形，节奏准确不代表原梁排版相同。
- 9/9actual pixel controls round13/pixel-controls（erase3/两梁/head/upstem/downstem/addflag/两平移），owning SHA冻结不变。32页regression仅悲怆m8/m14变，其余31页完整events保持，全XSD。Moonlight200/200、Schubert220/220再次native通过，旧440片段因其measureevents全保持而保留；这些是重叠开发回归不是32独立新作。
- 原Op53 round13/op53-final-pages.json与op53-new-entrypoint-evaluation.json：仍50/51，p14首LH多A2；华彩p2 full50通过、p4 61vs64、p7 66vs64、p14count64但分组prefix错，仍1/4非242/242。旧专用51/51不顶替。
- 社区fschuh已历史测试过，勿再说首次发现。当前克隆homr-fschuh commit0b9a9...，实际infer使用原homr-community-tests/source-fschuh同版本原配396；一次infer两generator variants，default/repairs联合254/267相同，pitch266/267。raw native76/267；本地canonical后123/267仍失败。模型396vs当前509不能做算法单因果比较。round13/community-pathetique保留真实sidecar、拒绝原因lone_short_neighbour/bar_already_adds_up。
- 真正冻结新作Mozart K545第一乐章Mutopia998，Alejandro Sierra2013 CC BY-SA3.0，PDF5页事前选p1。43项源码／模型／字体冻结于round13/new-work/frozen-before-new-work.json；实际run后下载author ly只评估，所有43项未改。完整14bar原图+author source手列reference/mozart-k545-page01-manual-author-source.json，230notes+13rests=243。初估count231多1断言失败，按独立已列事件修正230，无inference改动。round13/new-work/frozen-test-evaluation.json：230/230与243/243，native-verification.json230/230 endpoint56；semantic changes=[]。actual candidate round13/mozart-independent-test/page-01/source.candidate.musicxml sha607d46e69eeb68870d27cbbde0b0d60d8dddb5f5ee8739309b92b21e0f42c5a2。这是一页新作通过，不是新华彩，无局部新rule触发，其余4页未测。

下一步仍须继续原Op53p14prefix／两声部分组与三段失败完整242音、拍号与谱号实际像素认证（旧eraseclef仍FAIL，Op27 6/8仍3/4）、crosspage8va15ma和未见华彩全序列／全谱。不得把一页Mozart普通谱通过当任意谱51/51。报告与summary已13轮，旧12轮报告、旧zip、所有失败保留。自由华彩不承诺固定秒，真实tuplet留比率。

---

'''
for name in ['NEXT.md','README.md','ACCEPTANCE.md']:
    p=ROOT/name;old=p.read_text(encoding='utf-8')
    if not old.startswith('## 第十三轮'):p.write_text(checkpoint+old,encoding='utf-8')
(OUT/'REPRODUCE.md').write_text('''# 第十三轮复现

项目路径 `F:\\workspace\\omr-research\\general-omr`，Python `F:\\workspace\\omr-research\\.venv-comparison\\Scripts\\python.exe`。
`run_free_cadenza.py --pdf INPUT --pages 1 --out EMPTY_DIR --glyph-model accidental-cnn/experiment3/model.pt --measured-tuplets --source-accidentals --source-clock --short-octaves --local-source-rhythm`。
`--case`可用同图基线，`--masks`可重用源hash相同掩膜。空输出目录要求保留以前的产物。

- 悲怆完整实际入口在runner-pathetique-final，最终SHA517609b2...；局部脚本run_local_rhythm.py仅是调试便捷入口，不能当源PDF端到端替代。
- 全部旧页的新增后处理回归 `round13/regress_local_rhythm.py`；已完成结果禁止覆盖，不需重跑原模型。
- 实际像素反证 `round13/pixel_controls.py`，已完成9/9，控制保留stale模型／候选但修改原图。源码SHA与控制相同。
- 新作在mozart-independent-test，第一次infer在下载评估作者源码之前完成；frozen43 SHA全保持。evaluate_mozart.py明确只评估。verify_native_import.py通过真实Verovio MIDI pitch＋timemap，不仅是XML字段。
- 社区源码先前已下载和测试，当前test_community_pathetique.py沿用source-fschuh396，一次新infer，同预测两导出。其模型与当前509不同，跨模型结果不得作因果算法比较。
- 原Op53完整14页当前仍50/51与1/4cadenza。历史专用51/51结果不作回退。

包是源码与复现证据，不是独立安装器。依赖既有homr509、optimal-omr辅助／XSD与Python库；模型权重只列SHA。Bravura/Leland遵循随附OFL，Windows字体不分发。Mozart Mutopia998作者Alejandro Sierra，CC BY-SA3.0；原PDF与作者source、出处和许可证信息保留。LilyPond答案只用于评估，推理不读取。
''',encoding='utf-8')
print(json.dumps({'report_updated':True,'general_goal_complete':False,'mozart_frozen_files':43,'pathetique_native':267},ensure_ascii=False))
