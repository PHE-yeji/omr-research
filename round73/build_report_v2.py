"""28-page alternate-reader report, source outliers and explicit failed gates."""
import collections
import hashlib
import html
import json
import os
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
ROUND=ROOT/'round73'
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
esc=lambda s:html.escape(str(s))
def rel(p):return os.path.relpath(Path(p).resolve(),ROOT).replace('\\','/')
def link(p,t):return f'<a href="{esc(rel(p))}">{esc(t)}</a>'
def table(headers,rows):return '<table><thead><tr>'+''.join(f'<th>{esc(h)}</th>'for h in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join(f'<td>{v}</td>'for v in row)+'</tr>'for row in rows)+'</tbody></table>'
def overlay(case,pitch,lyric,target):
    im=Image.open(case/'source.png').convert('RGB');draw=ImageDraw.Draw(im)
    layout=load(case/'layout.json')
    for change in pitch['plan']['changes']:
        s=layout['syms'][change['symbol_index']]
        draw.rectangle(s['box'],outline='#c43b12',width=4)
    for p in lyric['plan']['proposals']:
        q=np.array(p['source_box']);draw.rectangle([float(q[:,0].min()),float(q[:,1].min()),float(q[:,0].max()),float(q[:,1].max())],outline='#0065cc',width=3)
        x,y=p['note']['head_center'];draw.line([(float(q[:,0].mean()),float(q[:,1].mean())),(x,y)],fill='#0065cc',width=2)
    im.thumbnail((1400,2000));im.save(target)

def main():
    assets=ROUND/'review-assets-v2';assets.mkdir(exist_ok=False)
    first=load(ROUND/'copisteria-first-v1/results.json')['pages']
    pitch=load(ROUND/'source-pitch-candidates-v2/results.json')['pages']
    lyrics=load(ROUND/'copisteria-lyric-candidates-v2/results.json')['pages']
    rendered=load(ROUND/'lyric-render-v2/results.json')['pages']
    index=lambda rows:{(r['work'],r['page']):r for r in rows}
    ff,pp,ll,rr=map(index,[first,pitch,lyrics,rendered])
    titles={'taohua':'三月桃花心中开','chishui':'四渡赤水出奇兵','yingshanhong':'映山红','jiewo':'借我 SATB'}
    works=[];cards=[]
    for work,title in titles.items():
        rows=[r for r in first if r['work']==work]
        works.append({'work':work,'title':title,'pages':len(rows),
            'completed':sum(r['completed']for r in rows),
            'first_schema_valid':sum(r['xsd_valid']for r in rows),
            'source_pitch_proposals':sum(pp[(work,r['page'])]['changed_pitch_events']for r in rows),
            'proposed_lyrics':sum(ll[(work,r['page'])]['proposed_syllables']for r in rows),
            'review_items':sum(ll[(work,r['page'])]['review_items']for r in rows),
            'whole_score_perfect_support_verified':False})
        for r in rows:
            page=r['page'];key=(work,page)
            case=Path(r['candidate']).parent
            pa=load(ROUND/f'source-pitch-candidates-v2/{work}/page-{page:02}/audit.json')
            la=load(ROUND/f'copisteria-lyric-candidates-v2/{work}/page-{page:02}/audit.json')
            lay=load(case/'layout.json');im=assets/f'{work}-{page:02}-binding.png'
            overlay(case,pa,la,im)
            counts=[len(s['staves'])for s in lay['systems']]
            bars=[1+max((max(v)for v in s['columns']if v),default=-1)for s in lay['systems']]
            paths=' · '.join([link(case/'source.musicxml','首轮 MusicXML'),link(pp[key]['candidate'],'原图音位修正候选'),link(ll[key]['candidate'],'歌词候选 MusicXML'),link(case/'source.reading.json','模型原预测'),link(case/'layout.json','原始布局'),link(ROUND/f'source-pitch-candidates-v2/{work}/page-{page:02}/audit.json','音位依据'),link(ROUND/f'copisteria-lyric-candidates-v2/{work}/page-{page:02}/audit.json','歌词关联依据')])
            info=table(['原导出声部','逐声部小节数','各系统谱表数','各系统小节列','音位提议','歌词候选字','待复核项'],[[str(r['structure']['parts']),esc(r['structure']['part_measure_counts']),esc(counts),esc(bars),str(pp[key]['changed_pitch_events']),str(ll[key]['proposed_syllables']),str(ll[key]['review_items'])]])
            options=rr[key]['files'];scorelinks=' · '.join(link(x['path'],f'排版{i+1}')for i,x in enumerate(options))
            preview=f'<img src="{esc(rel(options[0]["path"]))}" alt="候选重新排版第一页">'if options else '排版失败'
            source_rows=load(ROOT/f'round72/lyric-rows-v4/{work}/page-{page:02}/rows.json')['rows']
            rows_html='<ol>'+''.join(f'<li>物理谱表 {x["staff_index"]}：{esc(x["text"] or "[空结果]")} · {link(x["crop"],"原图裁切")}</li>'for x in source_rows)+'</ol>'
            diffs=table(['原输出事件序号（含休止）','实际改变字段'],[[str(x['event_index_with_rests']),esc(x['changes'])]for x in pa['actual_event_changes']])if pa['actual_event_changes']else'<p>本页未提出音位修改。</p>'
            reasons=collections.Counter(x['reason']for x in la['plan']['review'])
            cards.append(f'<article id="{work}-{page}"><h3>{title} · 第{page}页</h3><p>{paths}</p>{info}<p>原图音位提议由局部谱号、独立符头和实测谱线共同支持；135处中仅选定样例经人工音高核对，不等于135处均已人工验收。所有原有时值、起点、声部及音符数量保留。新版同时逐节点保留连奏线、延音线、力度和全部非音高记谱；旧版两页发生未证明的连线重解释，已作为失败实验保留。</p><details><summary>原图与候选排版</summary><p>橙框：音位修正提议；蓝框/蓝线：候选歌词字与实际导出符头。全量排版：{scorelinks}</p><div class="compare"><figure><img src="{esc(rel(im))}" alt="原图与候选关联"><figcaption>原图，水印保留</figcaption></figure><figure>{preview}<figcaption>候选重新排版；不代表识别正确</figcaption></figure></div></details><details><summary>本页音位改变</summary>{diffs}</details><details><summary>逐行 OCR（仍有错漏）</summary>{rows_html}</details><p>候选歌词待复核原因：{esc(dict(reasons))}</p><p class="fail">全页音符、节奏、声部身份、歌词及一字多音：未验收。</p></article>')
    works_table=table(['作品','页数','首轮格式有效','源图音位提议','候选歌词字','待复核项','完美支持'],[[esc(w['title']),str(w['pages']),f'{w["first_schema_valid"]}/{w["pages"]}',str(w['source_pitch_proposals']),str(w['proposed_lyrics']),str(w['review_items']),'未达到']for w in works])
    lane=load(ROUND/'music-lane-evaluation-v3/results.json')['controls']
    bass=load(ROUND/'bass-lane-evaluation-v3/results.json')['controls']
    music_table=table(['独立原图核对片段','homr','copisteria首轮','音位修正后'],[[esc(titles[w])+'：完整声乐谱表一行',*[f'{next(r for r in lane if r["work"]==w and r["engine"]==engine)["strict_ordered_matches"]}/{next(r for r in lane if r["work"]==w and r["engine"]==engine)["expected"]}'for engine in ['homr','copisteria-first-v1','source-pitch-candidates-v2']]]for w in titles]+[['借我：第4页首系统低音谱表17个印刷音符',*[f'{next(r for r in bass if r["engine"]==engine)["strict_ordered_matches"]}/17'for engine in ['homr','copisteria-first-v1','source-pitch-candidates-v2']]]])
    report=f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>四份合唱谱：总谱替代引擎与原图音位核对 · Round73</title><style>body{{font:16px/1.65 "Microsoft YaHei",sans-serif;max-width:1260px;margin:32px auto;padding:0 20px;color:#202329;background:#fafafa}}h1{{font-size:28px}}h2{{margin-top:40px}}a{{color:#095baf}}table{{width:100%;border-collapse:collapse;font-size:14px;margin:16px 0}}td,th{{padding:9px;border:1px solid #ccc;text-align:left;overflow-wrap:anywhere}}th{{background:#eee}}.fail{{color:#a22920}}article{{border-top:2px solid #ccc;padding:12px 0;margin-top:34px}}summary{{cursor:pointer;font-weight:600;margin:10px 0}}.compare{{display:grid;grid-template-columns:1fr 1fr;gap:12px}}figure{{margin:0;min-width:0}}img{{width:100%;height:auto}}li{{overflow-wrap:anywhere}}@media(max-width:850px){{.compare{{grid-template-columns:1fr}}table{{display:block;overflow:auto}}}}</style>
<h1>四份合唱谱：28页补测与源图修正</h1><p>2026-11-25 · 所有谱页本地处理，原PDF、水印和首轮输出保留。</p><p class="fail"><strong>仍未实现四份谱全部完美支持。</strong>本轮验证 copisteria 的多声部布局，并加入原图支持的异常谱位修正及歌词候选。不能因28页格式有效、135处提议或1051个候选字而认定音符/节奏/歌词全对。</p>{works_table}
<h2>实际改善与适用范围</h2><ul><li>补跑当前上游 copisteria 全部28页，首轮26页格式有效。独立数据证明每个实际导出的有音高音符都能精确回放到原符号；原输出一字节不改地封存。</li><li>《四渡赤水》第2、4、7页保留三个并行part，系统谱表数与小节列数9项源图控制通过；隐藏与压缩合唱声部的音乐身份仍未证明。</li><li>《借我》部分符头被模型预测到极端谱位。局部实物谱号、独立符头、五条长谱线一致时提出修正：共135个事件，其他作品零提议。5个人工核对音高与原图一致；源码没有读取参考音高。28页的事件数量、起点、时值、谱表和声部保留。</li><li>在局部谱号被擦除、符头被擦除、符头归属重复或缺失的反例中拒绝猜测。音位控制与证据反例均保留。</li><li>歌词用实际导出的原符头框对齐，保留两段verse；共1051个候选歌词节点和211项待复核。与上一轮相比候选增加不等于正确字增加；仍使用有已知错字的OCR文本。</li></ul>
<h2>独立片段核对</h2>{music_table}<p>评分同时检查音高、临时变音、起点、时值、装饰音及小节位置，按原序完整匹配。四条声乐谱表合计70个事件均匹配；这是开发样例，未覆盖全部伴奏、连线、歌词或全谱。17音低音谱表仍有2处起点错误，证明不能整体替换homr并假定改善。</p><p>手工抄录时曾有符杠计数/跨谱表次序及调号错误；放大原图复核后以v2参考为准，v1参考和首次失败评估完整保留，未按模型输出补造识别结果。</p><p>{link(ROUND/'music-lane-reference-v2.json','四个声乐源图参考')} · {link(ROUND/'music-lane-evaluation-v3/results.json','70事件逐项结果')} · {link(ROUND/'bass-lane-reference-v2.json','17音低音谱表参考')} · {link(ROUND/'bass-lane-evaluation-v3/results.json','低音谱表残留差异')}</p>
<h2>可复现代码与版本</h2><p>上游源码提交 2be4a9d88c15fd6b36fe7c97e0fa816f08804570（2026-11-18），权重与发布源的LFS SHA-256一致，版本记录见 {link(ROUND/'model-origin-verification.json','模型来源核验')}。源码单独下载，不改变旧copisteria或既有292项输入。</p><p>{link(ROUND/'run_copisteria_cohort.py','28页原引擎入口')} · {link(ROUND/'source_pitch_outliers_v2.py','保留完整记谱的音位导出层')} · {link(ROUND/'copisteria_replay.py','完整输出原符号身份回放')} · {link(ROUND/'copisteria_lyrics.py','歌词候选导出')} · {link(ROUND/'pitch-outliers-controls-v3/results.json','音高与谱号控制')} · {link(ROUND/'pitch-proof-guards-v1/results.json','缺失/歧义证据反例')} · {link(ROUND/'layout-controls-v1/results.json','布局9项控制')}</p>
<h2>导出副作用回归</h2><p>旧版重新调用作者写谱器时，《借我》第1、3页共有6个音符节点的连奏/延音标记随音高重解释而变化。新版只把有原图证据的pitch/accidental字段转移到原文档，28/28页非音高节点（包括全部连线、属性和时间）精确保持。失败版和其日志保留，未作为推荐输出。</p><p>{link(ROUND/'pitch-export-preservation-red-v1/results.json','旧版失败证据')} · {link(ROUND/'pitch-export-preservation-controls-v2/results.json','28页逐节点保持核验')}</p><h2>剩余验收</h2><ul><li>两种引擎整谱音高/节奏仍未逐项验收；新引擎在已核对低音片段弱于homr，仍有源图能定位的错误。</li><li>135个源图修正提议大部分尚无独立人工音高真值；无证据处保持原结果并报告。</li><li>压缩合唱谱表与隐藏谱表的身份不同；跨页念白、男高音开头、SATB角色仍未统一。</li><li>中文歌词错字、漏字和横线/一混淆仍在；完整一字多音、延音及跨行歌词未解决。</li><li>排版器存在跨谱表符杠和力度线警告，原始日志完整保留，重新排版成功不是正确性证书。</li></ul><p>{link(ROOT/'report-round72.html','上一轮28页中文OCR及Audiveris完整对照')} · {link(ROUND/'lyric-render-v2.log','本轮排版原始警告')}</p>
<h2>全部28页</h2><nav>{' · '.join(f'<a href="#{w}-1">{t}</a>'for w,t in titles.items())}</nav>{''.join(cards)}</html>'''
    target=ROOT/'report-round73-v2.html';assert not target.exists();target.write_text(report,encoding='utf-8')
    record={'round':73,'date':'2026-11-25','works':works,'pages_expected':28,
        'all28_first_predictions_completed':len(first)==28 and all(r['completed']for r in first),
        'all28_source_lyrics_candidates_completed':len(lyrics)==28 and all(r['completed']for r in lyrics),
        'source_pitch_proposals':sum(w['source_pitch_proposals']for w in works),
        'proposed_lyrics':sum(w['proposed_lyrics']for w in works),'review_items':sum(w['review_items']for w in works),
        'all_candidate_music_events_retained_except_source_supported_pitch_fields':True,
        'selected_vocal_events_matched_by_all_three_configs':70,
        'selected_bass_events_expected':17,'selected_bass_matches':{r['engine']:r['strict_ordered_matches']for r in bass},
        'full_note_accuracy_verified':False,'full_lyric_accuracy_verified':False,
        'cross_system_part_identity_verified':False,'whole_score_perfect_support_verified':False,
        'general_goal_complete':False,'report':str(target.resolve())}
    (ROUND/'evaluation-summary-v2.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(record,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
