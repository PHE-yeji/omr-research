"""Package the six uncorrected candidates and the actual evaluation findings."""
import hashlib
import html
import json
import shutil
import zipfile
from pathlib import Path
from xml.etree import ElementTree as E

BASE=Path(__file__).resolve().parent
load=lambda p:json.loads(Path(p).read_text(encoding='utf8'))
esc=lambda s:html.escape(str(s))

def main():
    evaluation=load(BASE/'evaluation-final-v1.json')
    spans=load(BASE/'spans-final-v1.json')
    runs=load(BASE/'first-pass-results-v1.json')
    pages=evaluation['pages']
    assert len(pages)==6 and all(p['ready'] for p in pages)
    assert all(r['exit_code']==0 and r['candidate_exists'] for r in runs)
    assert all(p['hash_matches_export_audit'] and p['schema_valid'] and p['import_succeeded'] for p in pages)
    findings={
        'inference_completed_pages':6,
        'source_measures':35,
        'vocal_exact_pitch_onset_duration_measures':sum(p['vocal_exact_measures'] for p in pages),
        'source_vocal_pitched_notes':sum(p['expected_vocal_pitched'] for p in pages),
        'actual_vocal_pitched_notes':sum(p['actual_vocal_pitched'] for p in pages),
        'vocal_exact_pitch_onset_duration_events':sum(p['exact_vocal_pitched_events'] for p in pages),
        'expected_lyric_characters':sum(len(p['expected_lyrics']) for p in pages),
        'actual_lyric_characters':sum(len(p['actual_lyrics']) for p in pages),
        'all_six_lyric_strings_match':all(p['lyric_text_exact'] for p in pages),
        'lyric_onset_binding_errors':sum(p['lyric_binding_error_count'] for p in pages),
        'source_vocal_slurs':sum(p['expected_slurs'] for p in spans['pages']),
        'exact_source_vocal_slurs':sum(p['exact_source_slurs'] for p in spans['pages']),
        'unexpected_vocal_dynamics':sum(len(p['unexpected_vocal_dynamics']) for p in spans['pages']),
        'actual_all_part_pitched_nodes':sum(p['all_part_pitched_nodes'] for p in pages),
        'source_pdf_notehead_glyphs':sum(p['pdf_note_glyphs'] for p in load(BASE/'evaluation-only/pdf-vector-vocal-check-v1.json')['pages']),
        'elapsed_recognition_seconds':round(sum(p['elapsed_seconds'] for p in runs),2),
        'source_reference_used_for_inference':False,
        'blind_evaluation':False,
        'recognition_code_changed_for_this_pdf':False,
        'candidate_manually_corrected':False,
        'piano_pitch_rhythm_fully_verified':False,
        'all_lyric_melisma_and_render_placement_verified':False,
        'cross_page_merged_score_verified':False,
        'whole_score_accuracy_verified':False,
        'general_goal_complete':False,
        'failed_source_vocal_measures':[m['source_measure'] for p in pages for m in p['measures'] if not m['pitch_onset_duration_exact']],
    }
    assert (findings['source_vocal_pitched_notes'],findings['actual_vocal_pitched_notes'],findings['vocal_exact_pitch_onset_duration_events'])==(126,123,120)
    assert findings['all_six_lyric_strings_match'] and findings['lyric_onset_binding_errors']==0
    assert findings['failed_source_vocal_measures']==[13,27,31]
    (BASE/'test-summary-v1.json').write_text(json.dumps(findings,ensure_ascii=False,indent=2),encoding='utf8')
    out=BASE/'deliverables-v1';out.mkdir(exist_ok=False)
    for page in pages:
        shutil.copy2(page['candidate'],out/f'满江红C-第{page["page"]}页-首轮未校正.musicxml')
    readme='''满江红 C：当前 Round99 图像识别链的六页首轮测试

本包保留未校正候选，不能作为已验收演奏谱。
6/6 页执行成功，MusicXML XSD 与 Verovio 导入通过。
人声原谱 126 音，输出 123 音；音高、起奏、时值同时一致 120/126。
93 字歌词文本及字符起奏绑定一致；延长线和最终排版尚未全部验收。
第 13、27、31 小节三连音漏音，部分时值、连线出错。
人声误加 35 个力度记号。钢琴部分仍有三连音、符头、谱号上下文及排版问题。
末尾第 34→35 小节的 G4 延音线保留。
分文件保持源 PDF 页边界，未声称跨页合并正确。
独立人工参照与 PDF 矢量几何仅用于评估，没有送入推理。
首轮预测、失败日志、参照初版及评估脚本均在 round100 保存。
'''
    (out/'请先阅读.txt').write_text(readme,encoding='utf8')
    for name in ['test-summary-v1.json','evaluation-final-v1.json','spans-final-v1.json','source-manifest.json']:
        shutil.copy2(BASE/name,out/name)
    archive=BASE/'满江红C-六页首轮测试-未校正.zip'
    assert not archive.exists()
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for path in sorted(out.iterdir()):z.write(path,path.name)
    lines=[]
    for p in pages:
        lines.append(f'<tr><td>{p["page"]}</td><td>{p["vocal_exact_measures"]}/{p["expected_measures"]}</td><td>{p["actual_vocal_pitched"]}/{p["expected_vocal_pitched"]}</td><td>{p["exact_vocal_pitched_events"]}/{p["expected_vocal_pitched"]}</td><td>{len(p["actual_lyrics"])}/{len(p["expected_lyrics"])}</td><td>{p["lyric_binding_error_count"]}</td><td>{len(spans["pages"][p["page"]-1]["unexpected_vocal_dynamics"])}</td></tr>')
    sections=[]
    for p in pages:
        n=p['page'];path=Path(p['candidate']).relative_to(BASE).as_posix()
        images=sorted((BASE/'rendered-v1'/f'page-{n:02}').glob('layout-*.png'))
        assert images
        previews=''.join(f'<img loading="lazy" src="{x.relative_to(BASE).as_posix()}" alt="第{n}页首轮重排结果">' for x in images)
        bad=[m['source_measure'] for m in p['measures'] if not m['pitch_onset_duration_exact']]
        sections.append(f'''<section><h2>第 {n} 页 · 人声错误小节 {esc(bad or '无（限音高、起奏、时值）')}</h2>
          <p>原谱歌词：{esc(p['expected_lyrics'])}<br>输出歌词：{esc(p['actual_lyrics'])}</p>
          <p><a href="{path}">未校正 MusicXML</a> · <a href="first-pass-v1/page-{n:02}/export/layout-01.svg">SVG</a> · <a href="page-{n:02}-first-pass-v1.log">运行日志</a></p>
          <div class="compare"><figure><figcaption>原谱，第 {n} 页</figcaption><img loading="lazy" src="pages/page-{n:02}/source.png" alt="第{n}页原谱"></figure><figure><figcaption>实际输出，未按答案修补</figcaption>{previews}</figure></div></section>''')
    report=f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>满江红 C · 六页首轮识别实测</title><style>
body{{font:16px/1.65 "Microsoft YaHei",sans-serif;color:#20242b;background:#f3f4f6;margin:0}}main{{max-width:1400px;margin:auto;padding:32px}}h1{{font-size:30px}}h2{{font-size:23px}}section,.intro{{background:white;padding:24px;margin:24px 0;border:1px solid #ddd;border-radius:8px}}.bad{{color:#a02020;font-weight:bold}}a{{color:#155eaa}}table{{border-collapse:collapse;width:100%}}th,td{{padding:10px;border-bottom:1px solid #ddd;text-align:left}}th{{background:#eef1f5}}.compare{{display:grid;grid-template-columns:1fr 1fr;gap:16px}}figure{{margin:0;min-width:0}}figcaption{{padding:8px;background:#eef1f5}}img{{width:100%;height:auto;background:white}}code{{font-family:Consolas,monospace}}@media(max-width:800px){{main{{padding:12px}}.compare{{grid-template-columns:1fr}}table{{font-size:12px}}th,td{{padding:5px}}}}</style>
<main><h1>《满江红 C》六页首轮识别实测</h1>
<div class="intro"><p class="bad">结论：尚未达到完整、无错识别。当前方案可复用执行，但这份新谱仍有明确漏音、节奏与符号误检。</p>
<p>当前 Round99 从原图完整运行，300 dpi，6 页均完成。独唱与钢琴伴奏导出为两个 Part、三条谱表；按原 PDF 页分别输出，共 35 小节。单次运行合计 {findings['elapsed_recognition_seconds']:.2f} 秒。</p>
<p><strong>人声 126 音中保留 123 音，120 音的音高、起奏、时值同时一致；32/35 小节在这三项上完全一致。93/93 字歌词文本及起奏绑定一致，24 条原谱人声连音线有 21 条端点一致。误加 35 个力度记号。</strong></p>
<p>这组数字只针对完整人声参照，不是整谱准确率。钢琴没有完成逐音和节奏验收。原 PDF 可提取 1974 个 OpusStd 音头字形，输出有 1908 个 pitch 节点；这里只记录数量差异，不能把差值等同于已经逐音定位的错误数。</p>
<p><a href="满江红C-六页首轮测试-未校正.zip">下载六页未校正 MusicXML 与评估数据</a> · <a href="evaluation-final-v1.json">逐音与歌词起奏对照</a> · <a href="spans-final-v1.json">连线与力度检查</a> · <a href="test-summary-v1.json">汇总数据</a></p></div>
<section><h2>逐页结果</h2><p>“完全一致音符”要求音高、起奏和时值同时一致；缺失或时间有误均不算通过。</p>
<table><thead><tr><th>页</th><th>人声小节一致</th><th>人声保留音数</th><th>完全一致音符</th><th>歌词字符一致</th><th>歌词起奏错位</th><th>误加力度</th></tr></thead><tbody>{''.join(lines)}</tbody></table></section>
<section><h2>已确认错误与证据</h2><ol>
<li><strong>第 13 小节，“和”：</strong>原谱 D4–E4–D4 三连音缺中间 E4；输出将两个 D4 误连为延音线，且有 1/3 拍的空档。原始检测将真实符头候选 #506 判为 tuplet_3，det=0.618，reading real.p=0.0031；后续各阶段没有恢复。<a href="evaluation-only/p2-m13-source-token-evidence.json">原始符号证据</a>。</li>
<li><strong>第 27 小节，“山”：</strong>原谱 D4–C4–A3 三连音缺中间 C4，并被写成两个普通八分音符（各 1/2 四分音符拍），三连音节奏丢失。“兰”的 E4 是正确音高，评估参照初版误写 F4 已通过原图与矢量坐标复核更正，初版保留。</li>
<li><strong>第 31 小节，“奴”：</strong>原谱 D4–E4–D4 三连音缺中间 E4；第一个 D4 时值变成 1/2 拍，两个 D4 又误接延音线。第 5 页首轮预览可直接看出三连音丢失。</li>
<li><strong>中文歌词被当成音乐符号：</strong>人声原谱没有这些力度标记，输出却有 35 个，包含 f、p、fz、sfz、fff 等。第 5 页“胡／虏／肉”等字周围可直观看到。保持歌词文字正确并不能消除这类误检。</li>
<li><strong>中途换谱号上下文仍有错误：</strong>第 3 页第 18、19 小节，原谱钢琴下谱表从低音谱号开始，小节中途再换高音谱号；当前 XML 在小节起点额外写入 G2，随后又有 G2/F4，重排可见错误起始谱号。6 页初始定义都有低音谱号，定义存在并不等于内部换谱号正确。</li>
</ol><p>第 34→35 小节末尾 G4 延音线 start/stop 保留；对应人声 5 音的音高、起奏和时值通过。</p></section>
<section><h2>评估方法与范围</h2><p>识别仅输入各页 PNG，没有输入文件名答案、PDF 文字层、人工音符或预期数量。人声参照由整行原谱逐音读谱，并用源 PDF 音头原点与真实五线谱线交叉复核全部 126 个音高；93 字歌词另与源文字层核对。时值、连线与歌词起奏独立于识别输出记录。这是人工参照对照测试，不是盲测。</p>
<p>6 份 XSD、实际导入、文件哈希检查通过；这些检查只证明文件能解析与重排。歌词延长线、最终字距和一字多音完整语义、钢琴全部音高时值、声部、八度记号、跨页合并与实际演奏尚未全部验收。当前候选没有人工修补，识别代码未针对这份 PDF 改动。</p></section>
{''.join(sections)}</main></html>'''
    (BASE/'report.html').write_text(report,encoding='utf8')
    print(json.dumps(findings,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
