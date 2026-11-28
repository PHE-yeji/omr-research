"""Publish measured progress with the complete requested scope still open."""
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
R = ROOT/'round98'
load = lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
save = lambda p,x:Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8')

def main():
    v = load(R/'verification-v2/results.json')
    cohort = load(R/'current-exports32-v2/results.json')
    old = load(R/'cohort-recovered-v1/results.json')
    assert len(cohort['pages'])==32
    assert all(Path(a['candidate']).read_bytes()==Path(b['candidate']).read_bytes()
               for a,b in zip(cohort['pages'],old['pages']))
    evaluation = load(R/'source-row-evaluation-v1.json')
    paths = {(p['work'],p['page']):p['candidate']for p in cohort['pages']}
    for row in evaluation['rows']:
        assert Path(row['candidate']).read_bytes()==Path(paths[row['work'],row['page']]).read_bytes()
        row['candidate'] = paths[row['work'],row['page']]
    save(R/'source-row-evaluation-v2.json',evaluation)
    controls = []
    for name,count in [('all-controls-final-v2.log',19),('round97-dependency-regression-v1.log',12)]:
        text = (R/name).read_text(encoding='utf-8')
        assert f'Ran {count} tests' in text and text.rstrip().endswith('OK')
        controls.append(dict(log=name,tests=count,passed=True))
    save(R/'workflow-run-audit-v1.json',dict(
        first_nested_fresh_image_failed='RuntimeError: bad allocation',
        first_cohort_exit_code=1,first_cohort_terminal_at_completed_pages=30,
        partial_cohort_and_failed_logs_retained=True,
        final_single_cohort_32_exit_code=0,
        final_single_cohort_xml_matches_recovered_cohort_all32=True,
        flat_fresh_stages=[89,90,93,94,95,96,97],flat_fresh_image_exit_code=0,
        memory_peak_not_measured=True))
    current_audit = load(Path(paths['jiewo',5]).with_name('audit.json'))
    assert not any(o['source_proof'] and o['source_proof']['symbol_index']==55
                   for o in current_audit['combined_native_owners'])
    save(R/'unresolved-whole-head-v1.json',dict(
        work='jiewo',page=5,source_staff=7,source_bar=1,lyric='喻',
        source_image=str(R/'unresolved-whole-head-source.png'),
        source_whole_notes=[dict(symbol=103,box=[890.9,2314.3,915.0,2331.7],staff_position=-6,voice1_probability=.4942),
                            dict(symbol=55,box=[914.9,2307.9,940.8,2325.7],staff_position=-5,voice1_probability=.9032)],
        current_source103_xml_ordinal=50,current_source55_missing_from_native_export=True,
        nearest_independent_region_center=[914.3965620994568,2319.509262596397],
        nearest_independent_region_size=[39.61545944213867,12.747549057006836],
        root_center_distance_pixels=11.966997598296402,
        current_individual_head_distance_gate_staff_spaces=.4,
        unresolved=True,reference_not_used_in_inference=True,
        next='Audit whole-second source planning and dropped member before accepting lyric onto the merged whole-note region. Do not merely loosen head distance.'))
    books=[]
    for work,name,count in [('taohua','三月桃花心中开',4),('chishui','四渡赤水出奇兵',8),
                            ('yingshanhong','映山红',6),('jiewo','借我 SATB',10)]:
        actual = len(list((ROOT/'round72/pages'/work).glob('page-*/source.png')))
        assert actual==count
        books.append(dict(work=work,name=name,source_pages_present=actual,
            complete_notes_rhythm_voices_lyrics_verses_melisma_crosspage_acceptance='incomplete'))
    save(R/'goal-acceptance-audit-v1.json',dict(
        objective='解决通用问题',four_complete_pdfs=books,
        three_supplied_images_complete_accuracy='incomplete',
        chopin_free_cadenza_51_of_51_notes_and_correct_notation_rhythm='incomplete',
        preserve_free_cadenza_without_asserting_fixed_performance_duration=True,
        full_lyric_accuracy_verified=False,whole_score_accuracy_verified=False,
        stronger_historical_music_candidates=str(ROOT/'round86/final-candidates-v3'),
        historical_rest_rhythm_pitch_stages_not_all_integrated=True,general_goal_complete=False))
    rows = []
    for page in cohort['pages']:
        if page['new_lyrics']:
            texts=' / '.join(a['text']for a in page['new_lyrics'])
            relative=Path(page['candidate']).relative_to(ROOT).as_posix()
            rows.append(f'<tr><td>借我 p{page["page"]}</td><td>{html.escape(texts)}</td><td><a href="{relative}">MusicXML</a></td></tr>')
    body='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>歌词区间定位复核</title><style>body{max-width:1100px;margin:28px auto;padding:0 20px;font:17px/1.8 system-ui,"Microsoft YaHei",sans-serif;color:#202520}img{max-width:100%;height:auto}table{border-collapse:collapse;width:100%}td,th{padding:8px;border-bottom:1px solid #ccc;text-align:left}a{color:#185577}pre{white-space:pre-wrap}figure{margin:24px 0}</style>
    <h1>大字距歌词定位：新增19个有原图证据的绑定</h1>
    <p>2026-11-25。32份输入完成同规则处理，包括四份PDF的28页、三张原图及一份照片右页裁剪。新增19个歌词节点，分布在《借我》的8页。其余24份XML字节不变；全部旧音符、节奏字段、声部、歌词和ID保持。</p>
    <p>完整原图运行也复现第5页的6个新增绑定。当前共有7543个有音高节点、1171个歌词节点。这些节点数不是准确率；四份完整乐谱和自由华彩仍未验收。</p>
    <h2>定位原因与规则</h2><p>此前只用逆映射CTC中心点找附近字形。字距很大时，OCR区间内明明只有一个字，中心却落进空白，导致拒绝。现在对这类情况要求：原区间内唯一完整字形、唯一识别字符所有权、原始双视图同字、单字完整原图裁剪的双模型读取同字，再检查声部、起奏音符、冲突及重复应用。原分数和原始区间保留，不由歌词语义补字。</p>
    <p>最初的29个诊断假设中，26处通过当前字形范围校验并取得新裁剪证据，最终19处通过音符关联。两个OCR模型有关联，重复一致也不等于统计独立或准确率。19个新增中文字符的源图面板已人工查看；标点、省略号及整行准确性仍未完整评估。</p>
    <figure><img src="round98/new-source-lyric-contact-v1.png" alt="19个新增绑定的原图字形与音符上下文"><figcaption>原图上下文，标题为候选读数。图片只用于复核，不作为推理答案。</figcaption></figure>
    <table><tr><th>页</th><th>新增绑定</th><th>候选</th></tr>'''+''.join(rows)+'''</table>
    <h2>完整行仍有失败</h2><p>“不言而喻啊”此前只有“而”，现在为“不而啊”，仍缺“言、喻”，整行判失败。9条完整行开发控制仍是7/9通过，不能用新增字符数代替整行准确率。“言”原分数不足；“喻”的字形已确认，但全音符检测区域合并，且原生导出还缺此处另一个全音符。继续保留失败，下一步应先修复完整音乐事件，不能只放宽谱头距离。</p>
    <figure><img src="round98/unresolved-whole-head-source.png" alt="喻上方未完成的相邻全音符"><figcaption>仍开放：相邻全音符及其歌词。</figcaption></figure>
    <figure><img src="round98/verification-v2/jiewo-05-after.png" alt="第5页实际重排"></figure>
    <h2>验证与运行</h2><p>32份候选均通过代码重放、重复应用、XML结构及实际导入的谱号检查；19个新歌词也核对了实际导入的note或chord事件、声部、声线和段号。19项本轮测试、12项上一轮回归通过；旧封存哈希保持。</p>
    <p>新反例还修复了一个冲突：源字形ID被挪到另一个音符后，系统应保留并报告冲突，不能再次插入相同ID。相关首轮失败日志保留。</p>
    <p>首次嵌套新图运行报bad allocation，首次批处理也在30份完成后退出。之后把新图流程改为依次执行并退出每个原有阶段；完整新图运行通过，单独重跑的32份批处理也全部通过。未测内存峰值，不据此承诺任意机器的内存表现。旧失败输出均保留。</p>
    <p><a href="round98/verification-v2/results.json">最终重放与实际导入证据</a> · <a href="round98/source-row-evaluation-v2.json">完整行评估</a> · <a href="round98/goal-acceptance-audit-v1.json">完整目标验收状态</a> · <a href="report-round97.html">低音谱号修复</a></p>
    <p>可复用新图入口：<a href="round98/recognize_page.py">recognize_page.py</a>，参数为 --image INPUT.png --out NEW_DIRECTORY。依次运行原模型、几何、OCR与源证据规则，输入无需提供文字答案。</p>
    <h2>尚未完成的完整目标</h2><p>四份谱全部音符、节奏、声部、中文歌词、多段歌词、一字多音、跨页合并；三张图片完整准确性；肖邦自由华彩51/51及正确的自由华彩记谱。部分历史休止和节奏修复尚未接入新图链，更强的历史候选仍保留，当前结果不宣称替代它们。</p></html>'''
    (ROOT/'report-round98.html').write_text(body,encoding='utf-8')
    save(R/'checkpoint-verification-v1.json',dict(**v,controls=controls,
        new_19_source_cjk_glyphs_visually_inspected=True,
        actual_render_jiewo_p5_and_p7_visually_inspected=True,
        full_row_development_controls_passed=7,full_row_development_controls_total=9,
        unresolved_whole_note_and_missing_lyric_preserved=True,
        browser_preview_performed=False,no_live_jobs=True))
    print(ROOT/'report-round98.html')

if __name__=='__main__':
    main()
