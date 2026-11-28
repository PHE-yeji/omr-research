"""Current28 candidates: source chord recovery and real chord MIDI validation."""
import html
import json
import os
from pathlib import Path
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1];ROUND=ROOT/'round81'
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
esc=lambda x:html.escape(str(x))
rel=lambda p:os.path.relpath(Path(p).resolve(),ROOT).replace('\\','/')
link=lambda p,t:f'<a href="{esc(rel(p))}">{esc(t)}</a>'
titles={'taohua':'三月桃花心中开','chishui':'四渡赤水出奇兵','yingshanhong':'映山红','jiewo':'借我 SATB'}
file=ROOT/'report-round81.html';assert not file.exists();assets=ROUND/'review-assets-v2';assets.mkdir(exist_ok=False)
pages=load(ROUND/'final-candidates-v2/results.json')['pages'];renders={(p['work'],p['page']):p for p in load(ROUND/'final-render-v2/results.json')['pages']};cards=[]
for p in pages:
    work,index=p['work'],p['page'];folder=f'{work}/page-{index:02}';a=load(ROUND/'music-recovery-v1'/folder/'audit.json')
    im=Image.open(ROOT/'round72/pages'/folder/'source.png').convert('RGB');draw=ImageDraw.Draw(im)
    for r in a['insertions']:
        for body in r['proposal']['bodies']:
            x,y=body['head']['center'];w,h=body['head']['size'];draw.rectangle((x-w/2-4,y-h/2-4,x+w/2+4,y+h/2+4),outline='#007a44',width=4)
    im.thumbnail((1400,2000));image=assets/f'{work}-{index:02}-source.png';im.save(image);render=renders[work,index]
    layouts=' · '.join(link(f['path'],f'排版{j+1}')for j,f in enumerate(render['files']))
    cards.append(f'''<article id="{work}-{index}"><h2>{esc(titles[work])} · 原第{index}页</h2><p>本轮恢复 {p['source_chords_recovered']} 组源和弦 / {p['source_note_insertions']} 音；旧歌词保持；整页尚未全部验收。</p><p>{link(p['candidate'],'最新候选MusicXML')} · {layouts} · {link(ROUND/'music-recovery-v1'/folder/'audit.json','实际源符头/符干/拍点证据')} · {link(Path(p['candidate']).with_name('audit.json'),'和弦首节点的源符梁及可逆记录')}</p><details><summary>原图与候选排版对照</summary><div class="compare"><figure><img src="{esc(rel(image))}" alt="原谱，本轮恢复的实际符头以绿色标记"><figcaption>绿色为本轮恢复的实际符头。</figcaption></figure><figure><img src="{esc(rel(render['files'][0]['path']))}" alt="当前候选排版首页"><figcaption>可排版不证明整页音符、节奏和歌词全正确。</figcaption></figure></div></details></article>''')
summary={'date':'2026-11-25','pages_tested':28,'new_source_chords':1,'new_source_pitched_notes':2,'new_lyric_nodes':0,'source_beam_node_edits':2,'final_pitched_nodes':7182,'final_lyric_nodes':1210,
    'new_source_piano_upper_bar_written_events':9,'new_source_piano_upper_bar_pitched_notes':8,'current_selected_complete_voice_bars':9,'selected_written_events':73,'selected_pitched_notes':70,
    'actual_full_file_import_and_excerpt_midi_equal':True,'main_green_controls':11,'experimental_faint_stem_checks':4,'faint_stem_prototype_integrated_into_candidates':False,
    'native_remaining_chord_flag_clipping_cause_traced_with_exact_replay':True,'whole_score_perfect_support_verified':False,'full_lyric_accuracy_verified':False,'all_original_requirements_met':False,'general_goal_complete':False,
    'report':str(file),'candidates':str(ROUND/'final-candidates-v2')}
(ROUND/'evaluation-summary-v2.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
text=f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>四份原谱28页：融合符头、和弦导出与真实播放 · 第81轮</title>
<style>body{{font:16px/1.65 system-ui,"Microsoft YaHei",sans-serif;max-width:1420px;margin:32px auto;padding:0 20px;color:#17202c;background:#f7f8fa}}h1{{line-height:1.3}}article,section{{background:white;padding:22px;margin:22px 0;border:1px solid #d8dee6;border-radius:8px}}a{{color:#135c9b;overflow-wrap:anywhere}}details{{margin:14px 0}}summary{{cursor:pointer;font-weight:600}}.compare{{display:grid;grid-template-columns:1fr 1fr;gap:14px}}figure{{margin:0;min-width:0}}img{{width:100%;height:auto}}figcaption{{font-size:13px}}.status{{color:#9d3612;font-weight:600}}@media(max-width:700px){{body{{padding:0 10px;margin-top:18px}}article,section{{padding:12px}}.compare{{grid-template-columns:1fr}}}}</style>
<h1>四份原谱28页：融合符头与同时发声的和弦</h1><p>2026-11-25 · 第81轮</p><p class="status">四份谱尚未达到音符、节奏、声部和歌词全部正确的要求。当前为逐页候选，完整四本总谱与原自由华彩要求继续核查。</p>
<section><h2>由实际墨迹恢复和弦</h2><p>《四渡赤水》第4页钢琴上谱表局部第1小节，原融合分割中心落在B4附近，但实际为A4、C5两个实心符头共用一根符干。沿用既有通用字形与完整墨迹/共同符干读取器，分别测量两音音高，局部检测完整视图和独立识别token补证，实际双符梁还须连到已确认邻音。一个1/4拍内部空缺由一个十六分音符和弦替代，两音共享3/4拍起点，没有占两份顺序时长。规则不读手抄参考、曲名或预期音数，整个28页仅新增这一组2音。</p><p>擦除任一源符头、打断共同符干或归属符梁、重复分割归属时均拒绝。原7180音的音高、起点、时值、声部和1210个歌词保持；现7182音。</p><p>{link(ROUND/'chishui-p4-piano-upper-m1-source.png','原图完整钢琴上谱表小节')} · {link(ROUND/'complete-bar-source-reference-v1.json','独立原谱转录')} · {link(ROUND/'chord-gap-controls-v2/results.json','源符头/符干/符梁/重复归属反例')} · {link(ROUND/'checkpoint-verification-v2.json','28页独立逆转核验')}</p></section>
<section><h2>真实MIDI检验与符梁归属</h2><p>首次导出把邻接和弦的符梁放在附属音节点，Verovio报告向chord添加beam错误，实际片段MIDI只剩一个音。已把实际共享符梁绑定到该和弦的首个MusicXML音符节点，音高/时值/拍点不改；失败版和实际错误MIDI保留。</p><p>新增完整上谱表小节包括1个八分休止、F4/A4十六分和弦、A4/C5十六分和弦、C5/F5八分和弦、F5/A5八分和弦，共9个书写事件、8个有音高音符。修正后XML、Music21整页导入和实际片段MIDI均与独立原谱参考一致。并用正确的实际声部容器归属复核此前8个控制小节，现9个选定完整声部小节73个事件/70音均通过。这些是开发控制，不能当作全谱准确率，其他声部及全部演奏表达仍未验收。</p><p>校验脚本原先的getContextByClass可能取得别的谱表的Voice上下文；新版从小节内实际Voice容器读取，单声部无Voice容器时读取该实际谱表的音符，避免按邻谱表的声部ID漏计。片段播放器默认提前1 tick关音。</p><p>{link(ROUND/'source-bars-import-midi-v3/results.json','9个完整声部小节真实导入/MIDI结果')} · {link(ROUND/'source-bars-import-midi-v2/chishui-04-p3-m1/actual-excerpt.mid','保留的错误和弦MIDI')} · {link(ROUND/'source-bars-import-midi-v3/chishui-04-p3-m1/actual-excerpt.mid','修正后的8音MIDI')} · {link(ROUND/'chord-owner-controls-v1/results.json','和弦首节点归属控制')}</p></section>
<section><h2>另一处末拍漏音的根因已定位，尚未改谱</h2><p>《借我》第5页原检测和模型实际已读出末尾Cb4/Eb4和弦。保持原导出逐字节树一致的插桩追踪显示：前一组同时发声的Cb4/Eb4，其中上音未标为chord，严格节奏整理将其小节相对起点从1推到2（小节开始按0计），后续依次挤移，末尾两音被推到相对起点4，超出4拍小节而被裁掉。当前候选仍保留这处问题，不能在已满小节末尾直接加两音。</p><p>该源符干有少数抗锯齿灰行，旧读取器要求几乎全路径低于120而拒绝。额外原图实验要求完整路径几乎全低于140、同时至少94%路径低于120，并保留实际端点、共同符干与完整字形墨迹检查，读取出该组源和弦；擦断符干、仅保留灰条均拒绝，旧黑色符干控制保持。4项实验通过，但尚未接入候选与全页节奏修复。仅放宽“共同解释数量”没有解决问题的失败假设也保留。</p><p>{link(ROUND/'jiewo-p5-alto-local-m6-source.png','原图该完整声部小节')} · {link(ROUND/'native-jiewo-p5-suppression-trace-v1.json','原导出精确回放与丢音链路')} · {link(ROUND/'faint-stem-controls-v2/results.json','细符干原图实验与反例')}</p></section>
<section><h2>完整范围仍未验收</h2><p>全量歌词及“来/米”、多段歌词/一字多音、跨页/压缩声部、四本完整总谱合并、其他音高与节奏，以及原自由华彩51/51与未知连音要求仍未完成。11项本轮主流程控制通过，28页重新排为39页；这些不能替代原谱逐音逐字验收。</p><p>{link(ROOT/'report-round80.html','上一轮证据与未决范围')} · {link(ROUND/'evaluation-summary-v2.json','机器摘要')}</p></section>
{''.join(cards)}</html>'''
file.write_text(text,encoding='utf-8');print(json.dumps(summary,ensure_ascii=False,indent=2))
