"""Every supplied page, all source proposals and unresolved acceptance."""
import collections
import hashlib
import html
import json
import os
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np

ROOT=Path(__file__).resolve().parents[1];ROUND=ROOT/'round74'
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
esc=lambda s:html.escape(str(s))
def rel(p):return os.path.relpath(Path(p).resolve(),ROOT).replace('\\','/')
def link(p,t):return f'<a href="{esc(rel(p))}">{esc(t)}</a>'
def table(head,rows):return '<table><thead><tr>'+''.join(f'<th>{esc(s)}</th>'for s in head)+'</tr></thead><tbody>'+''.join('<tr>'+''.join(f'<td>{s}</td>'for s in r)+'</tr>'for r in rows)+'</tbody></table>'
def indexed(rows):return{(r['work'],r['page']):r for r in rows}

def overlay(case,pa,la,ca,target):
    im=Image.open(case/'source.png').convert('RGB');draw=ImageDraw.Draw(im)
    layout=load(case/'layout.json')
    for c in pa['plan']['changes']:draw.rectangle(layout['syms'][c['symbol_index']]['box'],outline='#c43b12',width=4)
    for p in la['plan']['proposals']:
        q=np.array(p['source_box']);draw.rectangle([float(q[:,0].min()),float(q[:,1].min()),float(q[:,0].max()),float(q[:,1].max())],outline='#0066ce',width=3)
        draw.line([(float(q[:,0].mean()),float(q[:,1].mean())),p['note']['head_center']],fill='#0066ce',width=2)
    own=load(ROOT/f'round73/source-provenance-v1/{case.parent.name}/{case.name}/provenance.json')['notes']
    for c in ca['changed_source_onsets']:
        box=own[c['note_ordinal_with_rests']]['proof']['source_box']
        draw.rectangle(box,outline='#007d50',width=5)
    im.thumbnail((1400,2000));im.save(target)

def main():
    assets=ROUND/'review-assets-v2';assets.mkdir(exist_ok=False)
    baseline=indexed(load(ROOT/'round73/copisteria-first-v1/results.json')['pages'])
    pp=indexed(load(ROUND/'source-pitch-candidates-v1/results.json')['pages'])
    ll=indexed(load(ROUND/'lyric-candidates-v1/results.json')['pages'])
    final=load(ROUND/'combined-candidates-v2/results.json')['pages']
    renders=indexed(load(ROUND/'final-render-v2/results.json')['pages'])
    controls=load(ROUND/'control-evaluation-v2/results.json')
    titles={'taohua':'三月桃花心中开','chishui':'四渡赤水出奇兵','yingshanhong':'映山红','jiewo':'借我 SATB'}
    cards=[];summary=[];page_records=[];reasons=collections.Counter()
    for work,title in titles.items():
        rows=[r for r in final if r['work']==work]
        summary.append({'work':work,'title':title,'pages':len(rows),
            'pitch_proposals':sum(pp[(work,r['page'])]['changed_pitch_events']for r in rows),
            'source_clock_bars':sum(r['accepted_bars']for r in rows),
            'changed_note_onsets':sum(r['changed_note_onsets']for r in rows),
            'synthetic_tail_changes':sum(r['synthetic_tail_changes']for r in rows),
            'candidate_lyrics':sum(ll[(work,r['page'])]['proposed_syllables']for r in rows),
            'lyric_review_items':sum(ll[(work,r['page'])]['review_items']for r in rows),
            'whole_score_perfect_support_verified':False})
        for row in rows:
            page=row['page'];key=(work,page)
            case=ROOT/f'round73/copisteria-first-v1/{work}/page-{page:02}'
            folder=ROUND/f'combined-candidates-v2/{work}/page-{page:02}'
            pitch=load(ROUND/f'source-pitch-candidates-v1/{work}/page-{page:02}/audit.json')
            lyric=load(ROUND/f'lyric-candidates-v1/{work}/page-{page:02}/audit.json')
            clock=load(folder/'audit.json');plan=load(folder/'plan.json')
            reasons.update(r['reason']for r in plan['review'])
            image=assets/f'{work}-{page:02}-source.png';overlay(case,pitch,lyric,clock,image)
            render=renders[key]['files'];preview=f'<img src="{esc(rel(render[0]["path"]))}" alt="候选重新排版第一页">'if render else'没有排版结果'
            scorelinks=' · '.join(link(p['path'],f'排版{i+1}')for i,p in enumerate(render))
            links=' · '.join([link(row['candidate'],'最终逐页候选 MusicXML'),link(case/'source.musicxml','原引擎首次预测'),link(folder/'plan.json','源图符杠计划'),link(folder/'audit.json','时钟导出审计'),link(ROUND/f'source-pitch-candidates-v1/{work}/page-{page:02}/audit.json','音位与局部谱号依据'),link(ROUND/f'lyric-candidates-v1/{work}/page-{page:02}/audit.json','歌词关联依据')])
            record={'work':work,'page':page,'pitch_proposals':pp[key]['changed_pitch_events'],
                'clock_bars':row['accepted_bars'],'changed_onsets':row['changed_note_onsets'],
                'synthetic_tail_changes':row['synthetic_tail_changes'],
                'candidate_lyrics':ll[key]['proposed_syllables'],'lyric_reviews':ll[key]['review_items'],
                'whole_score_perfect_support_verified':False}
            page_records.append(record)
            cells=table(['原导出声部/小节数','音位提议','起点调整','导出尾部休止调整','歌词候选字','歌词待核项'],[[esc(baseline[key]['structure']['part_measure_counts']),str(record['pitch_proposals']),str(record['changed_onsets']),str(record['synthetic_tail_changes']),str(record['candidate_lyrics']),str(record['lyric_reviews'])]])
            changes=table(['原音符序号（含休止）','原起点','新起点'],[[str(c['note_ordinal_with_rests']),esc(c['old_onset']),esc(c['new_onset'])]for c in clock['changed_source_onsets']])if clock['changed_source_onsets']else'<p>本页没有节奏起点修改。</p>'
            tail=esc(clock['synthetic_tail_changes'])
            review=esc(dict(collections.Counter(r['reason']for r in plan['review'])))
            cards.append(f'<article id="{work}-{page}"><h3>{title} · 第{page}页</h3><p>{links}</p>{cells}<details><summary>原图与重新排版</summary><p>橙框：音位提议；绿框：源图支持的起点调整；蓝框/蓝线：歌词候选。全量排版：{scorelinks}</p><div class="compare"><figure><img src="{esc(rel(image))}" alt="原图和候选关联"><figcaption>原图，水印保留</figcaption></figure><figure>{preview}<figcaption>候选重新排版，不能作为正确性证明</figcaption></figure></div></details><details><summary>本页时钟修改与未决条件</summary>{changes}<p>尾部导出休止调整：{tail}</p><p>未决条件：{review}</p></details><p class="fail">本页全部音符、节奏、声部身份、中文歌词及一字多音：尚未完成验收。</p></article>')
    worktable=table(['作品','页数','音位提议','起点调整','歌词候选字','歌词待核项','完整验收'],[[esc(s['title']),str(s['pages']),str(s['pitch_proposals']),str(s['changed_note_onsets']),str(s['candidate_lyrics']),str(s['lyric_review_items']),'未通过']for s in summary])
    comptable=table(['两小节钢琴对照','音高/起点/时值/源谱表','仅音高/起点/时值'],[[esc(r['engine']),f'{r["exact_pitch_clock_and_source_staff_matches"]}/16',f'{r["pitch_and_clock_matches_ignoring_staff_layout"]}/16']for r in controls['complete_two_bar_piano_comparison']])
    target=ROOT/'report-round74.html'
    body=f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>四份合唱谱：跨谱表源图时钟 · Round74</title><style>body{{font:16px/1.65 "Microsoft YaHei",sans-serif;max-width:1260px;margin:32px auto;padding:0 20px;color:#202329;background:#fafafa}}h1{{font-size:28px}}h2{{margin-top:40px}}a{{color:#095baf}}table{{width:100%;border-collapse:collapse;font-size:14px;margin:16px 0}}td,th{{border:1px solid #ccc;padding:9px;text-align:left;overflow-wrap:anywhere}}th{{background:#eee}}.fail{{color:#a22920}}article{{border-top:2px solid #ccc;padding:12px 0;margin-top:34px}}summary{{cursor:pointer;font-weight:600;margin:10px 0}}.compare{{display:grid;grid-template-columns:1fr 1fr;gap:12px}}figure{{margin:0;min-width:0}}img{{width:100%;height:auto}}@media(max-width:850px){{.compare{{grid-template-columns:1fr}}table{{display:block;overflow:auto}}}}</style>
<h1>四份谱28页：跨谱表节奏与谱号读取修正</h1><p>2026-11-25 · 原PDF、原图、首轮预测、失败实验均保留，全部处理在本地完成。</p><p class="fail"><strong>完整的“四份全部完美支持”仍未达到。</strong>本轮解决了可复现的接点、局部谱号遮罩与跨谱表起点问题，但229个音位提议并未全部人工核对，歌词错误和跨页/压缩声部身份仍未解决。</p>{worktable}
<h2>本轮实质改变</h2><ul><li>原符杠图曾将一个偏移的端点当作整条符干的固定x，完整接点校验因此失败。改为逐列读取实际符干，并要求唯一接点及完整墨迹路径。保留擦除符干/符杠的失败反例。</li><li>一组符杠跨越小节线并在上下谱表间交替。对完整普通符杠流按原图的音符次序建立时钟，在《借我》第4页6个小节提出12处起点调整；其余27页无时钟改动。</li><li>7个不打印、没有源符号归属的尾部休止随之重排，其中1个被真实音符占满后删除。所有印刷休止、已有音符值、音高、歌词、连线与其他标记保留。</li><li>源谱线的小幅漂移曾让谱号遮罩残留墨迹，导致完整高音谱号被误拒绝。用两个观察窗口实测五条长谱线后，原有字形完整性、IoU与类别间隔门槛保持。音位提议从135增至229；增加的提议不能当作增加了94个已人工确认的正确音符。</li><li>新增可见连音数字的反例。普通规则首版会误用，v2按通用数字字形检查符杠两侧并否决普通时钟，不根据音符个数猜比例。首版失败实验仍保留。</li></ul>
<h2>选定完整片段的实际核对</h2>{comptable}<p>上表覆盖《借我》第4页首系统两个完整钢琴小节的全部16个印刷音符。homr的音高/时序16/16，一音被写到了另一谱表，所以按源谱表归属为15/16；这不意味着它的音高或演奏节奏在该处有错。本轮合并候选16/16，Music21独立重新导入后全部字段一致。</p><p>之前的17音完整低音谱表控制现为17/17；四首各一条声乐谱表共70个事件继续完全匹配。控制范围互有重叠，不能相加为全谱准确率，也不是盲测。</p><p>{link(ROUND/'control-evaluation-v2/results.json','逐项源图与独立导入结果')} · {link(ROUND/'piano-two-bar-reference-v1.json','16音源图手抄参考')} · {link(ROUND/'piano-midi-v2/results.json','实际MIDI与独立参考MIDI对照')} · {link(ROUND/'piano-midi-v2/preview.svg','两小节预览')} · {link(ROUND/'piano-midi-v2/playback.mid','两小节MIDI')}</p><p>实际MIDI的16个音高、起点、结束时刻与独立手抄参考的同引擎MIDI一致。Verovio默认提前1tick关闭音符；直接拿音符关闭时刻与纸面时值比较的首版检查失败，原始结果保留。这里没有把自由华彩改成固定时长。</p>
<h2>验收边界</h2><ul><li>全部28页均复跑本轮源图处理并生成候选、格式核验与排版。模型预测复用已封存的首轮结果，不是新谱盲测，也没有修改旧292项代码/模型/字体输入。</li><li>节奏层只接受当前支持的完整普通符杠流，检查已导出拍号与原图小节线的一致性。没有证明所有未识别连音数字、未标注连音、自由华彩或拍号变化都已覆盖。</li><li>完整的中文歌词错字/漏字、一字多音、跨行续接仍未解决。1051个节点只是候选关联，不是正确字数。</li><li>念白与男高音开头、隐藏声部及压缩合唱谱表、跨页角色仍需源图验证。仅检测出多个part不代表身份正确。</li><li>全部音符、临时变音、装饰音、连线和实际播放仍缺少完整真值；本轮片段通过不证明全谱全对。</li></ul>
<p>{link(ROUND/'contacts-controls-v1/results.json','符干/符杠3项源图控制')} · {link(ROUND/'clock-proof-guards-v1/results.json','缺失/歧义/伪造计划4项保护')} · {link(ROUND/'actual-clef-controls-v1/results.json','源谱号5项控制')} · {link(ROUND/'printed-tuplet-controls-v2/results.json','可见连音数字否决')} · {link(ROOT/'report-round73-v2.html','上一轮完整对照')}</p>
<h2>全部28页证据</h2><nav>{' · '.join(f'<a href="#{w}-1">{t}</a>'for w,t in titles.items())}</nav>{''.join(cards)}</html>'''
    assert not target.exists();target.write_text(body,encoding='utf-8')
    record={'round':74,'date':'2026-11-25','pages_expected':28,'pages_completed':len(final),
        'works':summary,'pages':page_records,'pitch_proposals':sum(s['pitch_proposals']for s in summary),
        'changed_source_onsets':sum(s['changed_note_onsets']for s in summary),
        'source_clock_bars':sum(s['source_clock_bars']for s in summary),
        'synthetic_tail_changes':sum(s['synthetic_tail_changes']for s in summary),
        'candidate_lyrics':sum(s['candidate_lyrics']for s in summary),
        'clock_review_reasons':dict(reasons),'selected_two_piano_bars_exact':16,
        'selected_bass_system_exact':17,'selected_vocal_control_events_exact':70,
        'controls_overlap_not_an_overall_accuracy_denominator':True,
        'whole_score_perfect_support_verified':False,'full_lyric_accuracy_verified':False,
        'all_original_requirements_met':False,'general_goal_complete':False,'report':str(target.resolve())}
    (ROUND/'evaluation-summary-v2.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in record.items()if k not in ['pages','clock_review_reasons']},ensure_ascii=False,indent=2))

if __name__=='__main__':main()
