"""Publish actual round-six evidence without promoting partial scores."""
import hashlib,html,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def read(name):return json.loads((ROOT/name).read_text())

def main():
    for name in ['report.html','evaluation-summary.json']:
        dest=ROOT/(name.replace('.html','-round5.html').replace('.json','-round5.json'))
        if not dest.exists():shutil.copy2(ROOT/name,dest)
    ordinary=read('round6/ordinary-final/results.json')
    checks=read('round6/checks-final/results.json')
    beams=read('round6/audiveris-pr1073-beam-comparison.json')
    matched=read('round6/pr1073-cadenza47-head-correspondence.json')
    result={'status':'multi_beam_single_hand_candidates_and_upstream_crossstaff_patch_tested_general_incomplete',
       'general_goal_complete':False,'independent_new_work_full_accuracy_this_round':False,
       'previous_source_checked_selected_pitches_preserved':[193,96],
       'actual_candidate_tests':checks,'ordinary_pages':{'passed':sum(x['passed']for x in ordinary),'total':len(ordinary)},
       'physical_beam_controls':read('round6/beam-evidence-controls.json'),
       'upstream_pr1073':{'source':'https://github.com/Audiveris/audiveris/pull/1073','merged_date':'2026-10-01',
            'method':'Exact three upstream files compiled against baseline runtime jars, loaded first on classpath; existing checkout untouched.',
            'actual_beam_detection_comparison':beams,'full_pitch_or_rhythm_accuracy_verified':False},
       'audiveris_small_symbols_selected_source_head_correspondence':[{k:v for k,v in x.items()if k!='matches'}for x in matched],
       'glyph_neighbor_experiment':{'selected_windows':46,'old_top1_correct':35,'new_top1_correct':37,
            'old_accepted':22,'old_wrong_accepted':1,'new_accepted':24,'new_wrong_accepted':0,
            'independent_holdout':False,'source_pitches_certified':False},
       'remaining':['Cross-staff voice/onset and local clef reconstruction','Ledger-aware pitch geometry',
            'Accidental carry before and after physical reconstructed runs','Unpaired/ossia staff layout',
            'Measured tuplets vs provisional free cadenza semantics','Whole-score independent source annotation'],
       'automatic_publication_approved':False}
    (ROOT/'evaluation-summary.json').write_text(json.dumps(result,indent=2))
    (ROOT/'round6/evaluation-summary.json').write_text(json.dumps(result,indent=2))
    content='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>通用识谱实验 · 第六轮</title>
<style>body{margin:0;background:#f3f5f7;color:#172435;font:16px/1.75 "Microsoft YaHei",sans-serif}main{max-width:1130px;margin:40px auto;padding:32px;background:white;border-radius:16px}h1{margin:0 0 8px;font-size:30px}h2{margin-top:28px;font-size:22px}p{margin:10px 0}table{width:100%;border-collapse:collapse}td,th{text-align:left;border-bottom:1px solid #dce3e9;padding:12px}th{background:#eaf1f6}.status{padding:15px;background:#fff2d9;border-left:5px solid #c68114}a{color:#075c94}img{max-width:100%;height:auto;border:1px solid #d7e0e7;border-radius:8px}.small{font-size:14px;color:#516176}code{background:#eff3f6;padding:2px 5px}li{margin:6px 0}</style><main>
<h1>通用识谱实验 · 第六轮</h1><p class="small">2026-11-11 · 实际扫描图、真实代码补丁、完整保留失败记录</p>
<p class="status"><strong>目标仍未完成。</strong>已推进多重连梁、单手候选和和弦保留，也复现了现有项目的跨谱表修复。新候选的全部音高与节奏尚未逐音核准；本轮使用先前失败页开发，不算新的独立作品留出测试。</p>
<h2>现有解决方案：确实有修复，但不能直接得到满分</h2>
<p><a href="https://github.com/Audiveris/audiveris/issues/1072">Audiveris #1072</a> 是跨谱表连梁不能作为整体识别的问题；<a href="https://github.com/Audiveris/audiveris/pull/1073">PR #1073</a> 于2026年10月1日合并。本机8月版本没有此修复。已下载其原始补丁，独立编译三个源文件，以类路径覆盖测试；原有 Audiveris 源码与安装包未被修改。</p>
<table><tr><th>实际输入／条件</th><th>结果</th><th>能证明什么</th></tr>
<tr><td>《匈牙利狂想曲2》PDF第2页，补丁前／后</td><td>32 → 39 条识别连梁</td><td>补回7条连梁；不是新增7个正确音符</td></tr>
<tr><td>同曲第5页，补丁前／后</td><td>25 → 31 条识别连梁</td><td>补回6条连梁，原图对应位置已标示</td></tr>
<tr><td>第5页所选47个小音头，默认设置</td><td>0/47 个源图位置对应</td><td>默认关闭小音头识别</td></tr>
<tr><td>开启 smallHeads + smallBeams</td><td>37/47 个源图位置对应</td><td>配置改进明显，仍漏10个；未宣称音高和节奏正确</td></tr>
<tr><td>小音符设置 + PR #1073</td><td>仍为37/47</td><td>该补丁未进一步补齐这个片段的音头</td></tr></table>
<p><a href="round6/pr1073-cadenza47-head-correspondence.json">四组音头位置对应数据</a> · <a href="round6/audiveris-pr1073-beam-comparison.json">补丁前后连梁数据</a> · <a href="run_audiveris_reuse.py">可复用的四种配置入口</a></p>
<img src="round6/small-heads-37-of47-source.png"><p class="small">绿色：小音头模式中找到对应位置的37个头；橙色：所选47个中仍未对应的10个。这张图只评估源图音头位置覆盖。</p>
<h2>本地 homr 扩展的实际改动</h2><ul>
<li>符干必须从音头正确一侧接出，避免把密集顺序音误合成和弦，或把重升号算作音头。</li>
<li>共享音头与符干的 Hough 候选合并；直接从扫描图数粗连梁笔画，允许书写十六／三十二／六十四分音符。连梁条数不推断连音比。</li>
<li>一枚真实源图音头只保留一个连梁归属。普通舒曼小节曾因重复计数误触发，已保留该失败并修复。</li>
<li>允许单手候选；另一手从原始 XML 复制实际声部、起点、时值、和弦、休止及变音号，避免逐个清除 chord 造成串行化。</li>
<li>需要时提升整份 XML 的 divisions 并同比缩放，以精确表示更短书写时值。其他小节的实际时值不变。</li>
<li>利用前一枚物理音头位置遮掉更早的变音号，消除本段发现的一次高置信度错认；未知结果仍保留复核。</li></ul>
<h2>回归和限制</h2><table><tr><th>验证</th><th>结果</th><th>范围</th></tr>
<tr><td>既有《爱之梦》已核对片段</td><td>193 + 96 个事件保持</td><td>与第五轮源图核准事件逐项相同；新扩出的其他小节未核准</td></tr>
<tr><td>普通《月光》与舒曼页</td><td>8/8 没有误选自由华彩</td><td>只检查误触发，不是全页音高节奏满分</td></tr>
<tr><td>实际笔画删除、坐标平移、重复 Hough 与符号排除</td><td>4/4</td><td>35个所选音头的连梁证据；不证明音高</td></tr>
<tr><td>新候选的未重建另一手</td><td>四页检查通过，其中3页含未重建手</td><td>保留基线不代表基线正确</td></tr>
<tr><td>原 Op.53 51/51、242/242</td><td>历史核准产物保留，八度6个拥有脚本哈希未变</td><td>本轮未把新的多重连梁候选入口完整重跑原14页</td></tr></table>
<p>《匈牙利狂想曲2》第2页已输出两个候选小节，第5页已输出47头候选。跨谱表的声部、先后关系和局部谱号仍有问题；加线音高几何、华彩起点前后的变音延续也未解决，不能把生成了 MusicXML 或 XSD 通过当成识别成功。</p>
<p>所有候选仍标记 <code>automatic_publication_approved=false</code>。用户已选择自由华彩记谱：书写时值是占位，不宣称演奏秒数，也不凭空增加3:2比例。</p>
<p><a href="round6/checks-final/results.json">四页候选、事件保留与回归结果</a> · <a href="round6/ordinary-final/results.json">普通页复测</a> · <a href="round6/beam-evidence-controls.json">真实笔画反证</a> · <a href="round6/evaluation-summary.json">结构化本轮结果</a> · <a href="report-round5.html">保留的第五轮报告</a></p>
<h2>下一步</h2><p>优先按实际加线笔画定位高低音，再建立跨谱表的统一声部时间轴和局部谱号；把小音头模式与现有音头分割证据结合，继续补齐漏头。完成这些后，冻结代码，在未参与开发的作品／谱页上逐音核对整段音高、变音与记谱时值。通用目标保持未完成。</p>
</main></html>'''
    (ROOT/'report.html').write_text(content,encoding='utf-8')
    (ROOT/'round6/report.html').write_text(content.replace('src="round6/','src="').replace('href="round6/','href="').replace('href="run_audiveris_reuse.py"','href="../run_audiveris_reuse.py"').replace('href="report-round5.html"','href="../report-round5.html"'),encoding='utf-8')
    print(json.dumps({'report':str(ROOT/'report.html'),'ordinary':result['ordinary_pages'],'general_goal_complete':False}))

if __name__=='__main__':main()
