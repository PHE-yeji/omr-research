"""Reviewable28 page report; local controls never become whole-score accuracy."""
import html
import json
import os
from pathlib import Path
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1];ROUND=ROOT/'round79'
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
esc=lambda x:html.escape(str(x))
rel=lambda p:os.path.relpath(Path(p).resolve(),ROOT).replace('\\','/')
link=lambda p,t:f'<a href="{esc(rel(p))}">{esc(t)}</a>'
titles={'taohua':'三月桃花心中开','chishui':'四渡赤水出奇兵','yingshanhong':'映山红','jiewo':'借我 SATB'}
file=ROOT/'report-round79.html';assert not file.exists();assets=ROUND/'review-assets-v2';assets.mkdir(exist_ok=False)
pages=load(ROUND/'final-candidates-v2/results.json')['pages'];renders={(r['work'],r['page']):r for r in load(ROUND/'final-render-v2/results.json')['pages']}
false={1:'beam',2:'beam',3:'beam',4:'beam',5:'beam',6:'beam',9:'meter_digit',11:'beam',12:'beam',13:'beam',14:'beam',16:'meter_digit',17:'flag',21:'flag',22:'beam',23:'beam',25:'watermark_digit'}
recovered={8,10,18,19,20,24,31};reviews=[]
for i,r in enumerate(load(ROUND/'strong-source-review-v1/inventory.json'),1):
    reviews.append({'review_index':i,**r,'source_review':'confirmed_nonhead_'+false[i]if i in false else'source_supported_recovered_note'if i in recovered else'actual_note_ink_requires_further_pitch_voice_or_chord_ownership_review',
        'is_verified_missing_note':i in recovered})
(ROUND/'strong-source-review-v1/classification.json').write_text(json.dumps({'reviews':reviews,'clear_nonhead_reviews':17,'recovered_notes':7,'unresolved_actual_note_positions':7,'not_a_total_source_note_completeness_proof':True},indent=2))
cards=[];works=[]
for work,title in titles.items():
    selected=[p for p in pages if p['work']==work]
    works.append({'work':work,'title':title,'pages':len(selected),'new_source_notes':sum(p['source_note_insertions']for p in selected),'new_lyrics':sum(p['new_lyrics']for p in selected),'whole_score_perfect_support_verified':False})
    for p in selected:
        index=p['page'];folder=f'{work}/page-{index:02}'
        music=load(ROUND/'music-recovery-v1'/folder/'audit.json');lyric=load(ROUND/'final-candidates-v1'/folder/'audit.json');final=load(Path(p['candidate']).with_name('audit.json'))
        image=Image.open(ROOT/'round72/pages'/folder/'source.png').convert('RGB');draw=ImageDraw.Draw(image)
        for r in music['insertions']:
            h=r['proposal']['independent_head'];x,y=h['center'];u=r['proposal']['unit'];draw.rectangle((x-u,y-u,x+u,y+u),outline='#007a44',width=6)
        for r in lyric['additions']:
            b=r['source_box'];xx=[v[0]for v in b];yy=[v[1]for v in b];draw.rectangle((min(xx)-4,min(yy)-4,max(xx)+4,max(yy)+4),outline='#126aba',width=5)
        image.thumbnail((1400,2000));overlay=assets/f'{work}-{index:02}-source.png';image.save(overlay)
        rendered=renders[work,index];paths=' · '.join(link(f['path'],f'排版{n+1}')for n,f in enumerate(rendered['files']))
        cards.append(f'''<article id="{work}-{index}"><h2>{esc(title)} · 原第{index}页</h2><p>本轮恢复 {p['source_note_insertions']} 音；新增歌词 {p['new_lyrics']}；弧线重分类 {len(final['proposals'])} 处。整页正确性仍待验收。</p><p>{link(p['candidate'],'最新候选 MusicXML')} · {paths} · {link(ROUND/'music-recovery-v1'/folder/'audit.json','源音符依据')} · {link(ROUND/'beam-candidates-v1'/folder/'audit.json','实际符梁依据')} · {link(ROUND/'final-candidates-v1'/folder/'audit.json','源歌词依据')} · {link(Path(p['candidate']).with_name('audit.json'),'弧线及可逆记录')}</p><details><summary>原图与候选排版对照</summary><div class="compare"><figure><img src="{esc(rel(overlay))}" alt="原图本轮补音以绿色标记、补字以蓝色标记"><figcaption>原图：绿色框为新增音符，蓝色框为新增歌词。</figcaption></figure><figure><img src="{esc(rel(rendered['files'][0]['path']))}" alt="候选排版首页"><figcaption>候选重新排版首页；页数变化与导入成功均不能证明正确。</figcaption></figure></div></details></article>''')
table=''.join(f'<tr><td>{esc(w["title"])}</td><td>{w["pages"]}</td><td>{w["new_source_notes"]}</td><td>{w["new_lyrics"]}</td><td>未通过全谱验收</td></tr>'for w in works)
summary={'date':'2026-11-25','works':works,'pages_tested':28,'new_source_notes':7,'new_source_lyrics':1,'source_beam_node_edits':13,'source_tie_to_slur_repairs':1,'final_pitched_nodes':7179,'final_lyric_nodes':1210,
    'complete_voice_bars_verified':7,'source_events_verified':57,'pitched_events_verified':55,'actual_full_file_import_and_excerpt_midi_equal':True,'green_controls':26,
    'known45_lyric_edits':0,'expanded132_lyric_edits':1,'additional86_lyric_edits':0,'changed_vocal_bar_12_character_edits':0,
    'strong_source_review_nonheads':17,'strong_source_review_recovered_notes':7,'strong_source_review_other_note_positions':7,
    'prior_unowned_head_review_candidates':211,'newly_covered_source_heads':7,'remaining_unowned_head_review_candidates':204,'remaining_candidates_are_not_verified_omission_counts':True,
    'source_crops_and_detector_scales_are_correlated_views_not_calibrated_probability':True,'page_candidates_are_not_reconciled_complete_four_books':True,
    'whole_score_perfect_support_verified':False,'full_lyric_accuracy_verified':False,'all_original_requirements_met':False,'general_goal_complete':False,'report':str(file),'candidates':str(ROUND/'final-candidates-v2')}
(ROUND/'evaluation-summary-v2.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
report=f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>四份原谱28页：检测漏音、源符梁与真实播放 · 第79轮</title>
<style>body{{font:16px/1.65 system-ui,"Microsoft YaHei",sans-serif;max-width:1420px;margin:32px auto;padding:0 20px;color:#17202c;background:#f7f8fa}}h1{{line-height:1.3}}article,section{{background:white;padding:22px;margin:22px 0;border:1px solid #d8dee6;border-radius:8px}}a{{color:#135c9b;overflow-wrap:anywhere}}table{{border-collapse:collapse;width:100%;font-size:14px}}td,th{{border:1px solid #d8dee6;padding:8px;text-align:left;vertical-align:top;overflow-wrap:anywhere}}th{{background:#eef2f6}}details{{margin:14px 0}}summary{{cursor:pointer;font-weight:600}}.compare{{display:grid;grid-template-columns:1fr 1fr;gap:14px}}figure{{margin:0;min-width:0}}img{{width:100%;height:auto}}figcaption{{font-size:13px}}.status{{color:#9d3612;font-weight:600}}.scroll{{overflow:auto}}@media(max-width:700px){{body{{padding:0 10px;margin-top:18px}}article,section{{padding:12px}}.compare{{grid-template-columns:1fr}}table{{font-size:12px}}}}</style>
<h1>四份原谱28页：漏音恢复与真实播放验证</h1><p>2026-11-25 · 第79轮 · 原图、首轮预测、旧版和失败记录完整保留。</p>
<p class="status">四份谱尚未达到“音符、节奏、声部和歌词全部完美”的验收要求。当前仍是逐页实验候选，通用目标继续。</p>
<section><h2>本轮实际修正</h2><p>核对上一轮31个较强疑点：17处是符梁、符尾、拍号或水印，7处源证据充分而补回音符，另外7处实际音符位置仍有和弦、音高、临时变音、声部或归属问题。这个清单不是全部漏音数量。局部原图按10.6、14、18像素谱线间距重读，补获多个首轮未检出的十六分音符；这些视图共享模型/图像，置信分数不能当正确率。</p>
<p>相同恢复规则扫过全部28页，要求恰好等时值的内部forward空缺、唯一独立分割符头与token、实际符头/符干/符梁、测量谱线音高、原图谱号和调号上下文以及局部检测一致。仅补7音，不按预期曲名、音数或手抄参考填充。原有7172音的音高、时值、拍点与声部保持；现7179个有音高节点。源连续粗墨迹连接同时约束13处符梁节点修正。</p>
<div class="scroll"><table><tr><th>作品</th><th>原页数</th><th>恢复音符</th><th>补回歌词</th><th>整谱状态</th></tr>{table}</table></div>
<p>《四渡赤水》第6页补音同时让“乌江天险”的“江”获得唯一原图字形/音符归属。原1209个歌词节点全部保持，现1210个。该页及第7页“烟”的一字多音不重复补字。</p>
<p>{link(ROUND/'checkpoint-verification-v2.json','全28页独立逆转及输入核验')} · {link(ROUND/'evaluation-summary-v2.json','机器摘要')} · {link(ROUND/'strong-source-review-v1/classification.json','31处逐项分类')} · {link(ROOT/'report-round78.html','上一轮报告')}</p></section>
<section><h2>播放验证发现并修正了误延音</h2><p>第一遍真实MIDI对比失败：《四渡赤水》第1页低音D4、F4、D4，首轮漏掉中音F4后，把两端D4误作延音。仅补入F4仍导致MIDI合并两次D4发声。实际原图连续弧线、两端符头/符干和中间不同音高的连续声部共同约束，把这一对误延音改回三音连奏线。原失败MIDI与初版结果保留。</p>
<p>7个完整受影响的声部小节按原图重新手抄，包含57个事件（55个有音高音符、2个休止符）。最终XML、Music21整页导入的选定声部小节和真实候选片段MIDI均与独立源参考一致。参考在代码/首批结果封存后补录，但此前看过部分源图，均属于开发控制；不代表其他声部、全页、全部演奏表达或整谱正确率。播放器默认提前1 tick关音。</p>
<p>{link(ROUND/'complete-bar-import-midi-v2/results.json','7小节真实导入/MIDI结果')} · {link(ROUND/'complete-bar-source-reference-v1.json','独立原图小节参考')} · {link(ROUND/'changed-source-bars-v1/inventory.json','原图完整小节裁切')} · {link(ROUND/'complete-bar-import-midi-v1/chishui-01-p2-m13/actual-excerpt.mid','保留的错误延音MIDI')} · {link(ROUND/'complete-bar-import-midi-v2/chishui-01-p2-m13/actual-excerpt.mid','修正后的三音MIDI')}</p></section>
<section><h2>歌词与剩余验收范围</h2><p>原45字控制0错，132字扩大控制仍1错（《映山红》“来/米”），86字控制0错；本轮三个改变声乐小节共12字核对0错，和其他控制的重叠未另行统计，不能相加为整谱准确率。标点、多段歌词、声部身份、一字多音的完整延长范围和未进入现有OCR基线的源字仍未全面验收。</p>
<p>原211个独立分割符头待核对项中，本轮覆盖7个，仍204个；其中有明确误报，不能称204处漏音。跨页及压缩声部、四本完整总谱合并、原自由华彩51/51及未知连音要求仍未完成。本轮代码在三份谱复用同一证据规则；对任意新PDF的完整通用产品支持尚未建立。</p>
<p>{link(ROUND/'lyric-evaluation-v1.json','实际XML歌词评估')} · {link(ROUND/'beamed-controls-v2/results.json','补音及擦除/打断符干/重复归属控制')} · {link(ROUND/'beam-repair-controls-v2/results.json','符梁及擦除连接反例')} · {link(ROUND/'restored-slur-controls-v2/results.json','弧线与误延音反例')} · {link(ROUND/'recovered-lyric-controls-v2/results.json','补字与禁止复制衬字控制')}</p></section>
{''.join(cards)}</html>'''
file.write_text(report,encoding='utf-8');print(json.dumps({k:v for k,v in summary.items()if k!='works'},ensure_ascii=False,indent=2))
