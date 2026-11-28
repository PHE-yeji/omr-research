"""Publish final development evidence without replacing the frozen failure."""
import hashlib,html,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def load(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
r=load('round21/final-verification.json');n=load('round21/native-production/results.json');old=load('round20/native-first/results.json');strict=load('round21/runner-page04-final/page-evaluation.json')['local_field_comparisons'][1]
assert r['native_actual_measure_complete']and not r['whole_page_pass']
for source,target in [('report.html','report-round20.html'),('evaluation-summary.json','evaluation-summary-round20.json')]:
    if not(ROOT/target).exists():shutil.copy2(ROOT/source,ROOT/target)
summary={'round':21,'date':'2026-11-12','status':'measured_polyphonic_development_repair; whole new page still fails','general_goal_complete':False,'verification':r,'first_unseen_frozen_failure':'round20/first-page-evaluation.json','prior_summary':'evaluation-summary-round20.json','current_production_entry':'run_free_cadenza.py --source-backbone','combined_pitch_prototype_not_in_production':{'native_actual':151,'native_written_control':152,'expected_timed':237,'candidate':'round21/development-v1/candidate.musicxml'}}
(ROOT/'evaluation-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
(ROOT/'evaluation-summary-round21.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
rows=[]
for a,b,c in zip(old['rows'],n['rows'],strict['measures']):
    rows.append('<tr>'+''.join('<td>'+str(v)+'</td>'for v in[b['source_label'],b['actual_playback']['candidate']['expected_timed_notes'],a['actual_playback']['candidate']['exact_pitch_time_duration_matches'],b['actual_playback']['candidate']['exact_pitch_time_duration_matches'],c['exact_pitch_staff_time_type_ratio_matches'],'通过'if b['actual_playback']['candidate']['timed_events_equal']else'未通过'])+'</tr>')
report='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>跨谱识别实测 · 有量复调修复</title>
<style>body{max-width:1080px;margin:38px auto;padding:0 24px;font:17px/1.7 system-ui,sans-serif;color:#202b35}h1{font-size:30px;line-height:1.35}h2{font-size:23px;margin-top:32px}.lead{background:#fff3de;border-left:5px solid #c77b10;padding:16px}.ok{background:#e9f5ee;border-left:5px solid #277b50;padding:16px}table{width:100%;border-collapse:collapse;font-size:15px}td,th{border:1px solid #d4dde5;padding:8px;text-align:left}th{background:#edf2f6}img{max-width:100%;border:1px solid #d4dde5}a{color:#155aa4}code,pre{background:#f1f4f7}pre{padding:16px;overflow:auto;font-size:14px;white-space:pre-wrap}.muted{color:#536271}.scroll{overflow:auto}</style>
<h1>换谱实测：第57小节修复，整页仍未通过</h1><p class="muted">2026-11-12 · 第21轮 · 肖邦《夜曲》Op.15 No.2，Noctave版最后一页</p>
<p class="lead"><b>通用目标尚未完成。</b>首次冻结换谱结果保留不变；本轮是在看过错误后开发的修复，不算新的盲测。实际完整入口的整页音高、起音、时值一致数由119/237提高到149/237，仍只有3/11个小节的有时值音符全部一致。</p>
<p class="ok"><b>第57小节：34/34。</b>原自由华彩输出只有32个音，独立导入仅4个音的音高和时间一致。现在保留基线33个逻辑音符角色，并根据真实音头、符干、符梁补回漏掉的重复B音，共34个音；34个音的音高、谱表、起点、时值、音符类型和连音比例字段均与参考一致，独立导入播放事件也34/34一致。</p>
<h2>为什么之前会错</h2><p>旧逻辑把模型产生的超拍和密集音群当作自由华彩依据；同时，在符干与符梁交点上采样会把多层梁合并，几组三层梁被读成两层。新模块在相邻符干之间追踪每层实际符梁，验证真实音头至符梁的连通，再以伴奏与持音的印刷时值建立精确的同时起音列。只在两端时间均已建立时推导音群时值；不能从排版宽度猜时间。</p>
<img src="round21/measure6-source.png" alt="第57小节原谱：右手分组音群、持音与左手伴奏">
<p>这个来源版本没有在每个音群上印比例数字。程序推导出3:2、5:4、6:4及后续3:2，但导出不显示推导数字，不把它们称为原谱印字。这个小节恢复为有量2/4；此前验证的自由华彩仍保留无固定演奏时长的表达。</p>
<h2>整页结果，不能只看修好的小节</h2><div class="scroll"><table><tr><th>原谱小节</th><th>有时值音数</th><th>首次冻结匹配</th><th>当前完整入口匹配</th><th>严格记谱字段匹配</th><th>有时值事件全对</th></tr>'''+''.join(rows)+'''</table></div>
<p>表中的匹配同时要求音高、起音和持续时值。整页来源244个音含237个有时值音和7个装饰音；当前输出241个音，其中233个有时值音及8个装饰音。净少3个不等于只漏3个，仍有错音、多余角色、装饰音和八度范围问题。严格字段整页99/244；等效时值的不同音符写法会使它低于播放事件匹配数。</p>
<p>实际原文件播放：149/237。只在评估副本去除装饰音后检查书写时轴：150/237；该副本不替代交付文件。另一个组合实验把前轮两处音高原型叠加后得到151/237，但两处音高原型尚未集成，不能写成开关的效果。</p>
<h2>复用证据与限制</h2><p>生产模块20/20项实际像素反证通过：擦除符梁、音头、持音符干或附点后撤回修复；纸张边缘对照保持。另4项通过：完整图像与几何一起平移、擦除补回音头、插入真实变音符号、保存后的计划重放。33页旧谱实际运行新模块均无新增修改；这只证明这些旧页的输出保持，不代表33页识别全对。</p>
<p>原Op.53第4、7页及Op.45另做完整入口检查，新开关启用后的文件均与第19轮逐字节相同。以往51/51抽查、四段242音及Op.45的256音结果未被改变，不能扩展为整首认证。当前仍未认证完整连线、延音线及所有表情记号。</p>
<h2>本地结果与复跑</h2><p><a href="round21/runner-page04-final/page-04/source.candidate.musicxml">当前完整入口 MusicXML</a> · <a href="round21/final-verification.json">最终检查明细</a> · <a href="round21/REPRODUCE.md">复跑说明</a> · <a href="rhythm/source_measured_backbone.py">识别源码</a> · <a href="round20/first-page-evaluation.json">保留的首次冻结失败</a></p>
<p class="muted">来源：Noctave / Narodowy Instytut Fryderyka Chopina / chopinscores。具体原始地址、获取记录、文件哈希及CC BY 4.0署名见 <a href="round20/new-work/source.json">来源记录</a>。配套MusicXML仅用于评估，首次测试在推理完成后才获取；本轮为后续开发验证。</p></html>'''
(ROOT/'report.html').write_text(report,encoding='utf-8');(ROOT/'report-round21.html').write_text(report,encoding='utf-8')
code=ROOT/'round21/code';code.mkdir(exist_ok=True)
for path in [ROOT/'run_free_cadenza.py']+sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py')):
    relative=path.relative_to(ROOT);target=code/relative;target.parent.mkdir(exist_ok=True,parents=True);shutil.copy2(path,target)
print(json.dumps({'round':21,'actual_page_matches':149,'measure57':[34,34],'whole_page_pass':False,'report':str(ROOT/'report.html')},ensure_ascii=False))
