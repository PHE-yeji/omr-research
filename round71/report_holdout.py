"""Summarize sealed full-work evidence without modifying recognition results."""
import datetime
import hashlib
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / 'round71/unseen-prelude-op28-4'
load = lambda p: json.loads(Path(p).read_text(encoding='utf-8'))
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
seal = load(CASE / 'first-run-seal.json')
reference = load(CASE / 'reference-acquisition.json')
assert seal['sealed_local'] < reference['downloaded_local']
assert all(sha(r['path']) == r['sha256'] for r in seal['files'])
frozen = load(CASE / 'frozen-before-acquisition.json')
assert all(sha(r['path']) == r['sha256'] for r in frozen)
summary = load(CASE / 'first-whole-work-evaluation-summary.json')
data = load(CASE / 'first-final-evaluation.json')
first = load(CASE / 'first-model-evaluation.json')
rows = []
for name, label in [('first-model', '原始 homr（既有XML规范化）'), ('first-final', '现有完整方案（未按本谱调参）')]:
    item = summary[name]
    s, m, d = item['strict'], item['actual_midi'], item['independent_diagnostics']
    midi = f"{m['matches']}/{m['expected']}，输出{m['observed']}" if m['status'] == 'paired' else '无法评分：MIDI事件无法完整配对'
    rows.append(f"<tr><td>{label}</td><td>{s['matches']}/{s['expected']}，输出{s['observed']}</td><td>{s['complete_bars']}/{s['reference_bars']}</td><td>{midi}</td></tr>")
failed = [r for r in data['rows'] if not r['strict_complete']]
detail = ''.join(f"<tr><td>{r['measure_index']}</td><td>{html.escape(str(r['source_label']))}</td><td>{r['strict_matches']}/{r['expected']}</td><td>{r['observed']}</td><td>{len(r['missing'])}</td><td>{len(r['extra'])}</td></tr>" for r in failed)
audit = {
    'verified_local': datetime.datetime.now().isoformat(),
    'first_run_sealed_before_reference_acquisition': True,
    'all_first_run_files_unchanged': True, 'all289_frozen_inputs_unchanged': True,
    'new_complete_pdf_pages': load(CASE / 'source.json')['pages'],
    'no_cached_predictions_used': True, 'recognition_code_changed_for_this_work': False,
    'strict_before': summary['first-model']['strict'], 'strict_after': summary['first-final']['strict'],
    'actual_midi_before': {k:summary['first-model']['actual_midi'][k] for k in ['status','expected','observed','matches','full_equal']},
    'actual_midi_after': {k:summary['first-final']['actual_midi'][k] for k in ['status','expected','observed','matches','full_equal']},
    'independent_diagnostics': {k:v['independent_diagnostics'] for k,v in summary.items()},
    'failure_container_indices': [r['measure_index'] for r in failed],
    'general_goal_complete': False,
}
development = ''
dev_path = ROOT/'round71/prelude-owner-evaluation-v1.json'
if dev_path.exists():
    dev = load(dev_path)
    s, m = dev['strict'], dev['actual_midi']
    development = f'''<section><h2>参考取得后的开发修复</h2><p>首次新谱暴露了真实回退：两个相接的F3/G3符头被分割为同一区域，属于G3的升号被错误分配给F3。新增检查从原图独立读取局部谱号、五条长谱线和升号基线；当实际谱位与目标音矛盾时，否决该修改及其派生延续。保留真实G𝄪5修正。未知上下文仍保留旧逻辑并明确报告，不能据此宣称所有记号均已验证。</p>
    <img src="round71/unseen-prelude-op28-4/accidental-regression-source.png" alt="两个相接符头旁的升号，属于上方G3" style="display:block;width:700px;margin:auto">
    <p>完整新入口复用封存模型预测与分割mask，重新执行源图处理和文档组装：严格{s['matches']}/{s['expected']}，完全匹配{s['complete_bars']}/{s['reference_bars']}个容器；实际MIDI{m['matches']}/{m['expected']}。这属于已使用参考后的开发结果，不是新的盲测成功。</p>
    <p>剩余差异是印刷第13小节8个G3均被模型误写成G♯3。首次模型的602个有声音符节奏事件及5个休止事件与参考一致，但音高未全对。该页没有自由华彩，不能覆盖华彩能力。</p>
    <p>3项实际源图/延续控制通过；既有四首作品14页的5项旧变音修改均保留，源文件不变。这是源计划兼容性扫描，未重新认证14页整谱准确率。</p>
    <ul><li><a href="round71/prelude-owner-v1/candidate.musicxml">开发修复后完整MusicXML</a></li><li><a href="round71/prelude-owner-evaluation-v1.json">开发修复后逐项评估</a></li><li><a href="round71/run_source_supported.py">独立实验入口（支持--no-accidental-owner）</a></li><li><a href="round71/source_accidental_owner.py">记号归属检查源码</a></li></ul></section>'''
(ROOT / 'round71/checkpoint-verification.json').write_text(json.dumps(audit, indent=2), encoding='utf-8')
style = (ROOT / 'report-round70.html').read_text(encoding='utf-8').split('<style>')[1].split('</style>')[0]
page = f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>整首新谱首次冻结测试 · Round71</title><style>{style}</style><main>
<small>{audit['verified_local']} · 印刷钢琴谱 · 首次289项，开发292项固定输入</small>
<h1>肖邦 Op.28 No.4：整首首次测试</h1>
<section class="note"><b>首次严格593/602，开发修复后594/602；通用无错目标仍未完成。</b><p>首次冻结测试没有修改识别代码、模型或参数。先冻结289项输入，再下载完整一页PDF；全流程首次输出及日志封存后才取得同版参考MusicXML。未复用既有预测，首次失败或错误均保留。该作品未出现在本项目既有23份PDF的文件名与哈希中；模型训练数据是否包含本作品未知。</p></section>
<section><h2>原始模型与完整方案</h2><table><tr><th>方案</th><th>严格有声音符事件匹配</th><th>完全匹配容器</th><th>实际MIDI事件匹配</th></tr>{''.join(rows)}</table>
<p>严格事件比较包含小节容器、谱表、音高、起点、时值、记谱类型、装饰音及连音比例，未认证全部声部命名和排版语义。休止符另有诊断记录。匹配分数是事件一致性，不是单纯符头检测准确率；一次时值错误会导致后续事件起点错位。</p><p>原始XML的元素顺序不符合schema，首个评估报错及日志保留。表中模型基线采用封存前已生成的规范化XML；核对607个音符/休止事件后，音高、节奏、声部和装饰音字段均相同，仅39个显式accidental标签有差异。</p></section>
<section><h2>首次冻结结果中的差异</h2><table><tr><th>容器序号</th><th>参考标签</th><th>严格匹配</th><th>输出音符</th><th>缺少匹配事件</th><th>额外事件</th></tr>{detail}</table><p>缺少／额外事件包含音高或时间不一致，不能直接理解为漏掉或多识别了同样数量的物理符头。逐项差异在原始评估JSON中完整保留。</p></section>
{development}<section><h2>可复现记录</h2><p>首次输出封存：{seal['sealed_local']}<br>参考取得：{reference['downloaded_local']}。289项输入与首次输出文件经哈希复核保持原样。</p><ul>
<li><a href="round71/unseen-prelude-op28-4/first-whole-pdf/candidate.musicxml">完整MusicXML输出</a></li>
<li><a href="round71/unseen-prelude-op28-4/first-final-evaluation.json">逐容器差异与实际MIDI检查</a></li>
<li><a href="round71/unseen-prelude-op28-4/first-model-evaluation.json">原始模型评估</a></li>
<li><a href="round71/unseen-prelude-op28-4/first-run-seal.json">首次输出完整封存清单</a></li>
<li><a href="round71/checkpoint-verification.json">本轮核验摘要</a></li>
<li><a href="round71/upstream-sources/pr237.json">上游PR237现场元数据</a></li>
</ul><p>自由华彩仍保留自由记谱；本首测试不证明华彩识别能力。当前整谱方案仍属实验，任意乐谱零漏音、零节奏错误的目标尚未完成。</p></section>
</main></html>'''
(ROOT / 'report-round71.html').write_text(page, encoding='utf-8')
print(json.dumps({k:v for k,v in audit.items() if k not in ['independent_diagnostics']}, indent=2))
