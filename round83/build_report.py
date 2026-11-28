"""Build the three-new-images test report without altering engine outputs."""
import hashlib
import html
import importlib.metadata
import json
import os
import platform
import shutil
import subprocess
import xml.etree.ElementTree as E
from pathlib import Path
from urllib.parse import quote

R=Path(__file__).resolve().parent
BASE=R.parent
load=lambda p:json.loads(p.read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
esc=lambda s:html.escape(str(s))
link=lambda p,label:f'<a href="{quote(Path(p).relative_to(BASE).as_posix())}">{esc(label)}</a>'
img=lambda p,alt:f'<img loading="lazy" src="{quote(Path(p).relative_to(BASE).as_posix())}" alt="{esc(alt)}">'
results=load(R/'evaluation-v1/results.json')
refs=load(R/'source-reference-v1.json')['references']
notation=[]
for row in results['cases']:
    rt=E.parse(row['candidate']).getroot()
    audit={k:row[k]for k in ['case','engine','variant']}
    audit.update(explicit_accidental_nodes=len(rt.findall('.//accidental')),beam_nodes=len(rt.findall('.//beam')),
                 source_required_accidentals=refs[row['case']]['accidentals'],
                 missing_accidental_tags=[],
                 accidental_absence_changes_rendered_notation_but_not_xml_pitch_alter=True)
    if row['case'].startswith('clean'):
        measures=rt.findall('./part/measure')
        for target,value in refs[row['case']]['accidentals'].items():
            m,n=map(int,target.split(':'));actual=measures[m-1].findall('note')[n-1].findtext('accidental')
            if actual!=value:audit['missing_accidental_tags'].append(dict(source_measure=m,source_note=n,expected=value,actual=actual))
    notation.append(audit)
(R/'notation-audit-v1.json').write_text(json.dumps(notation,ensure_ascii=False,indent=2),encoding='utf-8')

environment=dict(python=platform.python_version(),platform=platform.platform(),
                 packages={p:importlib.metadata.version(p)for p in ['torch','onnxruntime-gpu','music21','verovio','mido','Pillow']},
                 engine_commits={})
for name,path in [('homr',BASE.parent/'homr'),('copisteria',BASE/'round73/copisteria-source')]:
    environment['engine_commits'][name]=subprocess.check_output(['git','-C',str(path),'rev-parse','HEAD'],text=True).strip()
environment['runtime_notes']='Both engines ran locally on CUDA. Original bytes retained. JPG-to-PNG decoded pixels equal. Right-page crop is integer rectangle only; no rescaling, recoloring, deskewing or dewarping.'
(R/'environment-v1.json').write_text(json.dumps(environment,indent=2),encoding='utf-8')

notes={
 'clean-3-8':('图一：清晰 3/8，三升号','homr：26/26 音的音高、时值、附点、小节内起点全对；8/8 小节，完整导入和实际 MIDI 核验通过。copisteria 也通过音符核对。','两套导出的终止线类型都不符。homr XML 未写临时升降号与符梁：源谱的 E♯、G♮在实际重排中消失，成组短音显示为散旗。'),
 'clean-2-4':('图二：清晰 2/4，两降号','homr：22/22 音的音高、时值、附点、小节内起点全对；8/8 小节，完整导入和实际 MIDI 核验通过。','copisteria 第 6 小节漏 B♭4 十六分音符，后续 A4 提早 1/4 拍。homr 实际重排漏 B♮、F♯、E♮、F♯四处显示升降号，未保留符梁；两套终止线类型均不符。'),
 'book-photo':('图三：书页实拍，门德尔松 809','仅裁右页后，homr 的 138 个音符和 2 个休止符按书写顺序逐项对上：音高、时值、附点无差异。没有人工补音、改时值或按参考答案修复。','原图直接识别会混入左页。裁后 homr 仍多出一个空小节（37/36），一房终止落在空小节，二房未闭合，临时升降号和符梁显示缺失，终止线类型错误。copisteria 裁后漏第 2 小节 A♭4 十六分音符（137/138）。反复、连线和强弱不能宣称全部正确。'),
}

body=['<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>三张新谱图实测 · 2026-11-25</title>',
'''<style>
*{box-sizing:border-box}body{margin:0 auto;max-width:1120px;padding:36px 22px 80px;background:#f5f5f1;color:#202521;font:16px/1.8 system-ui,"Microsoft YaHei",sans-serif}h1{font-size:30px;line-height:1.4}h2{font-size:23px;margin:0 0 16px}p{margin:12px 0}article,section{background:white;border:1px solid #dcded6;border-radius:10px;padding:24px;margin:24px 0}a{color:#24593d;overflow-wrap:anywhere}img{max-width:100%;height:auto;border:1px solid #ddd;background:white;display:block;margin:12px 0}table{border-collapse:collapse;width:100%;font-size:15px}th,td{text-align:left;border-bottom:1px solid #ddd;padding:12px;vertical-align:top}.scroll{overflow:auto}.bad{border-left:4px solid #a74f32;padding-left:14px}.ok{border-left:4px solid #39744b;padding-left:14px}details{margin:18px 0}summary{cursor:pointer;font-weight:600}.sub{font-size:14px;color:#515a53}.links a{display:inline-block;margin-right:18px}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f1f2ed;padding:16px;font-size:13px}figcaption{font-size:14px;color:#515a53}@media(max-width:600px){body{padding:18px 12px}h1{font-size:25px}article,section{padding:16px}}
</style>''',
'<h1>三张新谱图：音符识别与导出分别验收</h1><p>2026-11-25 · homr 与 copisteria 本地首轮实测 · 原图、未经人工修补的预测和失败结果全部保留。</p>',
'<section><p class="ok"><strong>homr 前两张共 48 个音，音高、时值、附点和小节内起点全部核对通过；第三张裁出右页后，138 音＋2 休止符的书写序列也全部对上。</strong></p><p class="bad"><strong>这不等于三份输出已完美。</strong>实际重排暴露了临时升降号、符梁和终止线的导出问题；第三张还有反复房号与空小节问题。全自动原图直接输入第三张也未通过。</p><p>音符核对参考来自逐音目视转录，用途仅为独立评估。转录者已见过首轮输出，因此这不是盲测。推理先运行并封存，未读取这份参考。</p></section>',
'<section><h2>全部 8 次自动识别</h2><div class="scroll"><table><thead><tr><th>输入</th><th>引擎</th><th>有音高节点<br>实际 / 原谱</th><th>小节<br>实际 / 原谱</th><th>书写事件序列<br>编辑数</th><th>小节＋起点全等</th><th>MusicXML XSD</th></tr></thead><tbody>']
for row in results['cases']:
    label={'clean-3-8':'图一原图','clean-2-4':'图二原图','book-photo':'图三原图'if row['variant']=='original'else'图三仅右页裁切'}[row['case']]
    body.append(f'<tr><td>{label}</td><td>{esc(row["engine"])}</td><td>{row["actual_pitched_notes"]} / {row["expected_pitched_notes"]}</td><td>{row["actual_measures"]} / {row["expected_measures"]}</td><td>{row["sequence_comparison"]["edit_distance"]}</td><td>{"通过"if row["strict_measure_events_equal"]else"未通过"}</td><td>{"通过"if row["xsd_valid"]else"未通过"}</td></tr>')
body.append('</tbody></table></div><p class="sub">编辑数比较完整书写事件的音高、时值、音符类型和附点，含休止符；小节结构另行比较。数量相等本身不是准确率，未用节点数量判断对错。</p></section>')
for case,(title,good,bad)in notes.items():
    variant='right-crop'if case=='book-photo'else'original'
    hr=next(r for r in results['cases']if(r['case'],r['engine'],r['variant'])==(case,'homr',variant))
    cr=next(r for r in results['cases']if(r['case'],r['engine'],r['variant'])==(case,'copisteria',variant))
    body.extend([f'<article id="{case}"><h2>{title}</h2>',f'<p class="ok">{good}</p><p class="bad">{bad}</p>',
                 '<div class="links">'+link(Path(hr['candidate']),'homr 原始 MusicXML')+link(Path(cr['candidate']),'copisteria 原始 MusicXML')+'</div>',
                 '<figure>'+img(R/f'inputs/{case}/source.png','原始输入图')+'<figcaption>原始输入；未覆盖、未改像素。</figcaption></figure>'])
    if case=='book-photo':
        body.append('<details open><summary>右页裁切输入与 homr 实际重排</summary>'+img(R/'inputs/book-photo-right-crop/source.png','右页裁切输入')+'<p class="sub">裁切坐标 (310,230)–(1252,923)，原图 1440×1080，输出 942×693。仅移除周边；裁切区域逐像素相同。</p>')
    else:body.append('<details open><summary>homr 原始 XML 实际重排</summary>')
    body.append(img(R/f'evaluation-v1/{case}-homr-{variant}/layout-01.png','未经修补的 homr XML 重排')+'<p class="sub">这是实际预测重排，未拿手抄参考重新生成乐谱。临时升降号和符梁显示问题可直接对照原图。</p></details>')
    if case.startswith('clean'):
        body.append('<p>'+link(R/f'evaluation-v1/{case}-homr-original/actual.mid','homr 实际 MIDI')+' · MIDI 的音高、起点和时长与参考相符（Verovio 末端默认提前 1 tick）。此项仅证明导出音符播放，不能证明谱面显示完整。</p>')
    missing=cr['sequence_comparison']['edits']
    if missing:
        body.append('<details><summary>另一引擎的具体音符差异</summary><pre>'+esc(json.dumps(missing,ensure_ascii=False,indent=2))+'</pre></details>')
    body.append('</article>')
body.extend(['<section><h2>定位到的代码问题</h2><p>homr 的 4 份原始输出都未通过 MusicXML XSD，存在 attributes 内 clef/key、pitch 内 octave/alter，以及 note 内 type/voice 的元素顺序问题；4 份 copisteria 输出通过。Music21 和 Verovio 能容错读取 homr，并不等于原文件符合格式标准。每份详细错误保存在评估 JSON。</p><p>homr 在 build_note_chord 生成 pitch/alter，未生成 accidental 显示节点，且整份结果没有 beam 节点；实际重排成为散旗。音符播放可以正确，乐谱显示仍会丢失信息。</p><p>第三张的模型 token 在第一房结束处依次给出 repeatEndStart、voltaStop、barline、voltaStart。原写出器在 repeatEndStart 后开启下一小节，又把随后的 barline 当成新的小节边界，于是生成了仅含反复与房号终止的空小节。第二房也缺少终止 token。源文件和该次 token 均已封存，未在这里按参考硬改。</p><p>build_barline_style 把 bolddoublebarline 固定写成 heavy-heavy，两张清晰原谱的末线实际为 light-heavy。copisteria 两张末线则写成 light-light。</p><p>该轮没有修改引擎或套用四份合唱谱的实验适配器。此前合唱谱、中文歌词与自由华彩的完整验收状态没有因这三个新样本而改变。</p></section>',
'<section><h2>证据与复现</h2><div class="links">'+link(R/'evaluation-v1/results.json','逐项评估 JSON')+link(R/'notation-audit-v1.json','谱面显示检查')+link(R/'source-reference-v1.json','独立参考：仅评估')+link(R/'environment-v1.json','源码版本和环境')+link(R/'baseline-seal-v1.json','首轮输出 SHA-256')+link(R/'page-inputs.json','输入身份')+link(R/'crop-inputs.json','裁切映射')+'</div>',
'<p>所有预测在本机运行；原文件、首轮失败输出和模型缓存保留。3 张原图各跑两引擎，右页裁切再各跑一次，共 8 次。本轮未增加手工答案或图片专用修补规则。</p><p>运行入口：round83/run_homr.py、run_copisteria.py 和两个 *_crop.py；使用既有 Python 环境及本地权重。evaluate.py 只做事后评估。推理入口不读取 source-reference-v1.json。</p>',
'<p>本轮验收的是这三张输入；不能由此推断任意谱都能保证 100%，这三个样本也不含歌词。</p></section></html>'])
report=BASE/'report-round83.html';report.write_text('\n'.join(body),encoding='utf-8')
(R/'README.txt').write_text('三张新谱图实测，2026-11-25\n\n报告：../report-round83.html\n\nhomr 图一26/26、图二22/22音高/时值/附点/小节内起点全对；实际完整导入与MIDI核验通过。图三仅裁右页后138音+2休止书写序列全对，但反复结构有空小节和未闭合二房。\n\n原始输出存在临时升降号显示、符梁、终止线错误，不能标记完美。copisteria 图二和裁切图三各漏1音。\n\n未经人工补音或更改时值。原图完整首轮失败结果保留。参考转录只做事后评估，非盲测。三张不含歌词；原四份谱的完整验收仍未完成。\n',encoding='utf-8')
print(report)
