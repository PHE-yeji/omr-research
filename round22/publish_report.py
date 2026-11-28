"""Publish completed local evidence; keep the original unseen failure intact."""
import html,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def load(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
r=load('round22/final-verification.json');native=load('round22/native-production/results.json');previous=load('round21/native-production/results.json');fields=load('round22/runner-page04/page-evaluation.json')['local_field_comparisons'][1]
assert not r['general_goal_complete']and r['strict_note_fields']==[23,23]
for source,target in [('report.html','report-round21.html'),('evaluation-summary.json','evaluation-summary-round21.json')]:
    if not(ROOT/target).exists():shutil.copy2(ROOT/source,ROOT/target)
summary={'round':22,'date':'2026-11-12','status':'source_chord_attack_clock_development_repair; full page still fails','general_goal_complete':False,'verification':r,'first_frozen_failure':'round20/first-page-evaluation.json','previous_summary':'evaluation-summary-round21.json'}
for name in['evaluation-summary.json','evaluation-summary-round22.json']:(ROOT/name).write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
table=[]
for old,new,strict in zip(previous['rows'],native['rows'],fields['measures']):
    a=old['actual_playback']['candidate'];b=new['actual_playback']['candidate'];values=[new['source_label'],b['expected_timed_notes'],a['exact_pitch_time_duration_matches'],b['exact_pitch_time_duration_matches'],strict['exact_pitch_staff_time_type_ratio_matches'],'通过'if b['timed_events_equal']else'未通过'];table.append('<tr>'+''.join('<td>'+html.escape(str(v))+'</td>'for v in values)+'</tr>')
report='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>跨谱识别实测 · 和弦攻击与源图时轴</title>
<style>body{max-width:1080px;margin:38px auto;padding:0 24px;font:17px/1.7 system-ui,sans-serif;color:#202b35}h1{font-size:30px;line-height:1.35}h2{font-size:23px;margin-top:30px}.notice{background:#fff3de;border-left:5px solid #c77b10;padding:16px}.pass{background:#e9f5ee;border-left:5px solid #277b50;padding:16px}table{width:100%;border-collapse:collapse;font-size:15px}td,th{border:1px solid #d4dde5;padding:8px;text-align:left}th{background:#edf2f6}img{max-width:100%;border:1px solid #d4dde5}a{color:#155aa4}.muted{color:#52616f}.scroll{overflow:auto}code{background:#edf2f6;padding:2px 4px}</style>
<h1>换谱实测：第58小节23/23，整页仍未通过</h1><p class="muted">2026-11-12 · 第22轮 · 肖邦《夜曲》Op.15 No.2，Noctave版最后一页</p>
<p class="notice"><b>通用目标未完成。</b>当前完整入口对照出版方参考，整页音高、起音、时值同时一致数从上一轮149/237提高到170/237；首次冻结结果为119/237。只有4/11个小节的有时值事件全对。这是看过失败后开发的修复，不是新的冻结未见测试。</p>
<p class="pass"><b>第58小节：23/23。</b>基线21音，漏掉一次双音攻击。现在从真实符梁与音头恢复三次双音攻击，分开两个合并和弦的音头，并纠正三个高音。音高、谱表、起音、时值、类型、连音比例共23个事件严格一致，独立播放器导入也23/23；此前独立导入只有2/23。上一轮第57小节34/34保持。</p>
<img src="round22/measure7-source.png" alt="第58小节源图：高加线旋律、混合符梁和左手双音三连音">
<h2>本轮实际改变</h2><p>高音的真实音头和加线均在原图里，旧匹配却因错误预测音高和漂移的注意力坐标而拒绝它。新逻辑先从已确认的邻音与连续符梁建立单调来源对应，再用实际加线格位读音。两个B6改为D♯7，一个A♯6改为C♯7。识别不读取音名答案或参考时值。</p>
<p>左手合并音头根据去除长谱线后的实际墨迹峰分开，必须重新检测真实符干与符梁，不能继续沿用旧音头编号。连音组按物理攻击计时：每个双音和弦只占一次攻击，三个双音的六个音头不能被算成六次攻击。实际印刷3及完整伴奏建立时轴，其它省略比例组需已经确定的两端时间列。</p>
<p>独立导入还发现导出错误：对一个和弦的每个成员重复写符梁起止，会在播放器里形成嵌套结构并丢音。现仅在攻击的首个和弦成员写符梁；修复前的失败文件和日志保留。</p>
<h2>整页结果</h2><div class="scroll"><table><tr><th>原谱小节</th><th>有时值音数</th><th>上一轮匹配</th><th>当前匹配</th><th>严格记谱字段匹配</th><th>有时值事件全对</th></tr>'''+''.join(table)+'''</table></div>
<p>实际文件播放事件：170/237。仅在评估副本删除装饰音后的书写时轴对照：171/237；该副本不替代交付文件。严格记谱字段整页118/244，输出243音含235个有时值音和8个装饰音；参考244音含237个有时值音和7个装饰音。净少一个不等于只剩一个错误。不同的等效音符写法、装饰音及尚未解决的八度/时间错误，使这些指标不能互相替代。</p>
<h2>复用检查</h2><p>生产模块14/14项实际像素反证、5/5项平移/计划重放/音头与高加线反证通过；另插入一个原谱真实还原记号后，程序拒绝继续继承旧音高。33页旧谱重新读取音头几何及符梁，再运行生产时轴模块，均无新增修改。这是输出保持证据，不是33页全谱准确率。</p>
<p>原Op.53第4、7页和Op.45分别重跑完整入口，新开关启用后的文件与第19轮逐字节相同。以往51/51抽查、四段242音及Op.45的256音结果保留；不能扩大为整首逐音验收。</p>
<h2>适用范围与未解决项</h2><p>已加入可选<code>--source-attack-clock</code>，配合上一轮<code>--source-backbone</code>。当前只接受来源覆盖完整、每手单一主声部、符旗/符梁和数字证据充分的有量小节；无法解释的休止符、装饰音或声部会阻止替换。自由华彩仍保留无固定演奏时长的表达。</p>
<p class="notice">八度线的跨系统、跨谱表归属尚未完整认证，尤其下一小节的8线与“loco”关系仍未修复。当前新路径继承未改音角色的八度状态。整页连线、延音线、表情和其它小节也未全部认证，不能把23/23推广为任意谱无错。</p>
<h2>结果与源码</h2><p><a href="round22/runner-page04/page-04/source.candidate.musicxml">当前完整入口 MusicXML</a> · <a href="round22/final-verification.json">最终验证</a> · <a href="round22/REPRODUCE.md">复跑说明</a> · <a href="rhythm/source_attack_clock.py">源码入口</a> · <a href="round20/first-page-evaluation.json">首次冻结失败</a></p>
<p class="muted">来源署名：Noctave / The Fryderyk Chopin Institute / chopinscores，CC BY 4.0。具体获取地址、时间及文件哈希见<a href="round20/new-work/source.json">来源记录</a>。首次推理完成后才取得配套MusicXML；本轮后续开发明确不是新盲测。</p></html>'''
for name in['report.html','report-round22.html']:(ROOT/name).write_text(report,encoding='utf-8')
code=ROOT/'round22/code';code.mkdir(exist_ok=True)
for p in[ROOT/'run_free_cadenza.py']+sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py')):
    target=code/p.relative_to(ROOT);target.parent.mkdir(exist_ok=True,parents=True);shutil.copy2(p,target)
print(json.dumps({'round':22,'whole_page_actual':170,'bar58':[23,23],'general_goal_complete':False}))
