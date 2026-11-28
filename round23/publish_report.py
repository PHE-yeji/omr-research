"""Publish recognition and renderer evidence with strictly separate metrics."""
import html,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def load(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
r=load('round23/final-verification.json');native=load('round23/native-production/results.json');previous=load('round22/native-production/results.json');field=load('round23/runner-page04/page-evaluation.json')['local_field_comparisons'][1]
for source,target in[('report.html','report-round22.html'),('evaluation-summary.json','evaluation-summary-round22.json')]:
    if not(ROOT/target).exists():shutil.copy2(ROOT/source,ROOT/target)
summary={'round':23,'date':'2026-11-12','general_goal_complete':False,'status':'mixed-value bar clock fixed; four octave notes unresolved; upstream renderer PR verified separately','verification':r,'first_frozen_failure':'round20/first-page-evaluation.json','previous_summary':'evaluation-summary-round22.json'}
for name in['evaluation-summary.json','evaluation-summary-round23.json']:(ROOT/name).write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
table=[]
for a,b,c in zip(previous['rows'],native['rows'],field['measures']):
    old=a['actual_playback']['candidate'];new=b['actual_playback']['candidate'];table.append('<tr>'+''.join('<td>'+html.escape(str(v))+'</td>'for v in[b['source_label'],new['expected_timed_notes'],old['exact_pitch_time_duration_matches'],new['exact_pitch_time_duration_matches'],c['exact_pitch_staff_time_type_ratio_matches'],'通过'if new['timed_events_equal']else'未通过'])+'</tr>')
report='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>跨谱识别实测 · 时轴修复与上游八度线补丁</title>
<style>body{max-width:1080px;margin:38px auto;padding:0 24px;font:17px/1.7 system-ui,sans-serif;color:#22303b}h1{font-size:30px;line-height:1.35}h2{font-size:23px;margin-top:30px}.notice{background:#fff3de;border-left:5px solid #be7615;padding:16px}.pass{background:#eaf5ee;border-left:5px solid #2c7f53;padding:16px}.separate{background:#edf2fa;border-left:5px solid #426ea2;padding:16px}table{border-collapse:collapse;width:100%;font-size:15px}td,th{border:1px solid #d5dee5;padding:8px;text-align:left}th{background:#eff3f6}img{max-width:100%;border:1px solid #d5dee5}a{color:#165b9d}.muted{color:#536272}.scroll{overflow:auto}code{background:#eef2f5;padding:2px 4px}</style>
<h1>第59小节时轴修复；整页识别200/237</h1><p class="muted">2026-11-12 · 第23轮 · 肖邦《夜曲》Op.15 No.2，Noctave版最后一页</p>
<p class="notice"><b>通用目标仍未完成。</b>完整入口中，同时满足音高、起音、时值的有时值事件从170/237提高到200/237；去装饰音的独立书写时轴对照为201/237。整页仍只有4/11个小节全部一致。本轮为看过失败后的开发修复，不是新的冻结未见测试。</p>
<p class="pass"><b>第59小节：时轴35/35，加入音高后31/35。</b>全部35个音的谱表、起音、时值、音符类型及连音比例字段与参考一致。剩下四个音涉及跨系统八度线与“loco”归属，未按参考答案强改。第57小节34/34、第58小节23/23保持；其它10小节的全部事件与前轮一致。</p>
<img src="round22/measure8-source.png" alt="第59小节实际印刷源图：右手loco与下方谱表的八度续线">
<h2>已接入的可复用修复</h2><p>连音数字应相对实际符梁组的外层梁定位。三层梁若误用内层梁作距离基准，原谱印刷3会落到搜索范围外，整组时轴就无法恢复。符旗模板也改为按当前源图的实际谱线间距渲染，保留原分类阈值，减少低分辨率像素差异造成的误拒绝。</p>
<p>继续使用现有<code>--source-attack-clock</code>及<code>--source-backbone</code>。识别只读取源图、模型及几何，不读取出版方音名或时值。自由华彩仍保留不宣称固定演奏时长的表达。</p>
<h2>另外发现并实测的上游问题</h2><p class="separate"><b>以下是渲染核验，不能计作图像识别成绩。</b>Verovio issue4483与PR4542描述了相同机制：MusicXML多声部回退后，按文件出现顺序而非时间处理八度线，可能使显示音高及线的归属错误。本地安装6.4.1能复现；下载固定PR提交并独立构建后，最小两小节4个音全部通过按时间核对。</p>
<img src="round23/upstream/comparison-preview.png" alt="同一MusicXML在现有6.4.1与PR4542中的实际渲染比较">
<p>出版方真实参考页244音的显示八度核对由235/244变为244/244，修复9处显示；所有实响八度保持。再用补丁实际导入本轮候选与参考，识别评分仍为200/237。<b>因此没有把渲染补丁的效果冒充为补回四个八度音。</b></p>
<p>扫描PDF中八度线落在下方谱表、loco却落在右手的异常，与该导入缺陷的现象一致。这是有复现实验支持的推断，尚未证明PDF的具体生成程序或版本，不能仅凭此推断重写原谱。PR下载时未合并；独立验证程序保存在本地，现有Python绑定保持6.4.1，以便评分与历史可比。</p>
<p>上游来源：<a href="https://github.com/rism-digital/verovio/issues/4483">issue4483</a> · <a href="https://github.com/rism-digital/verovio/pull/4542">PR4542</a> · <a href="https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/octave-shift/">MusicXML八度线定义</a>。固定提交、源码与二进制SHA、可复跑最小MusicXML及MEI见<a href="round23/upstream/patch-results.json">实际补丁检查</a>和<a href="round23/REPRODUCE.md">完整命令</a>。</p>
<h2>整页结果</h2><div class="scroll"><table><tr><th>原谱小节</th><th>有时值音数</th><th>上一轮匹配</th><th>当前匹配</th><th>严格记谱字段匹配</th><th>有时值事件全对</th></tr>'''+''.join(table)+'''</table></div>
<p>参考244音含237个有时值音和7个装饰音；当前输出243音含235个有时值音及8个装饰音。净少一个不等于只剩一个错误。严格记谱字段整页148/244；它与实际播放200/237、去装饰音书写时轴对照201/237的口径不同，不能互换。</p>
<h2>回归与限制</h2><p>生产图像反证14/14、完整平移/计划重放/音头/加线/休止符反证5/5通过。33页旧谱实际运行新代码，没有新增候选或异常；原Op.53第4、7页及Op.45完整入口输出与第19轮逐字节相同。这是保持性证据，不代表33页逐音全对。以往51/51抽查、四段242音及Op.45的256音开发结果保留。</p>
<p class="notice">四个八度音、其它小节漏音或错时、跨页八度及完整连线/延音线/表情仍未全部解决。14项反证和33页保持不能证明任意新谱无错；后续仍需解决残留并再次冻结未见谱验证。</p>
<h2>本地结果</h2><p><a href="round23/runner-page04/page-04/source.candidate.musicxml">当前MusicXML</a> · <a href="round23/final-verification.json">最终检查</a> · <a href="round23/REPRODUCE.md">复跑与上游方案</a> · <a href="round23/upstream/comparison.html">渲染交互查看</a> · <a href="round20/first-page-evaluation.json">保留的首次冻结失败</a></p>
<p class="muted">Noctave / The Fryderyk Chopin Institute / chopinscores，CC BY4.0。原始地址、获取记录与文件哈希见<a href="round20/new-work/source.json">来源记录</a>。首次识别完成后才取得配套MusicXML；本轮明确属于后续开发。</p></html>'''
for name in['report.html','report-round23.html']:(ROOT/name).write_text(report,encoding='utf-8')
code=ROOT/'round23/code';code.mkdir(exist_ok=True)
for p in[ROOT/'run_free_cadenza.py']+sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py')):
    target=code/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target)
print(json.dumps({'round':23,'actual_recognition':200,'expected_timed':237,'source59_time':35,'source59_pitch_and_time':31,'upstream_renderer_checked':244,'general_goal_complete':False}))
