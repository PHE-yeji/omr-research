"""Full28 review for polyphonic text order and one actual source note recovery."""
import html
import json
import os
from pathlib import Path
from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parents[1];ROUND=ROOT/'round78'
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
esc=lambda s:html.escape(str(s))
rel=lambda p:os.path.relpath(Path(p).resolve(),ROOT).replace('\\','/')
link=lambda p,t:f'<a href="{esc(rel(p))}">{esc(t)}</a>'

def main():
    file=ROOT/'report-round78.html';assert not file.exists()
    assets=ROUND/'review-assets-v4';assets.mkdir(exist_ok=False)
    pages=load(ROUND/'final-candidates-v4/results.json')['pages'];evaluation=load(ROUND/'lyric-evaluation-v4.json')
    coverage=load(ROUND/'source-head-coverage-v2/results.json');heads={(r['work'],r['page']):r for r in coverage['pages']}
    renders={(r['work'],r['page']):r for r in load(ROUND/'final-render-v4/results.json')['pages']}
    titles={'taohua':'三月桃花心中开','chishui':'四渡赤水出奇兵','yingshanhong':'映山红','jiewo':'借我 SATB'}
    works=[];cards=[]
    for work,title in titles.items():
        selected=[p for p in pages if p['work']==work]
        works.append({'work':work,'title':title,'pages':len(selected),'new_source_notes':sum(p['source_note_insertions']for p in selected),
            'new_lyric_candidates':sum(p['new_lyric_candidates']for p in selected),
            'unowned_head_review_candidates':sum(heads[work,p['page']]['unowned_review_candidates']for p in selected),
            'strong_filled_head_stem_reviews':sum(heads[work,p['page']]['strong_filled_head_and_stem_reviews']for p in selected),
            'whole_score_perfect_support_verified':False})
        for page in selected:
            index=page['page'];folder=f'{work}/page-{index:02}'
            a=load(ROUND/'final-candidates-v1'/folder/'audit.json');b=load(ROUND/'final-candidates-v3'/folder/'audit.json')
            added=a['additions']+b['additions'];music=load(ROUND/'music-recovery-v1'/folder/'audit.json')
            final=load(Path(page['candidate']).with_name('audit.json'));head=heads[work,index]
            image=Image.open(ROOT/'round72/pages'/folder/'source.png').convert('RGB');draw=ImageDraw.Draw(image)
            for r in added:
                q=r['source_box'];xx=[p[0]for p in q];yy=[p[1]for p in q]
                draw.rectangle((min(xx)-3,min(yy)-4,max(xx)+3,max(yy)+4),outline='#006cc4',width=4)
            for r in music['insertions']:
                q=r['proposal']['independent_head'];x,y=q['center'];w,h=q['size']
                draw.rectangle((x-w,y-h,x+w,y+h),outline='#007c40',width=6)
            head_audit=load(head['audit'])
            for r in head_audit['unowned_head_review_candidates']:
                if not r['strong_filled_head_and_stem_candidate']:continue
                x,y=r['source_head']['center'];w,h=r['source_head']['size']
                draw.rectangle((x-w,y-h,x+w,y+h),outline='#cc6810',width=3)
            image.thumbnail((1400,2000));overlay=assets/f'{work}-{index:02}-source.png';image.save(overlay)
            rendered=renders[work,index];layout_links=' · '.join(link(f['path'],f'排版{n+1}')for n,f in enumerate(rendered['files']))
            newrows=''.join(f'<tr><td>{esc(r["text"])}</td><td>{r["new_note_ordinal"]}</td><td>{r["source_row_id"]}</td><td>{"已恢复的实际源音符" if r.get("source_recovery_proof") else "保留原音符／实际拍点顺序"}</td></tr>'for r in added)
            corrected=''.join(f'<li>{esc(r["old_text"])} → {esc(r["new_text"])}；同一原始标点的来源归属修正。</li>'for r in final['lyric_text_corrections'])
            cards.append(f'''<article id="{work}-{index}"><h2>{esc(title)} · 原第{index}页</h2>
<p>恢复实际音符 {len(music['insertions'])} 个；新增歌词候选 {len(added)} 个。{head['unowned_review_candidates']} 个符头候选待核对，其中 {head['strong_filled_head_and_stem_reviews']} 个有实心字形与符干证据，均不等于已验证漏音。{link(page['candidate'],'最终MusicXML')} · {layout_links}</p>
<details><summary>原图标注与候选排版</summary><div class="compare"><figure><img src="{esc(rel(overlay))}"><figcaption>绿框：恢复的原图音符；蓝框：新增歌词；橙框：较强符头候选待复核。原水印保留。</figcaption></figure><figure><img src="{esc(rel(rendered['files'][0]['path']))}"><figcaption>候选重新排版；能显示不等于识别正确，其余页见链接。</figcaption></figure></div></details>
<details><summary>新增歌词、来源与待核对清单</summary><table><tr><th>文本</th><th>最终音符序号</th><th>原行ID</th><th>归属</th></tr>{newrows}</table><ul>{corrected}</ul><p>{link(ROUND/'music-recovery-v1'/folder/'audit.json','实际音符恢复与逆转证据')} · {link(ROUND/'final-candidates-v1'/folder/'audit.json','多声部歌词第一阶段')} · {link(ROUND/'final-candidates-v3'/folder/'audit.json','实际字体基线第二阶段')} · {link(Path(page['candidate']).with_name('audit.json'),'标点归属修正')} · {link(head['audit'],'独立符头覆盖诊断')}</p></details></article>''')
    worktable=''.join(f'<tr><td>{esc(w["title"])}</td><td>{w["pages"]}</td><td>{w["new_source_notes"]}</td><td>{w["new_lyric_candidates"]}</td><td>{w["unowned_head_review_candidates"]}</td><td>{w["strong_filled_head_stem_reviews"]}</td></tr>'for w in works)
    def table(data):
        rr=''.join(f'<tr><td>{esc(titles[r["work"]])} p{r["page"]} r{r["source_row_id"]}</td><td>{esc(r["text"]) if r["text"] else "（非歌词）"}</td><td>{esc(r["new_actual_export"]) if r["new_actual_export"] else "（无歌词）"}</td><td>{r["new_edits"]}</td></tr>'for r in data['rows'])
        return f'<div class="scroll"><table><tr><th>源页/行</th><th>原图转录</th><th>实际MusicXML歌词</th><th>汉字编辑差错</th></tr>{rr}</table></div>'
    summary={'date':'2026-11-25','works':works,'pages_tested':28,'new_actual_source_notes':1,
        'all_previous_7171_pitched_note_nodes_and_event_times_preserved':True,'final_pitched_note_nodes':7172,
        'old_lyric_nodes_retained':1190,'new_lyric_candidates':19,'final_lyric_nodes':1209,
        'source_punctuation_owner_corrections':1,'known45_lyric_edits':0,'expanded132_lyric_edits':1,
        'additional86_old_edits':8,'additional86_new_edits':0,'additional_exact_baselines':15,
        'source_recovered_bass_bar_notes_exact':4,'actual_music21_and_reference_midi_equal':True,
        'independent_segmented_heads':6635,'native_head_geometric_coverage':6423,'new_source_note_head_coverage':1,
        'unowned_head_review_candidates':211,'strong_filled_head_and_stem_reviews':31,
        'review_candidates_are_not_verified_missing_notes':True,'full_source_completeness_verified':False,
        'whole_score_perfect_support_verified':False,'full_lyric_accuracy_verified':False,
        'all_original_requirements_met':False,'general_goal_complete':False,
        'report':str(file),'candidates':str(ROUND/'final-candidates-v4')}
    (ROUND/'evaluation-summary-v4.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    report=f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>四份原谱28页：多声部歌词顺序与实际漏音恢复 · 第78轮</title>
<style>body{{font:16px/1.65 system-ui,"Microsoft YaHei",sans-serif;max-width:1420px;margin:32px auto;padding:0 20px;color:#17202c;background:#f7f8fa}}h1{{line-height:1.3}}article,section{{background:white;padding:22px;margin:22px 0;border:1px solid #d8dee6;border-radius:8px}}a{{color:#135c9b;overflow-wrap:anywhere}}table{{border-collapse:collapse;width:100%;font-size:14px}}td,th{{border:1px solid #d8dee6;padding:8px;text-align:left;vertical-align:top;overflow-wrap:anywhere}}th{{background:#eef2f6}}.scroll{{overflow:auto}}details{{margin:14px 0}}summary{{cursor:pointer;font-weight:600}}.compare{{display:grid;grid-template-columns:1fr 1fr;gap:14px}}figure{{margin:0;min-width:0}}img{{width:100%;height:auto}}figcaption{{font-size:13px}}.status{{color:#9d3612;font-weight:600}}@media(max-width:700px){{body{{padding:0 10px;margin-top:18px}}article,section{{padding:12px}}.compare{{grid-template-columns:1fr}}table{{font-size:12px}}}}</style>
<h1>四份原谱28页：多声部歌词与实际漏音</h1><p>2026-11-25 · 第78轮 · 原图、首轮输出、旧冻结输入及失败控制完整保留。</p>
<p class="status">四份谱整体仍未通过音符、节奏、声部、歌词和延长范围全部正确的验收。</p>
<section><h2>从歌词漏字追到实际漏音</h2><p>《借我》第6页部分“啊”已经被正确读出，但匹配器按XML音符序号判断顺序。多声部的序列化先写第3拍、后写另一个声部的第2拍，旧规则误判顺序冲突。新规则按当前实际小节/起点核对源图字序；两个同时发声或拍点反向的音仍被否决，不改变任何原有声部ID或音符时序。</p>
<p>同页首个低音“啦”对应的原谱C♭3四分音符确实没有被原引擎导出。独立分割符头和识别token、实际实心字形、无符尾符干、局部低音谱号与五条测量谱线音高、调号/前音变音上下文，以及恰好1拍的内部forward调度空缺共同支持恢复。28页相同规则只新增这一音。擦除符头、打断符干或让源符头归属重复时均不恢复。</p>
<p>新增原图音符1个，原7171个有音高节点及它们的实际起点/时值保持，共7172个；对应的forward空缺被等时值音符替换，旧版与可逆证据保留。源图虚线连奏标记等表达完整性并未随之宣称解决，也不改变原自由华彩的未决要求。</p>
<div class="scroll"><table><tr><th>作品</th><th>原页数</th><th>恢复实际源音符</th><th>新增歌词候选</th><th>待核对符头</th><th>较强字形+符干</th></tr>{worktable}</table></div>
<p>{link(ROUND/'checkpoint-verification-v4.json','全28页核验')} · {link(ROUND/'evaluation-summary-v4.json','机器摘要')} · {link(ROUND/'HANDOFF.json','后续工作')} · {link(ROOT/'report-round77.html','上一轮报告')}</p></section>
<section><h2>原图整小节与真实导入/播放</h2><p>所选低音完整小节4个印刷音符为C♭3、C♭3、D♭3、E♭3，均四分音符，分别从0、1、2、3拍开始。最终XML、Music21整页重新导入均4/4一致。实际候选小节MIDI与按原图独立手抄的参考小节MIDI完全一致；播放器默认提前1 tick关音，该一致性不能宣称所有字面演奏时长、原谱虚线表达或全谱播放均已正确。</p>
<p>{link(ROUND/'recovered-bass-import-midi-v4/results.json','实际整页导入/片段MIDI核验')} · {link(ROUND/'recovered-bass-import-midi-v4/candidate-excerpt.musicxml','实际候选小节')} · {link(ROUND/'recovered-bass-import-midi-v4/candidate-excerpt.mid','候选MIDI')} · {link(ROUND/'recovered-bass-import-midi-v4/independent-source-excerpt.mid','独立原图参考MIDI')} · {link(ROUND/'jiewo-p6-r3-context.png','原谱上下文')}</p></section>
<section><h2>歌词与实际字体基线</h2><p>121条基线可从实际正文字形推导字体高度。两种源裁切边界、保留字形的纯白字距收紧及必要的实际单字裁切识别，为“一”与“哪”提供补充证据。所有视图来自同一原图、部分共享模型，具有相关性，分数不是校准正确率。跨模型/字形冲突不复制参考改字。相同“一”墨迹被重复识别成横线的2个派生候选不再重复附加；1处错挂在“人”后的句号按同一个原始OCR记号来源移到已恢复的“哪。”，旧结果保留。</p>
<p>本轮共新增19个歌词候选，原1190个歌词节点保留，合计1209个；1处既有标点文本得到来源约束修正。新增候选不是正确字数，全部中文、角色、多段歌词与一字多音范围仍未验收。</p></section>
<section><h2>45字控制保持0错</h2>{table(evaluation['known45'])}</section>
<section><h2>原132字控制仍有1处差错</h2><p>13/14行汉字一致；《映山红》源退化字“来/米”冲突仍未自动覆盖。263字只是用于开发的已转录局部，不能当作整谱/盲测基准。</p>{table(evaluation['expanded132'])}</section>
<section><h2>上一轮新增86字控制：8处差错降至0</h2><p>这15条已用于本轮修正，现属于开发控制。12条正向歌词全部汉字一致，另外3条谱面/速度/水印基线导出为空。参考排除标点；全谱歌词、旋律/节奏、声部身份与歌词延长范围仍未完全核对。</p>{table(evaluation['additional'])}
<p>{link(ROUND/'lyric-evaluation-v4.json','实际最终MusicXML歌词评估')} · {link(ROOT/'round77/additional-lyric-reference-v1.json','86字源参考及范围')} · {link(ROOT/'round77/frozen-before-next-source-transcription-v1.json','初次转录前封存')}</p></section>
<section><h2>全28页独立符头覆盖诊断</h2><p>独立分割提供6635个符头假设，6423个在原输出音符附近，1个由本轮恢复覆盖；其余211个需要进一步核对，其中31个兼有较强实心字形/符干证据。这些不是211处已证实漏音，也不是整体准确率分母。分割误报、共享检测、装饰音、位置偏差与原图未被分割出的真音符均可能存在；匹配近邻也不证明音高、节奏或声部正确。该清单用于后续系统排查，而非完成证明。</p>
<p>{link(ROUND/'source-head-coverage-v2/results.json','全页诊断汇总')} · {link(ROUND/'polyphonic-order-controls-v1/results.json','XML顺序与实际拍点反例')} · {link(ROUND/'missing-quarter-controls-v1/results.json','漏音与擦除/符干/重复归属反例')} · {link(ROUND/'quarter-export-controls-v2/results.json','恢复导出与可逆性')} · {link(ROUND/'tight-band-controls-v2/results.json','字体基线补证')} · {link(ROUND/'shared-dash-controls-v1/results.json','同字形横线去重')} · {link(ROUND/'punctuation-owner-controls-v1/results.json','实际标点来源')}</p>
<p>28页最终候选可导入并重新排为39页；这只证明文件可用。跨页与压缩声部、全部源音符/节奏/汉字/多段歌词/一字多音、原自由华彩与未知连音要求仍未完成，通用目标保持进行中。</p></section>
{''.join(cards)}</html>'''
    file.write_text(report,encoding='utf-8');print(json.dumps({k:v for k,v in summary.items()if k!='works'},ensure_ascii=False,indent=2))

if __name__=='__main__':main()
