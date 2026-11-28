"""All28 current candidates with an explicit source sign recovery review."""
import html
import json
import os
from pathlib import Path
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1];ROUND=ROOT/'round80'
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
esc=lambda x:html.escape(str(x))
rel=lambda p:os.path.relpath(Path(p).resolve(),ROOT).replace('\\','/')
link=lambda p,t:f'<a href="{esc(rel(p))}">{esc(t)}</a>'
titles={'taohua':'三月桃花心中开','chishui':'四渡赤水出奇兵','yingshanhong':'映山红','jiewo':'借我 SATB'}
file=ROOT/'report-round80.html';assert not file.exists();assets=ROUND/'review-assets-v1';assets.mkdir(exist_ok=False)
pages=load(ROUND/'final-candidates-v1/results.json')['pages'];renders={(p['work'],p['page']):p for p in load(ROUND/'final-render-v1/results.json')['pages']};cards=[]
for p in pages:
    work,index=p['work'],p['page'];folder=f'{work}/page-{index:02}';a=load(ROUND/'music-recovery-v1'/folder/'audit.json')
    im=Image.open(ROOT/'round72/pages'/folder/'source.png').convert('RGB');draw=ImageDraw.Draw(im)
    for r in a['insertions']:
        g=r['proposal'];x,y=g['independent_head']['center'];u=g['unit'];draw.rectangle((x-u,y-u,x+u,y+u),outline='#007a44',width=6)
        x,y,w,h=g['explicit_accidental']['glyph']['box'];draw.rectangle((x-3,y-3,x+w+3,y+h+3),outline='#126aba',width=4)
    im.thumbnail((1400,2000));image=assets/f'{work}-{index:02}-source.png';im.save(image);render=renders[work,index]
    layouts=' · '.join(link(f['path'],f'排版{j+1}')for j,f in enumerate(render['files']))
    cards.append(f'''<article id="{work}-{index}"><h2>{esc(titles[work])} · 原第{index}页</h2><p>本轮恢复 {p['source_note_insertions']} 音；原歌词保持；整页尚未完全验收。</p><p>{link(p['candidate'],'最新候选MusicXML')} · {layouts} · {link(ROUND/'music-recovery-v1'/folder/'audit.json','源符头/变音号/时序证据')} · {link(Path(p['candidate']).with_name('audit.json'),'源符梁及可逆记录')}</p><details><summary>原图与候选排版对照</summary><div class="compare"><figure><img src="{esc(rel(image))}" alt="原谱，绿色新音符、蓝色临时变音号"><figcaption>绿色为本轮补音，蓝色为实际临时变音号。</figcaption></figure><figure><img src="{esc(rel(render['files'][0]['path']))}" alt="当前候选排版首页"><figcaption>文件可排版不等于音符/节奏/歌词全部正确。</figcaption></figure></div></details></article>''')
summary={'date':'2026-11-25','pages_tested':28,'new_source_notes':1,'new_lyric_nodes':0,'final_pitched_nodes':7180,'final_lyric_nodes':1210,'source_beam_node_edits':2,
    'new_complete_bass_bar_events_verified':7,'actual_full_file_import_and_excerpt_midi_equal':True,'new_green_controls':4,'previous_round79_preserved':True,
    'source_and_xml_key_fifths_both5':True,'earlier_key_discrepancy_statement_was_incorrect':True,'whole_score_perfect_support_verified':False,'full_lyric_accuracy_verified':False,'all_original_requirements_met':False,'general_goal_complete':False,
    'report':str(file),'candidates':str(ROUND/'final-candidates-v1')}
(ROUND/'evaluation-summary-v1.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
text=f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>四份原谱28页：临时变音号漏音 · 第80轮</title>
<style>body{{font:16px/1.65 system-ui,"Microsoft YaHei",sans-serif;max-width:1420px;margin:32px auto;padding:0 20px;color:#17202c;background:#f7f8fa}}h1{{line-height:1.3}}article,section{{background:white;padding:22px;margin:22px 0;border:1px solid #d8dee6;border-radius:8px}}a{{color:#135c9b;overflow-wrap:anywhere}}details{{margin:14px 0}}summary{{cursor:pointer;font-weight:600}}.compare{{display:grid;grid-template-columns:1fr 1fr;gap:14px}}figure{{margin:0;min-width:0}}img{{width:100%;height:auto}}figcaption{{font-size:13px}}.status{{color:#9d3612;font-weight:600}}@media(max-width:700px){{body{{padding:0 10px;margin-top:18px}}article,section{{padding:12px}}.compare{{grid-template-columns:1fr}}}}</style>
<h1>四份原谱28页：临时升号与实际漏音</h1><p>2026-11-25 · 第80轮</p><p class="status">四份谱整体仍未达到音符、节奏、声部和歌词全部正确的验收要求。当前仍是逐页候选。</p>
<section><h2>实际E♯3恢复</h2><p>《映山红》第4页低音局部第15小节，原谱有C♯2、G♯2、C♯3、E♯3、G♯3、B3、C♯4。中间E♯3十六分音符没有被原引擎输出，原1/4拍空缺保留了位置。旧补音规则对可见变音号全部拒绝，因此不能安全恢复它。</p><p>现在以实际升号的通用字体字形、既有扫描CNN、原符号检测的同一空间归属共同核对；独立识别token、实心符头/符干/双符梁、测量谱线和实际低音谱号必须继续一致。源图擦掉升号即拒绝，不能用调号或token补回假升号。既有experiment3模型及其原有裁切合同沿用，模型分数不是校准准确率。28页同一规则仅新增这一音，打印明确升号，2处符梁节点按连续原图修正。</p><p>该完整低音小节7音在最终XML、Music21整页导入与按独立原谱转录生成的真实片段MIDI中一致。这是局部开发控制，不能证明全谱演奏和所有变音号正确。原7179音的音高、起点、时值、声部及1210个歌词保持，现7180音。</p><p>{link(ROUND/'yingshanhong-p4-bass-m15-source-v2.png','实际完整低音小节')} · {link(ROUND/'complete-bar-source-reference-v2.json','独立源参考')} · {link(ROUND/'complete-bar-import-midi-v2/results.json','实际整页导入及片段MIDI')} · {link(ROUND/'checkpoint-verification-v1.json','28页保留性和来源核验')}</p></section>
<section><h2>调号核实与剩余问题</h2><p>本轮工作过程中曾错误地怀疑当前XML把五个升号记成六个。随后直接核查原图、原始keySig_5s检测和XML：XML从局部第9小节起记录5，与原谱一致，无需修改调号。独立参考v1中的误判元数据保留并由v2纠正；抄录音符/起点/时值没有改变。</p><p>对剩余六处实际音符位置用原有通用字形/共同符干读取器排查，两处原融合符头获得多实心符头/共同符干的正向源证据，尚未转为已验收和弦。其他位置仍涉及加线音高、原检测排除、声部/和弦归属和独立token不足。歌词“来/米”、全部源字、多段歌词与一字多音、跨页总谱合并，以及原自由华彩51/51/未知连音要求仍未完成。</p><p>{link(ROUND/'yingshanhong-p4-bass-key.png','实际五升号源裁切')} · {link(ROUND/'remaining-source-shapes-v1.json','融合符头诊断')} · {link(ROUND/'explicit-gap-controls-v1/results.json','显式升号/擦除反例')} · {link(ROUND/'explicit-export-controls-v1/results.json','打印升号导出控制')} · {link(ROUND/'explicit-beams-controls-v1/results.json','双符梁控制')} · {link(ROOT/'report-round79.html','上一轮完整证据与未决范围')}</p></section>
{''.join(cards)}</html>'''
file.write_text(text,encoding='utf-8');print(json.dumps(summary,ensure_ascii=False,indent=2))
