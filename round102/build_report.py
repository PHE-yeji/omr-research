import html
import json
import shutil
import zipfile
from pathlib import Path

BASE=Path(__file__).resolve().parent
load=lambda p:json.loads(Path(p).read_text(encoding='utf8'))

def main():
    data=load(BASE/'export-evaluation-final-v1.json');pages=data['pages']
    assert len(pages)==6 and all(p['ready'] and not p['pitch_onset_duration_failures'] for p in pages)
    assert load(BASE/'fresh-verification-v1.json')['vocal_pitched_events_match']==27
    out=BASE/'deliverables-v1';out.mkdir(exist_ok=False)
    for p in pages:shutil.copy2(p['candidate'],out/f'满江红C-实验3072-第{p["page"]}页.musicxml')
    readme='''满江红 C：备用分辨率实验候选，整谱尚未验收

6 页，35 小节人声，126 音的音高、起奏与时值全部匹配独立参照。
93 字歌词及起奏绑定、24 条连音线端点、末尾延音线匹配；没有假人声力度记号。
钢琴全部音高与节奏、八度、换谱号、歌词延长线与排版、跨页合并尚未全部验收。
保留源页分文件，不宣称整谱完美。

该实验是把原生2080换成3072（比例96/65），不是修改PDF栅格化dpi。
6页先复用同原图独立几何/OCR以分离变量；第5页再用通用入口从原图重新计算检测、几何、OCR与导出，27音和22字起奏均通过。
旧32输入用相近1.5倍分辨率对照，已有明确负例：简单双降号谱第3小节带还原号B4误成Bb4。
所以没有把高分辨率设为通用默认，也没有自动选择最接近人工答案的输出。

通用实验入口（使用已有项目模型依赖）：
python -X utf8 round102/recognize_page.py --image INPUT.png --factor 1.476923076923077 --out NEW_DIRECTORY
factor必须显式给定且在(1,2]范围内；大小按32取整并限制4096。保留原生首轮与备用首轮。
通用稳态入口仍为 round101/recognize_page.py；不会自动切到本实验分辨率。
'''
    (out/'请先阅读.txt').write_text(readme,encoding='utf8')
    for name in ['export-evaluation-final-v1.json','fresh-verification-v1.json','old-controls-comparison-final-v1.json','verification-v1.json']:
        shutil.copy2(BASE/name,out/name)
    archive=BASE/'满江红C-人声126音验证-整谱未验收.zip';assert not archive.exists()
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for p in out.iterdir():z.write(p,p.name)
    table=''.join(f'<tr><td>{p["page"]}</td><td>{p["vocal_pitched_notes"]}/{p["source_pitched_notes"]}</td><td>{p["source_measures"]}/{p["source_measures"]}</td><td>{len(p["lyrics"])}/{len(p["expected_lyrics"])}</td><td>{p["exact_source_slurs"]}/{p["expected_slurs"]}</td><td>{p["vocal_dynamic_nodes"]}</td></tr>' for p in pages)
    sections=''.join(f'''<section><h2>第 {p['page']} 页：源谱与实验结果</h2><p><a href="exports3072-v1/page-{p['page']:02}/stage101/export/candidate.musicxml">MusicXML</a> · <a href="exports3072-v1/page-{p['page']:02}/stages.log">完整阶段日志</a></p><div class="compare"><figure><figcaption>原谱</figcaption><img loading="lazy" src="../round100/pages/page-{p['page']:02}/source.png" alt="第{p['page']}页原谱"></figure><figure><figcaption>3072实验候选，钢琴未完整验收</figcaption><img loading="lazy" src="rendered3072-v1/page-{p['page']:02}/layout-01.png" alt="第{p['page']}页实验输出"></figure></div></section>''' for p in pages)
    report=f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>备用分辨率实验 · 人声126音验证</title>
<style>body{{font:16px/1.7 "Microsoft YaHei",sans-serif;color:#20242b;background:#f3f4f6;margin:0}}main{{max-width:1360px;margin:auto;padding:28px}}section{{background:white;margin:22px 0;padding:24px;border:1px solid #ddd;border-radius:8px}}h1{{font-size:29px}}h2{{font-size:23px}}a{{color:#145ca8}}table{{border-collapse:collapse;width:100%}}th,td{{border-bottom:1px solid #ddd;text-align:left;padding:9px}}.compare{{display:grid;grid-template-columns:1fr 1fr;gap:15px}}figure{{margin:0;min-width:0}}figcaption{{background:#edf0f4;padding:8px}}img{{width:100%;height:auto}}.open{{color:#a02222}}code{{overflow-wrap:anywhere}}@media(max-width:800px){{main{{padding:12px}}.compare{{grid-template-columns:1fr}}}}</style>
<main><h1>备用分辨率实验：满江红 C 人声126音全部通过</h1>
<section><p><strong>在此 PDF 上，使用3072检测分辨率后，6页、35小节人声的126个音符，音高、起奏和时值均与原谱参照一致；93字歌词与起奏绑定、24条连音线端点、最后G4延音线也一致。</strong></p>
<p>这不是按答案补音：原图重新经过同一符号检测器和证据模型，只改变检测时的输入尺寸。中间符头恢复为音符后，原有时序、连线和歌词流程重新执行，三个漏音位置均恢复。</p>
<p class="open">这仍是候选实验，不能称整谱完美或通用问题已解决。钢琴、八度与中途换谱号、歌词延长线和排版、跨页合并尚未完整验收。旧谱明确出现高分辨率退化，因此当前默认入口仍是Round101，未自动替换为此分辨率。</p>
<p><a href="满江红C-人声126音验证-整谱未验收.zip">下载六页实验MusicXML及评估数据</a> · <a href="export-evaluation-final-v1.json">完整人声评估</a> · <a href="fresh-verification-v1.json">新图完整流程验证</a> · <a href="../round101/report.html">已接入的通用歌词误检修复</a></p></section>
<section><h2>六页完整人声对照</h2><table><thead><tr><th>页</th><th>音高/起奏/时值全对</th><th>完整小节全对</th><th>歌词及起奏全对</th><th>原谱连音线端点</th><th>假人声力度</th></tr></thead><tbody>{table}</tbody></table>
<p>人工参照来自整行原谱读谱，126个音高另由PDF音头坐标与实际谱线交叉复核；参照从未输入推理。文字来自原谱，分离评估代码仅在输出后运行。这不是盲测，也没有证明实际演奏回放完全正确。</p>
<p>6页对照先复用同一原图的几何与OCR以隔离分辨率变量；第5页另经新通用入口从原图重跑，包括全新检测、几何、OCR，27音和22字起奏再次通过。</p></section>
<section><h2>为什么不直接统一提高分辨率</h2><p>原PDF原生检测尺寸2080，实验2560和3072均完整保留。2560仍漏第31小节音符，且第18/19小节人声整小节休止丢失。3072在人声参照上通过，但对旧32输入的相近1.5倍分辨率实验产生31页时序内容变化，其中8页pitch节点变少；这些数量差异不能直接解释为准确率变化。</p>
<p><strong>已核实负例：</strong>用户提供的简单双降号谱，第3小节第三音有还原号，原生正确写B4；提高分辨率后写成Bb4。下面给出真实模型输出，未按参照修正。</p><figure><figcaption>原生：第3小节第三音还原号保留</figcaption><img src="clean-control-native.png" alt="原生识别保留B自然"></figure><figure><figcaption>提高分辨率：还原号丢失，成Bb4</figcaption><img src="clean-control-higher.png" alt="提高分辨率出现降B错误"></figure>
<p><a href="old-controls-comparison-final-v1.json">32输入原始输出差异</a> · <a href="scale-evaluation-v1.json">两种分辨率诊断评估</a>。正确的后续方向是按真实缺失符头、原图形状和独立几何核验局部补充，保留原有变音、声部和节奏，不能按“音符更多”或人工正确答案自动选整页。</p></section>
<section><h2>可复用的实验入口</h2><p><code>python -X utf8 round102/recognize_page.py --image INPUT.png --factor 1.476923076923077 --out NEW_DIRECTORY</code></p><p>该入口接受任意图片，保留原生首轮，显式按所给倍率计算备用尺寸，然后重做完整识别、歌词和导出。尺寸按32取整、上限4096；96/65将2080变成3072。旧32输入对照用的是相近1.5倍，而不是精确96/65。此入口只提供实验分支，不会自动选择胜者，也不保证其他输入更准确。</p></section>{sections}</main></html>'''
    (BASE/'report.html').write_text(report,encoding='utf8')
    print(json.dumps({'report':str(BASE/'report.html'),'archive':str(archive),'vocal':126,'lyrics':93,'general_goal_complete':False},ensure_ascii=False))

if __name__=='__main__':main()
