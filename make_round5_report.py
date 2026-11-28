"""Current evidence: reference corrections, full chromatic candidate and failure."""
import hashlib,html,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def load(p):return json.loads((ROOT/p).read_text())
first=load('round5/p2-verification.json');second=load('round5/p5-verification.json')
glyphs=load('round5/accidental96-corrected-evaluation.json');new=load('round5/new-work/evaluation.json')
counter=load('round5/glyph-controls/results.json');failure=load('round5/rhapsody2/coverage-failure.json')
assert first['complete_selected_pitched_events_matched']==193 and second['cadenza_pitches_matched']==96
assert glyphs['correct']==96 and len(counter)==5 and all(e['passed']for e in counter)
assert not failure['new_work_cadenza_improvement_demonstrated']
accepted=[e for e in new['rows']if e['confidence']>=.8]
assert len(accepted)==60 and all(e['correct']for e in accepted)
old_manifest=load('round4/final-code-manifest.json');octave_files=[e for e in old_manifest if Path(e['path']).parent==ROOT/'scripts']
assert all(hashlib.sha256(Path(e['path']).read_bytes()).hexdigest()==e['sha256']for e in octave_files)
for name in ['report.html','evaluation-summary.json']:
    source=ROOT/name;target=ROOT/(source.stem+'-round4'+source.suffix)
    if not target.exists():shutil.copy2(source,target)
summary={'status':'chromatic_cadenza96_source_checked_general_coverage_incomplete','general_goal_complete':False,
         'reference_corrections':{'previous_first24_RH_labels_corrected_indices':[5,16,19],
                                  'preliminary_full96_second_pass_corrected':['RH39','RH41','LH25','LH27','LH28'],
                                  'basis':'Enlarged actual pixels with marked target-head coordinates; previous labels/evaluations retained.'},
         'verified_development_cadenza_candidates':{'first_selected_events':[193,193],'chromatic_selected_events':[96,96],
                                                 'total_selected_pitches':[289,289],'whole_pages_verified':False},
         'visible_glyph_development':{'full96_correct':96,'full96_total':96,
                                     'old216_corrected_reference_score':213,'old216_total':216,
                                     'source_real_images_used_for_training':False,'development_not_independent_work':True},
         'new_work_visible_glyphs':{'work':'Chopin Op66','correct':60,'total':64,'accepted_at_0_8':60,
                                   'accepted_correct':60,'unknown':4,'whole_work_pitch_or_rhythm_accuracy':None},
         'new_work_cadenza_reconstruction':failure,'actual_glyph_evidence_controls':[5,5],
         'prior_octave_owning_code_unchanged':True,'prior_source_checked_octave_changes_retained':64,
         'automatic_cadenza_publication_approved':False,
         'remaining':['Multiple-beam runs and single-hand cadenza reconstruction','Irregular/missing staff layout and cross-page state',
                      'New-work full cadenza note/rhythm validation after those changes','General accidental classifier calibration and broader glyph coverage',
                      'Measured tuplets vs free-cadenza semantics, slurs/dynamics and whole-score independent annotation']}
(ROOT/'evaluation-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
(ROOT/'round5/summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
rows=''.join('<tr>'+''.join('<td>'+html.escape(str(v))+'</td>'for v in row)+'</tr>'for row in [
    ['爱之梦 PDF第2页末两系统','193/193','音高、和弦、五个休止顺序、换谱号、八度线','已开发谱页，非新作品留出'],
    ['爱之梦 PDF第5页第二系统','96/96','升降还原、作用延续、两手48次攻击、两条8va边界','已开发谱页，非新作品留出'],
    ['幻想即兴曲 Op66 新谱64窗口','60/64','可见变音类别；4个低分错误留作unknown','不代表全谱音高或节奏'],
    ['匈牙利狂想曲第2号 新谱2页','未得到修复','多重连梁、单手华彩及不规则谱表覆盖缺失','冻结后失败结果保留']])
report='''<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>跨谱识别 · 半音华彩第五轮</title>
<style>body{font:16px/1.7 system-ui,sans-serif;max-width:1180px;margin:42px auto;padding:0 24px;color:#18222d}h1{font-size:30px;line-height:1.3}h2{font-size:23px;margin-top:34px}table{border-collapse:collapse;width:100%;font-size:14px}td,th{border:1px solid #d9e0e6;padding:8px;text-align:left}th{background:#eef3f7}.notice{background:#fff0d8;border-left:5px solid #d17a00;padding:16px}.success{background:#eaf5ef;border-left:5px solid #278453;padding:16px}img{max-width:100%;border:1px solid #e0e5ea}a{color:#155ba7}code{background:#f1f3f6;padding:2px 4px}</style>
<h1>跨谱识别 · 半音华彩第五轮</h1><p>2026-11-11 · 实际谱图与可复跑候选</p>
<p class="success"><b>第二段半音华彩已重建并逐音核对为 96/96。</b>保留上一段 193/193；两份已开发谱页合计 289 个所选音高核对一致。新候选包括自然、升、降记号及延续范围，两手各 48 次单连梁八分攻击，正确恢复八度线的结束位置。使用自由华彩记谱，不声称固定演奏时长。</p>
<p class="notice"><b>通用目标仍未完成。</b>冻结后新测《匈牙利狂想曲第2号》两页，没有得到可用华彩修复。当前流程仍缺多重连梁、单手华彩和复杂谱表布局的可靠覆盖。289/289 不能扩大成任意谱、全页或全曲准确率，候选没有自动批准。</p>
<h2>先纠正评估参考</h2><p>上一轮初始24个变音号参考中，右手序号5实际没有显式变音号，16和19实际为降号；原标签分别误写为降、还原、无。扩大96个窗口时，初次仅按整行编号读谱也出现5处错位，第二遍改为每个目标音符头的实际坐标标记，并放大其前方符号后修正。旧参考和旧分数均保留，不能继续引用错误标签得到的“210/216”。模型权重在这些重读前已经冻结，没有用这96个真实窗口训练。</p>
<img src="probe/p5-three-errors.png" alt="旧24窗口参考中的三处错误，图上文字保留的是旧标签用于追溯"><p>上图文字是旧标签的历史记录。请按实际像素读符号：左图目标前无显式符号，中图与右图目标前均是降号。<a href="accidental-cnn/reference-correction/source-reading-correction.json">初始标签纠正记录</a>；<a href="reference/liszt-p5-chromatic-manual.json">完整96音参考及第二遍坐标复核记录</a>。</p>
<h2>真实谱与第二段重建</h2><img src="probe/p5-chromatic-first.png" alt="第5页真实半音华彩起始"><p>分类器提出实际可见符号，随后按书写谱表、八度和小节维护变音状态；没有符号的音继承当前状态，实际还原号才清除升降。对低于0.8的分数返回unknown，并保留复核项；若原图降号几何证据充分，可以提供独立的降号依据。分数不是正确性证明。</p>
<p>完整源图核对：右手48音、左手48音，共96/96；每个攻击均为单连梁的小八分音符。右手8va覆盖序号0至37，左手覆盖0至29，之后恢复原书写八度。候选保持该小节之外的音乐事件不变，MusicXML XSD通过。两个声部的名义书写终点均为24个四分单位，只是编码顺序占位，不是演奏秒数。</p>
<p><a href="round5/previews/p5-verified-excerpt.musicxml">已核对半音华彩片段 MusicXML</a> · <a href="round5/runner-p5/liebestraum3-p05/free-cadenza.candidate.musicxml">整页候选 MusicXML</a> · <a href="round5/p5-verification.json">96音、结构与范围核对</a></p>
<img src="round5/previews/p5-1.png" alt="第二段重建导出布局，仅作排版检查"><p>导出渲染无导入错误，图为布局检查，准确性依据仍为实际扫描及逐音参考。尚未完整恢复原图所有连线、指法、力度等项目，不称整页完全等同原谱。</p>
<h2>第一段回归与总体范围</h2><p>接入可见变音分类后，第2页末两系统仍为193/193，五个休止、左手换谱号、两条八度线和原有音序保持；无错误3:2，XSD通过。两个案例均保留内部模型与几何的分歧复核项，人工核准片段与自动批准是不同状态。</p>
<table><tr><th>案例</th><th>本轮结果</th><th>核对内容</th><th>解释边界</th></tr>'''+rows+'''</table>
<h2>新作品实测：成功与失败同时保留</h2><p>《幻想即兴曲》Op66第1页：模型和裁图代码冻结后，按两行右手各前32个实际分割头选64个窗口，先对照原图写参考，再执行分类。60/64类别一致，另外4个误判分数低于0.8，均返回unknown；接受的60个在本样本中全对。这只能证明这些可见符号窗口的表现，不能称Op66全谱识别正确或宣称置信度阈值在其他谱上保证无误。</p>
<p>《匈牙利狂想曲第2号》第2、5页：推理前冻结的代码与权重在推理后哈希一致，检测到了长连梁，但没有重建目标小节。第2页分割出11条谱表，不能可靠按固定双谱表配对；两页均有多重连梁与单手长跑，现实现不覆盖。不得把“文件格式通过、0修改”称作识别成功。<a href="round5/rhapsody2/coverage-failure.json">完整覆盖失败诊断</a>。</p>
<h2>分类实验与反证</h2><p>修正参考后，旧216窗口测试为213/216；剩余3个误判分数均较低。新扩展的半音段96窗口为96/96，但已用于开发分析，不是独立留出。仅看目标音前区域的新裁图实验反而退化，保留为未采用方案。</p>
<p>5/5实际图像反证通过：擦掉还原、降、升记号后对应类别不再成立；所有证据平移后完整96音序不变；擦掉变音像素而保持解码器答案与音符头几何时，候选音高必须变化。该测试证明依赖原图证据，不证明任意损坏扫描可正确恢复。<a href="round5/glyph-controls/results.json">反证结果</a>。</p>
<p>前轮Audiveris同窗符号定位对比在纠正三处参考后为194/216，而非旧193/216；密集半音前24窗为12/24。该比较仍只是特定符号位置对应实验，不代表软件整体优劣，也没有用不一致答案投票代替核对。</p>
<h2>代码、复跑与未完成项</h2><p>新入口增加可选 <code>--glyph-model accidental-cnn/experiment3/model.pt</code>，候选始终未自动批准。模型训练仅用了通用字体合成图；当前权重身份及每个实际窗口哈希、分数都保存到审计。原homr和源PDF未覆盖。上一轮已核准64个八度改音的拥有脚本哈希未变，之前29页回归及Op53的51/51、242/242证据仍保留。</p>
<p>下一步必须扩大多重连梁、单手华彩与非固定谱表配对，随后在冻结代码的新作品上验证完整音高与节奏；仍需跨页状态、真实连音组语义、更多变音字体/损坏情况和全谱独立标注。当前通用目标继续未完成。</p>
<p><a href="README.md">复跑说明</a> · <a href="evaluation-summary.json">结构化结论</a> · <a href="round5/p2-verification.json">前段193音回归</a> · <a href="round5/accidental96-corrected-evaluation.json">96窗口分类</a> · <a href="round5/new-work/evaluation.json">新谱64窗口</a> · <a href="report-round4.html">第四轮历史报告（分类参考已被本报告纠正）</a></p></html>'''
(ROOT/'report.html').write_text(report,encoding='utf-8')
print(json.dumps({'selected_cadenza_pitches':289,'new_work_glyphs':[60,64],'glyph_controls':[5,5],
                  'new_rhapsody_cadenza_improvement':False,'general_goal_complete':False}))
