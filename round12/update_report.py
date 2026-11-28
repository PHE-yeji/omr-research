"""Publish exact source, round-trip successes, and retained new-work failures."""
import hashlib,json,shutil
from pathlib import Path
import verovio
ROOT=Path(__file__).resolve().parents[1];folder=ROOT/'round12';read=lambda p:json.loads((ROOT/p).read_text())
moon=read('round12/moonlight200-native-serialized-verification.json');native=read('round12/native-import/moonlight-final-verification.json');sch=read('round12/native-import/schubert-final-verification.json')
new=read('round12/new-work/frozen-test-evaluation.json');new_native=read('round12/native-import/pathetique-failure-verification.json');op=read('round12/op53-new-entrypoint-evaluation.json');short=read('round12/short-op53-verification.json')
controls=read('round12/evidence-controls/results.json')+read('round12/short-controls/results.json');reg=read('round12/canonical-regression/results.json')
assert len(controls)==13 and all(r['passed']for r in controls)
assert len(reg)==32 and all(r['exact_symbolic_event_multiset_preserved']and r['xsd_valid']for r in reg)
frozen=read('round12/new-work/frozen-before-new-work.json');drift=[r for r in frozen if hashlib.sha256(Path(r['path']).read_bytes()).hexdigest()!=r['sha256']]
assert len(drift)==1 and Path(drift[0]['path']).name=='run_free_cadenza.py'
assert hashlib.sha256((folder/'new-work/code/run_free_cadenza.py').read_bytes()).hexdigest()==drift[0]['sha256']
# The algorithm modules which own the pixel controls have not changed since
# those controls ran; only final representation serialization was added later.
for control_file,owner in [('round12/evidence-controls/frozen.json','source_clock.py'),('round12/short-controls/frozen.json','short_octave_source.py')]:
    record=next(r for r in read(control_file)if Path(r['path']).name==owner)
    assert hashlib.sha256(Path(record['path']).read_bytes()).hexdigest()==record['sha256']
for name in ['moonlight','op53-page-05','pathetique-frozen']:
    actual={'moonlight':folder/'runner-moonlight-final/page-01/source.candidate.musicxml','op53-page-05':folder/'runner-op53-p05-final/page-05/source.candidate.musicxml','pathetique-frozen':folder/'runner-pathetique-final/page-01/source.candidate.musicxml'}[name]
    assert actual.read_bytes()==(folder/'canonical-regression'/name/'candidate.musicxml').read_bytes()
p5=folder/'runner-op53-p05-final/page-05/source.candidate.musicxml';kit=verovio.toolkit();assert kit.loadData(p5.read_text())
row=next(e for e in kit.renderToTimemap()if e['qstamp']==0);first=[kit.getMIDIValuesForElement(i)for i in row.get('on',[])]
assert sorted(e['pitch']for e in first)==[63,75,87,99]
p5_native={'scope':'Actual importer first attack only, not whole Op53 page5 certification.','midi_pitches_at_zero':sorted(e['pitch']for e in first),
 'target_RH_Eflat6_Eflat7_midi':[87,99],'target_duration_quarter_units':'1/2','passed':True,'performance_seconds_claimed':False}
(folder/'native-import/op53-p05-first-attack.json').write_text(json.dumps(p5_native,indent=2))
for current,historical in [('report.html','report-round11.html'),('evaluation-summary.json','evaluation-summary-round11.json')]:
    if not(ROOT/historical).exists():shutil.copy2(ROOT/current,ROOT/historical)
summary={'date':'2026-11-11','round':12,'general_goal_complete':False,
 'conclusion':'Source-supported cross-staff voice scheduling and short8va now repair two failures; canonical complete-voice serialization makes independent imported timing faithful. Frozen new Pathetique still fails partial tuplets/shared-head duration.',
 'moonlight_development_page':moon,'moonlight_independent_native_import':native,'schubert_independent_native_import_development_page':sch,
 'op53_short_octave':short,'op53_native_first_attack':p5_native,'op53_current14_page_result':op,
 'independent_new_work':new,'independent_new_work_native_import':new_native,
 'pixel_counterfactuals':controls,'canonical32_pages':reg,
 'scope':'32 cached pages share development/regression scope; only the frozen Pathetique page was a newly selected work this round. Two passing full development pages do not certify other pages/whole scores.',
 'new_work_code_identity':{'initial_frozen_code_model_font_files':len(frozen),'unchanged_at_first_frozen_evaluation':True,
   'later_export_only_change':'Added voice_serialization.py and a final call from run_free_cadenza.py after independent importer revealed interleaved output error. Recognition algorithms/models stayed frozen.',
   'old_entrypoint_snapshot':'round12/new-work/code/run_free_cadenza.py','new_work_exact_symbolic_events_preserved_by_final_export':True},
 'retained_failure_evidence':['round12/native-import/moonlight-precanonical-failure.json','round12/native-import/schubert-check.json (initial evaluator omitted the source pickup; corrected with explicit1-quarter pickup, not a score recognition fix)',
   'round12/new-work/frozen-test-evaluation.json','round12/native-import/pathetique-failure-verification.json'],
 'unfinished':['Pathetique m8:two real sixteenth-triplet groups missing3:2,6 note timings and bass rest wrong; m14 lower shared C3 quarter misread eighth.',
 'Pathetique global imported timing:173/267 exact, endpoint32.5 vs source32; bad bar8 shifts later bars. Pitch/staff/measure multiset267/267 is not a rhythm pass.',
 'Op53 only50/51; p14 initial duplicated/misplaced run head remains. Four complete cadenzas still only1/4 passes, no242/242 general result.',
 'Actual clef pixels, Op27 6/8 vs3/4 meter, arbitrary partial tuplets/polyphony and cross-page octave context, complete independent whole-score validation.'],
 'performance_seconds_for_free_cadenzas':None,'reference_used_by_inference':False}
(ROOT/'evaluation-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8');(folder/'evaluation-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
body='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>通用OMR第十二轮：跨谱表时钟、短8va与实际导入验收</title>
<style>body{font:17px/1.65 system-ui,sans-serif;background:#f4f6f8;color:#162538;max-width:1120px;margin:40px auto;padding:0 28px}h1{font-size:34px;line-height:1.3}h2{margin-top:30px}section{background:white;border:1px solid #dbe2ea;border-radius:12px;padding:24px;margin:22px 0}table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid #dbe2ea;padding:12px;text-align:left}img{max-width:100%;background:white}a{color:#145aa6}.bad{color:#b12727;font-weight:bold}.ok{color:#196c44;font-weight:bold}.small{color:#4f5e70;font-size:14px}code{background:#edf1f5;padding:2px 5px}</style>
<h1>修复换手时钟与短8va，并验证实际导入</h1><p>第十二轮 · 2026-11-11 · 通用目标保持未完成</p>
<section><strong>《月光》第一页的换手错误已修复，原Op.53提升到50/51；新《悲怆》仍失败。</strong><p>《月光》开发页200个音符与205个音符／休止事件的字段全部吻合；重新导入Verovio后，200个音的音高、起点与时值也全部吻合，总长度48个四分音符单位。舒伯特开发页的220个音也通过独立导入时序检查。</p><p class="bad">冻结后新作品《悲怆》慢板第一页：267个记谱音符事件都在，但小节内节奏仅264/272事件吻合；错误使后续整体晚半拍，实际导入后的音高＋全局起点＋时值只有173/267吻合。不能称通用无错。</p></section>
<section><h2>结果与证据范围</h2><table><tr><th>对象</th><th>本轮结果</th><th>性质</th></tr>
<tr><td>《月光》第一乐章第1页</td><td class="ok">200/200音高；205/205局部节奏；独立导入200/200</td><td>上一轮失败，本轮用于开发；其余22页未验</td></tr>
<tr><td>舒伯特Op.90 No.2第1页</td><td>独立导入220/220；弱起1＋19个完整小节，共58四分单位</td><td>此前开发页；不是新作成功率</td></tr>
<tr><td>原Op.53第5页短8va</td><td class="ok">首和弦两音恢复Eb6/Eb7；实际导入一致</td><td>全14页基于原实际模型缓存回归，51项由49升至50</td></tr>
<tr><td>原Op.53四段华彩</td><td class="bad">仍只有1/4完整通过，尚非242/242</td><td>第4页漏3，第7页多2，第14页分组／起点不对</td></tr>
<tr><td>《悲怆》慢板第1页，新作品</td><td class="bad">267/267音高集合；260/267联合局部时值；264/272事件节奏；实际导入173/267</td><td>冻结后首次测试；整页失败，5页PDF其余4页未测</td></tr></table><p class="small">《悲怆》的267指记谱声部事件，包含共享同音音头的复调；不是267个独立物理音头。渲染、格式有效、没有新修改，都不能替代原谱准确性。</p></section>
<section><h2>跨谱表时钟：持续低音与移动伴奏分别计时</h2><p>source_clock.py依据三组实际连梁、完整音头、同步的上声部音符和仍持续的另一声部，确认原upper2伴奏移动到lower谱表。仅取消有证据支持的一个多余等待；不改变音高、书写时值或3:2。第12小节末四音从4、4、13/3、14/3修为3、3、10/3、11/3，伴奏保持同一逻辑声部2，低音另为5。</p>
<img src="round12/previews/moonlight12-clock-corrected-1.png" alt="修复后的双手复调时钟，末组三连音与上声部四分音同起">
<p>之后又发现：交错短长音的XML字段正确，实际导入仍可能不对。旧中间产物导入只48/200吻合、终点66而非48。新增voice_serialization.py按完整逻辑声部输出，精确保留全部事件；最终重新导入达到200/200、终点48。早期失败保留，验收不再只依赖自有XML解析器。</p>
<p><a href="round12/runner-moonlight-final/page-01/source.candidate.musicxml">最终完整页MusicXML</a> · <a href="round12/previews/moonlight12-clock-corrected.musicxml">可编辑小节摘录</a> · <a href="round12/native-import/moonlight-final-verification.json">独立导入验收</a> · <a href="round12/native-import/moonlight-precanonical-failure.json">早期导入失败</a></p></section>
<section><h2>短8va：实际数字、三段虚线、终止钩和加线</h2><p>原长线检测至少需要四段点／虚线，因此漏掉第5页仅三段的短8va。新增short_octave_source.py用实际8的形状与两个孔、短虚线和指向谱表的终止钩，要求只覆盖一个完整攻击。高音还由两个真实加线锚点校准，两个书写音Eb5/Eb6恢复为实际音Eb6/Eb7；导出闭合8va以保留原书写音区。</p>
<img src="round12/previews/op53-short8va-source.png" alt="原谱短8va，实际8、三段虚线和钩">
<p><a href="round12/runner-op53-p05-final/page-05/source.candidate.musicxml">第5页最终MusicXML</a> · <a href="round12/short-op53-verification.json">两音与8va核准</a> · <a href="round12/native-import/op53-p05-first-attack.json">实际导入首和弦</a> · <a href="round12/op53-new-entrypoint-evaluation.json">当前14页50/51与四华彩结果</a></p></section>
<section><h2>冻结新作《悲怆》：两个仍未解决的机制</h2><p>第8小节后半有两组三个16分音符的3:2，每音应1/6四分单位；输出仍按普通16分的1/4，该小节被拉长半拍，低音休止也延后。第14小节下方同音复调中，持续C3应为四分音符，输出成八分音符。真实两个方向的符干／共享音头需要独立声部语义，不能简单强制一头一音。</p>
<img src="round12/previews/pathetique08-source.png" alt="新作第8小节两组真实三连音，横跨谱号变化">
<p>小节内按字段计算8个事件错误；实际导入按整页全局时钟比较，267音仅173个音高＋起点＋时值完全吻合，总长32.5而非32。这说明小节错误会向后传播，不能只报“267个音都在”。本轮未为这页调参，推理不读作者音符源码。</p>
<p><a href="round12/new-work/frozen-test-evaluation.json">冻结新作逐项失败</a> · <a href="round12/native-import/pathetique-failure-verification.json">实际导入全局错误</a> · <a href="reference/pathetique-adagio-page01-manual-author-source.json">整页272事件源图参考</a> · <a href="round12/runner-pathetique-final/page-01/source.candidate.musicxml">保留错误的实际输出</a></p><p class="small">原谱Mutopia295，Chris Sawer排版，Javier Ruiz-Alma于2011年更新，源PDF／源码标Public Domain。参考仅评估读取，尚未核准力度、连线、踏板、全部beam排版与独立整谱。</p></section>
<section><h2>回归、身份与使用方式</h2><p>时钟7项反证、短8va6项反证共13/13通过：擦相应梁、音头、同步伙伴、持续低音、8、虚线、钩、加线后不再修复；联合平移37/23保持。时钟30页无额外改动，短8va31页仅目标页改两音，最终声部序列化32页精确保留音乐事件集合且XSD有效。它们共享同一批回归页，不是新增93个独立样本。</p><p>新作下载前冻结86项，首次评估均未变。后因实际导入检查新增纯表示层voice_serialization.py，并在入口末尾调用；不改变模型或识别决策，原86项中仅入口文件后续改变，旧版留存。最终新作所有符号事件精确保留，所以其失败仍成立。</p><p>完整实验入口参数：<code>--measured-tuplets --source-accidentals --source-clock --short-octaves</code>，另提供<code>--glyph-model accidental-cnn/experiment3/model.pt</code>。支持<code>--pdf</code>或同图缓存<code>--case</code>；需要空输出目录。自由华彩仍是自由记谱占位，不宣称固定演奏秒数。</p><p class="bad">通用目标仍未完成：原Op.53第14页初始run音误入首和弦；三段华彩漏／多／分组；部分小节连音、共享音头与多符干时值；实际谱号像素、6/8与3/4、跨页八度和独立整谱验收。</p><p><a href="rhythm/source_clock.py">时钟代码</a> · <a href="rhythm/short_octave_source.py">短8va代码</a> · <a href="rhythm/voice_serialization.py">声部序列化</a> · <a href="round12/evidence-controls/results.json">7项时钟控制</a> · <a href="round12/short-controls/results.json">6项短8va控制</a> · <a href="round12/canonical-regression/results.json">32页表示层回归</a> · <a href="evaluation-summary.json">完整结果</a> · <a href="report-round11.html">第十一轮历史</a></p></section></html>'''
(ROOT/'report.html').write_text(body,encoding='utf-8')
checkpoint='''## 第十二轮检查点（2026-11-11，优先于下文历史）

本轮有实质进展，通用goal仍active未完成。没有live Python模型／检测任务。实际项目F:\\workspace\\omr-research\\general-omr；cwd旧managed Audiveris不用改。原homr和Audiveris仓干净，旧专用产物保留。

### 当前拥有代码／入口

- 新rhythm/source_clock.py：重放原GroupClock的真实wait；完整actual beam与heads一对一、旧声部两组已连续物理梁、新梁换physical staff、同时存在实source上声部伙伴与仍持续bass；仅唯一且原终点-gap=meter的一个wait才取消，duration/pitch不改。源码生成器会模拟三次，replay断言使用set(keys)而非fired count1，且每次time/gap完全一致。原homr没改，临时patch类用try/finally恢复。m12 incoming beam9、previous13、established41只是当前诊断id，推理没硬编码。actual head ink独立复读，beam physical_line重新验像素，不信缓存能替代擦去的墨迹。当前规则仍是同类完整梁组、单音且已连续前组的跨staff场景，任意复调／partial tuplets未支持。
- 新rhythm/short_octave_source.py：实际two-counter8+通用字体读为8，2-3短dash及指向staff的terminal，单完整攻击全部source heads拥有、源图墨迹存在、模型谱号与written pitch。高加线用现有ledger_pitch实2锚拟合，p5 raw残差.376→.081，不是随便降门槛。改sounding octave并写闭合down8/stop方向保留written register。当前谱号仍模型上下文，未像素核准。
- 新rhythm/voice_serialization.py：完整voice streams规范输出，保留逐音pitch/alter/octave/staff/voice/onset/duration/type/grace/chord的精确集合（只容许accidental显示差异）。跨声部jump用backup；空隙forward含voice/staff。整part division用LCM，按原活动division精确缩放notes/offset。保留attributes/directions/barlines；这解决实际导入器误读交错长短声部。原source_clock.apply自身仍保留group交错，所以必须入口最后canonicalize，不能只跑run_clock_case就声称实际导入通过。
- run_free_cadenza.py新增--source-clock与--short-octaves，前者自动最后canonicalize。同--measured-tuplets --source-accidentals --glyph-model一起用。manifest记录semantic修改measure并集、clock四项和short两项；序列化本身不改变符号事件。reviewitems汇总graph/accidental/clock/short，但未发现的语义错依然可能0，所以0不是准确性证明。

### 真正验收与失败保留

- Moonlight p1已开发修复，200/200音高＋205/205音符休止字段。初版自有解析器通过但native导入仅48/200、终点66vs48，失败保留round12/native-import/moonlight-precanonical-failure.json（旧中间candidate sha0d80...）。不能再把旧runner-moonlight文件当最终。
- 最终实际入口round12/runner-moonlight-final/page-01/source.candidate.musicxml，sha39c60614cca44d741cd889a61072f5dfcc897c47b74fc0b414c9c55aab0e9567，与canonical-regression/moonlight字节相同。round12/moonlight200-native-serialized-verification.json和native-import/moonlight-final-verification.json：全部200个音由Verovio真正导入后的MIDI pitch＋qstamp onset/duration与源图参考完全吻合，总48quarter。m12末lower组三音改为voice2，从3,10/3,11/3，RHquarter从3，低音仍voice5。不是固定performance seconds，力度slur／engraving未certified，m5旧slur告警保留。
- Schubert开发p1规范化后独立native220/220、总58quarter（pickup1+19*3）。早期native evaluator默认把pickup当完整3/4导致falseFAIL仅10/220，留native-import/schubert-check.json；改评估命令--pickup-quarters1后native-import/schubert-final-verification.json220/220。这是评估假设修正，不是额外识别修复。
- Op53p5短8va两音actual writtenEb5/Eb6→soundingEb6/Eb7。实际入口round12/runner-op53-p05-final/page-05，sha5859f59e1f0166559c8599212b902f1c9d7fb167ef0876c56b20497b347b5144。short-op53-verification.json，native-import/op53-p05-first-attack.json确认time0 MIDI99/87，另LH75/63，duration.5quarter。只认证首攻击，不是整页。
- 当前14页新流水线已有模型缓存上重跑新postpasses（不重复模型），canonical-regression/op53-page-XX与实际p5-final集合，op53-final-pages.json→op53-new-entrypoint-evaluation.json：50/51，剩p14m1LH onset0多A2。四华彩仍仅p2完整50/50通过；p4 61vs64，p7 66vs64，p14虽64但prefix／voice分组错，仍不是242/242。旧专用51/51+242/242未动。
- 时钟7/7actual pixel controls（erase incoming/prior/established梁、head、同步伙伴、bassheads、整体平移）在round12/evidence-controls。短8va6/6（erase8/dashes/hook/chordhead/ledgeranchors/平移）在short-controls。当前两拥有模块SHA与控制冻结相同；入口后来仅表示层调用新增。source_clock30回归页无新修复；short31页只p5两音；canonical32页precise event multiset+XSD全部保持，不能相加成93新独立页。旧440片段音乐保持，不表示全谱准确。

### 冻结新作《悲怆》失败，下一步partial tuplets／shared head

下载前冻结86项，round12/new-work/frozen-before-new-work.json，首实际run与完整评估时均保持。后来新增voice_serialization表示层及入口call，原86项仅run_free_cadenza.py变化；旧入口new-work/code/run_free_cadenza.py SHA匹配冻结，新作canonical前后符号集合精确相同，失败没被隐藏。source_clock.py也存旧snapshot但其字节未变，不要误称是算法调参。

新作Mutopia295 Beethoven Op13第二乐章，PDF5页，事前选第1页，Public Domain，Chris Sawer/Javier Ruiz-Alma署名在source metadata。完整16bar参考reference/pathetique-adagio-page01-manual-author-source.json：267记谱声部事件（共享同音头可对应两个时值声部，不是267独立heads）+5rest=272；原图全页与作者topmain/topsecondary/bottom逐项手读绝对音区，仅评估侧读取，模型不看。native.firstfrozen source sha f6417...，final public cached-case runner-pathetique-final sha be39ce4148eb2e8031cf9d03f6d91643b2e0eef51cf1a7ece2b89ebe7a28968b，与canonical-regression/pathetique-frozen字节相同。其余4页未测。

round12/new-work/frozen-test-evaluation.json：音高/staff/measure multiset267/267，joint local260/267，local rhythm264/272，wholepageFAIL，无semantic修改。m8两组三音16th应3:2，各1/6quarter，actual六音皆1/4且无time-mod；onsets expected1,7/6,4/3,3/2,5/3,11/6，actual1,5/4,3/2,7/4,2,9/4。该小节lower8th rest应3/2实7/4。m14lower持续C3应quarter1，actualeighth.5；同一source C3头另有上行16th声部，source一头两符干，严格一对一assignment可能遗漏其一。

native-import/pathetique-failure-verification.json：真实导入音高+global time只有173/267，最后32.5quarter vs源32；坏bar8使后续整体晚.5，不要拿local264/272当实际回放通过。新页已诊断，今后是开发失败，不能再称未见新作。原图m8triplet源crop、m14下bass enlarged在new-work，所有失败／正确候选保留。

### 下一步（完整目标不缩小）

1. m8是真partial measured tuplets（4普通16th +两组三连16th）且中间F4→G2谱号变化、并行长声部与休止；当前measured_tuplets只complete staff／handoff，所以拒绝。应从实际印刷3／实际分组／meter及每声部clock建立局部3:2，正确调整依赖rests／不改无关时值，不能把整measure缩放。后续新冻结作品检验。
2. m14共享C3音头双方向符干：quarter sustained vs16th beam伴奏，需要按实际多符干允许同头多logical note；不可无条件放弃一对一约束或只凭model token猜quarter。检查实际stem flag/beam，手读参考quarter已确认（enlarged bar14-bass-source.png）。
3. 原Op53仍50/51且三段华彩不通过：p14run起点／prefix重复、多beam到两logical lines的归属，p4缺3、p7多2；必须242全序列和自由记谱而非只补数。旧51/51是专用历史，不顶替。
4. 实际clef-erasure FAIL、Op27原6/8vs3/4、跨页8va15ma、slurs/ties/dynamics及独立整谱验收仍未完成。Native Verovio检查应持续使用，不再把自有XML字段相同当实际导入时序证明。

当前所有模型／检测／入口／回归进程终态，无任务要重启。report.html/evaluation-summary已第十二轮；报告渲染与ZIP完整性生成后见round12/delivery-integrity.json。

---

'''
for name in ['README.md','NEXT.md','ACCEPTANCE.md']:
    p=ROOT/name;old=p.read_text(encoding='utf-8')
    if '## 第十二轮检查点'not in old[:1000]:p.write_text(checkpoint+old,encoding='utf-8')
print(json.dumps({'report':'report.html','moonlight_native':'200/200','schubert_native':'220/220','op53':'50/51','new_pathetique':'FAIL local264/272; native173/267','controls':'13/13','general_goal_complete':False}))
