"""Publish actual original-score success plus the frozen unseen-cadenza failure."""
import hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round14';load=lambda p:json.loads((ROOT/p).read_text())
for name in ['report.html','evaluation-summary.json']:
    prior=ROOT/name.replace('.html','-round13.html').replace('.json','-round13.json')
    if not prior.exists():shutil.copy2(ROOT/name,prior)
op53=load('round14/op53-new-entrypoint-evaluation.json');native=load('round14/native-owned-final/results.json');regression=load('round14/final-verification.json')
assert op53['old_selected_checks_passed']==51 and op53['all_four_cadenzas_pass']and native['all_four_native_pass']and native['exact_native_matches']==242
retained=[]
for name,record in [('moonlight','round13/moonlight-native-final.json'),('schubert','round13/schubert-native-final.json'),('pathetique-frozen','round13/pathetique-native-final.json'),('mozart-frozen','round13/new-work/native-verification.json')]:
    proof=load(record);candidate=OUT/'final-verified'/name/'candidate.musicxml';assert hashlib.sha256(candidate.read_bytes()).hexdigest()==proof['candidate_sha256']
    assert proof['all_source_notes_pass_after_independent_import']
    retained.append({'case':name,'native_pitch_timing_events_retained':proof['expected_pitched_events'],
        'final_candidate_byte_sha_matches_existing_native_proof':True,'candidate':str(candidate),'native_proof':str(ROOT/record)})
(OUT/'native-regression-identity.json').write_text(json.dumps(retained,indent=2))
summary={'date':'2026-11-11','round':14,'general_goal_complete':False,
    'conclusion':'Original Op53 current reusable pipeline reaches51/51 selected checks and242/242 complete four-cadenza events, with actual native import. Frozen new Op45 free cadenza fails216/256; general zero-error not established.',
    'op53_current':op53,'op53_independent_native_cadenzas':native,'regression':regression,
    'source_controls':load('round14/source-controls/results.json'),'retained_whole_development_pages':retained,
    'new_op45_frozen_failure':load('round14/new-work/frozen-test-evaluation.json'),
    'new_op45_native_failure':load('round14/new-work/native-failure-verification.json'),
    'frozen_inference_code_and_later_change':'All46 files verified unchanged at new inference completion. Later source_cadenza.py fixes old Rhapsody companion prefix, restricts accidental boundary fallback and rejects an Arabesque duplicate; exact inference version retained and SHA-matches initial freeze.',
    'known_limits':['Op45 has256 events but40 wrong/misregistered/misaltered note events, final system lacks full free-cadenza and octave continuity',
       'Actual clef-erasure remains unresolved, model-derived clef/meter context is still used',
       'Op27 original6/8 remains baseline3/4, cross-page8va/15ma unimplemented',
       'No whole14-page score certification;51checks+242cadenza are specified subsets',
       'Slurs/ties/dynamics/engraving not certified; independent importer retains slur warnings'],
    'performance_seconds':None,'fixed_free_cadenza_tuplet_ratio':False,'reference_used_by_inference':False}
(ROOT/'evaluation-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
links=' · '.join(f'<a href="round14/final-verified/op53-page-{i:02}/candidate.musicxml">第{i}页</a>'for i in range(1,15))
page='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>通用乐谱识别实测 · 第十四轮</title>
<style>body{max-width:1120px;margin:36px auto;padding:0 24px;font:17px/1.7 system-ui;color:#253249;background:#f6f8fb}section{background:white;padding:24px 30px;margin:22px 0;border-radius:14px}h1{font-size:32px}h2{font-size:24px}table{border-collapse:collapse;width:100%}td,th{padding:12px;border-bottom:1px solid #dce3eb;text-align:left}a{color:#175aab}img{max-width:100%;border:1px solid #dde4ed}code{overflow-wrap:anywhere}.ok{color:#176a4e}.bad{color:#a83d35}.small{font-size:14px;color:#59687b}</style>
<h1>原Op.53达到51/51与四华彩242/242；通用目标仍未完成</h1><p>2026-11-11 · 第十四轮 · 实际源图、当前源码、独立导入、冻结新作失败保留</p>
<section><strong class="ok">当前可复用流水线已恢复原谱的目标结果。</strong><p>原Op.53完整14页实际checkpoint509基线保留，当前通用源码重新读取实际符干／连梁／加线／变音及声部关系。51项原谱检查全部通过，四段华彩的完整音高序列、双手起点对齐、八分书写顺序与自由记谱全部通过，共242/242。第4、7、14页另走实际公开入口，输出与最终回归文件字节相同；没有回退到历史专用答案。</p><p class="bad">冻结后新作Op.45完整256音华彩，256个音都在，但联合音高／谱表／顺序／书写时值仅216/256。独立Verovio导入同为216/256，末行自由记谱／8va续接仍有错误。原谱目标通过不等于任何新谱无错。</p></section>
<section><h2>本轮结果</h2><table><tr><th>对象</th><th>实际结果</th><th>验收范围</th></tr>
<tr><td>原Op.53指定检查</td><td class="ok">51/51</td><td>完整14页候选上的指定音高／时值检查；不是全谱准确率</td></tr>
<tr><td>原四段完整华彩</td><td class="ok">50＋64＋64＋64＝242/242；独立导入同样通过</td><td>完整源序列、两条逻辑线、前置和弦、双手书写起点、八分占位、无固定连音比例</td></tr>
<tr><td>旧33页当前源码回归</td><td>29页音乐事件保持；4页Op.53有本轮源图修复；全部XSD有效</td><td>旧440个核准开发片段音符保持；不把33页算作独立新作</td></tr>
<tr><td>已核准整页</td><td>月光200、舒伯特220、悲怆267、莫扎特230，独立导入证明对应的最终文件字节保持</td><td>指定页音高与节奏；其他页和表达记号未认证</td></tr>
<tr><td>冻结新作Op.45末页华彩</td><td class="bad">256事件；联合正确216/256，实际导入216/256</td><td>完整三行64次双音攻击／每手，共256音；原4页PDF只测末页华彩</td></tr></table>
<p><a href="round14/op53-new-entrypoint-evaluation.json">51项与四华彩完整评估</a> · <a href="round14/native-owned-final/results.json">实际导入242音</a> · <a href="round14/final-verification.json">33页回归与440音保持</a> · <a href="round14/new-work/frozen-test-evaluation.json">Op.45新作失败</a></p></section>
<section><h2>通用源码修复了什么</h2><p><code>beam_endpoints.py</code>重新读取密集长梁的符干端点：如果符干穿过一条候选线后仍长距离继续，就不能把这条线当作该音的真实梁。扫描谱的谱线延长和弧线曾因此抢走音头。真实多梁先找外侧梁，普通短梁不受这个长梁规则接管。</p><p>原检测器搜索的符干最长15个谱线间距，但跨上下两谱表的实际长符干更长。只对已有至少12个实接点、长度至少20个间距的源梁，扩到32间距；要求实际头部、实际整条路径、端部接触、有限白色断口，而且路径不能借用中途另一个音头的符干。第4、7页各恢复3个实际漏接点，第14页恢复分到错误候选的长符干；不按预期音数补音。</p><p><code>source_prefix_chords.py</code>以实际同列音头重组被模型拆开的初始和弦，再把跨谱表长梁绑定到源图端点最近的已建立和弦声部。跨手不等于换逻辑声部。范围检查还区分同起点另一手的真实和弦，与华彩内部不应重复保留的模型音。</p>
<img src="round14/previews/op53-p14-cadenza-1.png" alt="当前源码输出的第14页完整自由华彩，两条逻辑线和前置和弦">
<p><code>ledger_pitch.py</code>在少量残损加线给出不一致的间距时，用最近真实加线作锚点，独立五条谱线作间距尺，避免把远音外推错一级；不降低高音原有多锚门槛。第4页A1/C2修正；第8页另一个非原目标音A1→B1也已对照实际两条低加线图像，未宣称整小节认证。</p><p><code>broken_natural.py</code>读取残损还原号的两条宽横块、上左／中左／下右符干碎片及相反侧缺乏竞争笔画，且要求CNN不确定提议与之相符。不能仅因模型次优猜natural就修音。密集交错线的变音窗口回退只沿同一物理谱表的相邻同梁攻击，避免误遮住另一手的真重升号。</p>
<p class="small">上述是有限条件下的通用图像规则，无谱名、页号、固定音高序列或预期音数。上下文谱号／拍号仍部分模型派生，任意复调、损坏扫描和跨页延续尚未全部覆盖。</p></section>
<section><h2>14项实际图像控制与回归修正</h2><p>14/14通过：擦实际长符干或音头就不能恢复它；穿过式假梁被拒；擦前置和弦音头就不重组；擦加线就不再依赖该锚点；擦还原号任一横块或上左碎片就不能认natural，添加竞争右上符干也拒绝；整体平移后残损字形保持。</p><p>回归没有隐藏早期失败：旧检测阶段的缓存曾让《夜曲》少4音、《爱之梦》多2音，改用当前检测器重读原图后全部音乐事件保持。真实《狂想曲》首和弦曾被跨谱表范围规则误删，修正同起点另一声部的前置和弦边界后，原47音及其他音乐事件保持；《Arabesque》一次出现重复初音，加入同谱表同列已重建头的去重约束后恢复。早期错误、异常和修正产物分别保留。</p>
<p><a href="round14/source-controls/results.json">14项控制</a> · <a href="round14/final-verified/results.json">最终33页逐页结果</a> · <a href="round14/preserved440-verification.json">旧440音保持</a> · <a href="round14/historical-originals-integrity.json">历史专用14页与旧包字节核对</a></p></section>
<section><h2>真正未见的新华彩：Op.45失败</h2><p>下载前冻结46项源码、模型和字体，事先选最后PDF页；实际完整PDF入口结束时46项保持，之后才下载作者LilyPond。源作者Keith OHara，Mutopia1776，Public Domain，采用Herrmann Scholtz版。参考按整段RH/LH各64次双音攻击、三系统完整核准，起始绝对音区由原谱读出；作者源码仅在评估侧解析相对记谱。</p>
<img src="round14/new-work/last-page-preview.png" alt="冻结新作Op.45最后一页，完整三行自由华彩">
<p>华彩区域输出256个记谱音符事件，数目正确；但第7、8局部小节的密集变音和音区仍错，第9局部小节最后4次双音攻击未完整续接自由／8va。40音联合字段错误，实际独立导入也只有216/256。不能靠数目正确宣称识别成功。本轮没有用该新作调整识别规则。</p><p>冻结后为旧《狂想曲》及《Arabesque》回归修正了source_cadenza.py，并限制密集变音窗口回退；实际推理时的该文件已单独保存，SHA与事前冻结严格相同。其余45项仍保持，原新作首次失败产物未重跑或覆盖。</p>
<p><a href="round14/new-work/frozen-before-new-work.json">冻结46项</a> · <a href="reference/op45-cadenza256-manual-author-source.json">完整256音评估参考</a> · <a href="round14/new-work/native-failure-verification.json">独立导入失败</a> · <a href="round14/op45-independent-test/page-04/source.candidate.musicxml">首次失败候选</a></p></section>
<section><h2>可复跑入口与交付</h2><pre><code>F:/workspace/omr-research/.venv-comparison/Scripts/python.exe run_free_cadenza.py
  --pdf INPUT.pdf --out EMPTY_DIRECTORY
  --glyph-model accidental-cnn/experiment3/model.pt --measured-tuplets
  --source-accidentals --source-clock --short-octaves --local-source-rhythm
  --long-source-beams</code></pre><p>命令按shell规则续行；工作目录F:\\workspace\\omr-research\\general-omr。支持PDF或同图缓存，旧文件不覆盖。自由华彩的八分值是书写顺序占位，不宣称固定演奏时长；真实有量连音保留比例。</p><p>原Op.53最终14页可编辑文件：LINKS</p><p><a href="round14/REPRODUCE.md">复现说明</a> · <a href="general-omr-round14-op53-51-cadenza242-native-tested-20261111.zip">源码与实测资料包</a> · <a href="evaluation-summary.json">完整机器结果</a> · <a href="report-round13.html">上一轮报告</a></p>
<p class="bad">通用目标仍active：需要解决新Op.45完整华彩，真实谱号／拍号独立验证（旧擦谱号反证和Op27的6/8尚未修复）、跨页8va/15ma、全谱与连线／力度等。51/51与242/242是用户原谱的明确范围，不能扩写成全14页所有符号全对。</p></section></html>'''.replace('LINKS',links)
(ROOT/'report.html').write_text(page,encoding='utf-8')
checkpoint='''## 第十四轮检查点（2026-11-11，优先于以下历史）

进展：当前通用源码在原Op53达到51/51和四华彩完整242/242，并实际Verovio导入通过；冻结新作Op45三行自由华彩失败216/256。goalactive未完成。原源与历史专用结果保留。实际项目F:\\workspace\\omr-research\\general-omr；旧Audiveris cwd不要改。

- 新rhythm/beam_endpoints.py：只密集长梁（>=20unit且>=12actualcontacts）排through-stem假接点，先量multi-beam outerrail再读越过端点1.2–2.5unit的continuedink。实长stem从15cap扩32unit，requirefilledhead、path>=.80、maxgap<=.8unit、两endpoint>=.75、不得穿过另一sourcehead；restoreactualstem，不按count补音。p4/p7各3，p14回收多raw重复source接点，统计recovered8不等8新音。--long-source-beams接actualdetect→refine→consolidate。
- 新rhythm/source_prefix_chords.py：拥有actual同列heads的初始和弦按majority原voice重组（p14 LH5/6/6→6），真实rail endpoint到已建立prefixcolumn的最近距离绑定voice。上跨staff第一音仍在lower，不能用firstheadphysicalstaff代表logicalvoice。RH融合chord仅一个ownedF4，其余原chordidentity保留，voicebinding有源头而非来源全certified。
- source_cadenza.py：crossstaff华彩全system extent去掉内部假preservednote，但同起点另一声部且同staff同列无重建头时保留truecompanionprefix（修Rhapsody）；否则Arabesque会重复首C#4。actualmodelnotes/refs不用于补源图。glyphleftfallback仅相邻samephysicalstaff且samecrossrail，避免Rhapsody交手中首真A##被遮；p7 wornnatural需要fallback避免前stemcorner污染。
- 新broken_natural.py：两宽crossbars，实upperleft/middleleft/lowerright fragments，opposingstems竞争拒绝，结合CNN uncertainproposednatural，不凭弱confidence硬抬。p7 A5实natural修复。ledger_pitch.py短1–2anchor拟合spacing偏离>.09时使用nearestactualledger+独立5staffline ruler，residual<.32；p4G1→A1、Db2→C2（原printedkey/actualnatural作用保持）。p8localm16staff2onset3/2 A1→B1另增一音，经实际图两低ledger核读，只认证此音非整bar。

### 当前最终结果、真实入口与回归

- round14/final-verified是最终33page当前source重建＋全部postpasses＋canonicalization，最终frozen文件身份保持。op53-final-pages.json→op53-new-entrypoint-evaluation.json：完整14页51/51，4cadenzas50+64+64+64=242，alltrue，voice编号任意、完整sequence/prefix/dualhandonset/freeeighths全验。没有历史fallback。
- runner-op53-page04/page-04实际入口sha5fb72a401b1c01c09f08941474053c30d04d325eaf6ed4edabce171f6e0042c8；page07 sha1efd4a2d15c8073ffcdbf056aa4492b4791ed8cc8e7d0330bd3c0906d1d25a37；page14 sha02cf7a25d0e5932d3523233d68fa0d3d0ab74bd0b7adfd830853e5937960bf7f。都--case实际detect新raw+--long-source-beams，其SHA与最终重建相同。原14页modelcache实际round11 checkpoint509没重跑。
- native-owned-final/results.json真正Verovio导入四摘录242/242pitch/onset/duration；quarter只是freewrittenorderplaceholders，performance_secondsnull，没固定ratio。早期p14excerpt插空attributes导致Staff2告警已修评估摘录，不是recognition；最终只slurwarnings。原整14page所有notes/slurs未fullcertified。
- source-controls/results.json14/14actualpixelcontrols，已在最终source版本rerun后freeze一致：erase长stem/head、假railthrough拒绝、prefixerase、ledgererase、natural2crossbars/upperleft删除、添加竞争上右stem、natural平移。不是14新score。
- final-verification.json33pages，全XSD；只有Op53p4m5/p7m5/p14m1与p8m16变，其余29完整音乐events保持（courtesyaccidental显示不作音乐变动）。旧440片段全保留，preserved440-verification。Moonlight200、Schubert220、Pathetique267、Mozart230最终SHA与原nativeproof一致，native-regression-identity.json记录。
- 保留full-regression/final-regression早期失败！旧round7/round5/round6 rawcache不兼容新beamdetector导致Nocturne漏4/Liebestraum多2，fresh actualdetector恢复精确旧音乐；不能用旧raw跑新source误称regression。Rhapsody真实prefix误删导致Missingcopiedchordroot，修prefixcompanion后通过，另fallback错误遮A##亦修。Arabesque曾重复初音已修。最终final-verified以current已实际检测的beamgraph重建所有33page，原baseline未动。sourceghostrun runner-p14-wrong-mask因误传p7mask被hashgate拒绝，目录保留失败，未改mask／源图。
- 历史专用14页与上一轮ZIP逐字节核对保持，historical-originals-integrity；homr/Audiveris原仓clean。本地新文件只general-omr及独立source克隆。

### 冻结后新作Op45失败，下一步

事前冻结46项，选lastPDFpage4，然后下载Mutopia1776 ChopinPreludeOp45 PublicDomain KeithOHara/HerrmannScholtz版，PDF4pages。actualPDF入口round14/op45-independent-test exit0：m7/8target，sourceheads240，末行m9另16baseline事件，整个cadenza实际256notes都在。beforefinalsourcefix时46files在infer完成后verifiedunchanged，之后下载authorly只评估。authorfullrhCadenza/lhCadenza各64双音，整三系统256note参考reference/op45-cadenza256-manual-author-source.json；原图手读RHstartingA4/E5、LH C#4/G4，evaluation-only相对chord展开，非model答案生成。前三行localmeasure7=32attacks,8=28,9=4。joint216/256、native-failure-verification同216/256，40错在实际变音／音区，m9不是senza-misura且8va续接不全，不能拿count256当通过。new-work/frozen-test-evaluation.json、首次candidate sha7995042b3e41fe312b4c46b14930c59926531c6eb39e11c6666e70e51ea4a913完整失败不变，其余页／末页非华彩未认证。

source_cadenza.py后来只为旧Rhapsody/Arabesque/fallback回归改；初始46项中只这1项变化，exact inference snapshot round14/new-work/code/rhythm/source_cadenza.py sha50d0d94871aa385a09f86fe9d0b341a66c073940e3167bdcd0c3f0e729901f71匹配原freeze。不是46currentfiles仍全未改；其余45保持。新Op45未调参，本轮后已可作developmentfailure，不再称未来holdout。

下一步必须继续Op45完整256尤其thirdsystem m9free+8va继承、m7/8密集doublechordaccidentals（40错，示例RHF#4成F4/A#4成Ab4）。还须真实clef/meter像素（旧eraseclefFAIL、Op27 6/8vs3/4）、crosspage8va15ma、全谱slur/tie/dynamics与新未见华彩。原51/51+242/242达成不能据此complete通用goal。

报告／summary第14轮；旧13轮报告和ZIP全部保留。新增完整复现包名字general-omr-round14-op53-51-cadenza242-native-tested-20261111.zip，校验见round14/delivery-integrity.json。当前模型/入口/回归全终态，无任务需重启。

---

'''
for name in ['NEXT.md','README.md','ACCEPTANCE.md']:
    p=ROOT/name;old=p.read_text(encoding='utf-8')
    if not old.startswith('## 第十四轮'):p.write_text(checkpoint+old,encoding='utf-8')
(OUT/'REPRODUCE.md').write_text('''# 第十四轮实测复现

工作目录 `F:\\workspace\\omr-research\\general-omr`，Python `F:\\workspace\\omr-research\\.venv-comparison\\Scripts\\python.exe`。

```powershell
$py = 'F:/workspace/omr-research/.venv-comparison/Scripts/python.exe'
& $py run_free_cadenza.py --pdf INPUT.pdf --out EMPTY_DIR --glyph-model accidental-cnn/experiment3/model.pt --measured-tuplets --source-accidentals --source-clock --short-octaves --local-source-rhythm --long-source-beams
```

--case是已实际识别的同图基线，--masks必须源图hash相同。输出必须空目录，保留历史失败。

- 最终33页为final-verified；原14页映射op53-final-pages.json。先前真实baseline推理不重复，使用当前actualsource检测图重建。第4/7/14页另外完整公开--case入口，字节与最终相同。
- evaluate_op53.py只评估；四华彩全部242音参考只在评估读取。verify_native_cadenzas.py实际导入全部四摘录；自由书写placeholder不定义演奏秒或固定连音。
- source_controls.py14项实际像素反证；final_verification.py校验33页、440已核准音、历史专用结果及真实入口一致。旧错误留full-regression/final-regression，最终不要引用它们替代final-verified。
- Op45新作冻结46项后PDF入口，infer结束全部SHA保持，之后下载作者源码；新作完整三行256音但仅216/256字段及native正确，保留失败。后来回归修复改变source_cadenza.py，原推理快照code位于new-work/code/rhythm，严格匹配初始freeze，不重跑首次失败。
- source_prefix_chords、beam_endpoints、broken_natural及ledger/range/window修复没有谱名或固定音高列表。实际谱号／拍号仍有模型上下文、任意跨页／复调未认证。

复现包不是独立安装器；依赖既有homr509、optimal-omr脚本/XSD及Python库。大型ONNX权重仅列SHA，字体Bravura/Leland及OFL保留，Windows字体不分发。新作Mutopia1776 PublicDomain，Keith OHara，采用Herrmann Scholtz版；原PDF、作者ly及来源均保留。历史所有输入／失败／51专用文件不覆盖。
''',encoding='utf-8')
print(json.dumps({'report_updated':True,'op53_checks':51,'native_cadenza_events':242,'new_work_pass':False,'general_goal_complete':False}))
