"""Build the complete local review record for the four supplied scores."""
import collections
import hashlib
import html
import json
import os
import shutil
from pathlib import Path

import cv2
import numpy as np
from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parents[1]
ROUND=ROOT/'round72'
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
esc=lambda t:html.escape(str(t))
def rel(path):
    return os.path.relpath(Path(path).resolve(),ROOT).replace('\\','/')
def link(path,label):
    return f'<a href="{esc(rel(path))}">{esc(label)}</a>'
def table(headers,rows):
    return '<table><thead><tr>'+''.join(f'<th>{esc(h)}</th>'for h in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join(f'<td>{v}</td>'for v in r)+'</tr>'for r in rows)+'</tbody></table>'

def overlay(case,plan,rows,target):
    image=Image.open(case/'source.png').convert('RGB')
    draw=ImageDraw.Draw(image)
    for row in rows['rows']:
        draw.rectangle(row['box'],outline='#696969',width=2)
    for p in plan['proposals']:
        q=np.asarray(p['source_box'])
        box=[float(q[:,0].min()),float(q[:,1].min()),float(q[:,0].max()),float(q[:,1].max())]
        draw.rectangle(box,outline='#006ddd',width=3)
        x,y=p['source_note_binding']['head_center']
        draw.ellipse([x-7,y-7,x+7,y+7],outline='#006ddd',width=3)
        draw.line([(float(q[:,0].mean()),float(q[:,1].mean())),(x,y)],fill='#006ddd',width=2)
    image.thumbnail((1400,2000))
    image.save(target)


def main():
    OUT=ROUND/'review-assets-v1'
    OUT.mkdir(exist_ok=False)
    first=load(ROUND/'homr-first-v1/results.json')['pages']
    original=load(ROUND/'lyric-candidates-v1/results.json')['pages']
    expanded=load(ROUND/'lyric-candidates-expanded-v1/results.json')['pages']
    audited=load(ROUND/'candidate-audit-v1/results.json')['pages']
    engraved=load(ROUND/'lyric-render-expanded-v1/results.json')['pages']
    inventory=load(ROUND/'source-inventory.json')['works']
    bykey=lambda rows:{(r['work'],r['page']):r for r in rows}
    old,new,base,aud,render=map(bykey,[original,expanded,first,audited,engraved])
    controls={name:load(ROUND/f'lyric-text-controls-{name}.json')for name in ['v2','v4','v5-server']}
    native=load(ROUND/'audiveris-chinese-first-v1/results.json')['works']
    retry=load(ROUND/'audiveris-runtable-retry-v1/results.json')
    reasons=collections.Counter()
    cards,summary,all_page_rows=[],[],[]
    labels={'taohua':'三月桃花心中开','chishui':'四渡赤水出奇兵','yingshanhong':'映山红','jiewo':'借我 SATB'}
    for work in inventory:
        slug=work['slug']
        page_rows=[]
        count,review=0,0
        for p in work['pages']:
            page=p['page'];key=(slug,page)
            entry=new[key];b=base[key];a=aud[key]
            folder=ROUND/f'lyric-candidates-expanded-v1/{slug}/page-{page:02}'
            plan=load(folder/'plan.json')
            rows=load(ROUND/f'lyric-rows-v4/{slug}/page-{page:02}/rows.json')
            previous_rows=load(ROUND/f'lyric-rows-v2/{slug}/page-{page:02}/rows.json')
            server_rows=load(ROUND/f'lyric-rows-v5-server/{slug}/page-{page:02}/rows.json')
            systems=load(Path(b['case'])/'systems.json')
            layout=' / '.join('+'.join('钢琴双谱表'if part['is_grandstaff']else'单谱表'for part in s['parts'])for s in systems)
            image=OUT/f'{slug}-{page:02}-binding.png'
            overlay(Path(b['case']),plan,rows,image)
            reasons.update(r['reason']for r in plan['review'])
            count+=entry['proposed_syllables'];review+=entry['review_items']
            rec={'work':slug,'page':page,'original_parts':b['decoded_parts'],
                 'pitched_events':a['structure']['pitched_notes'],
                 'proposed_syllables':entry['proposed_syllables'],'review_items':entry['review_items'],
                 'meter_extent_diagnostics':len(a['meter_extent_diagnostics']),
                 'part_measure_counts':a['structure']['part_measure_counts'],
                 'source_accuracy_verified':False,'whole_score_perfect_support_verified':False}
            page_rows.append(rec);all_page_rows.append(rec)
            sources=link(ROUND/f'pages/{slug}/page-{page:02}/source.png','300dpi 原图')+' · '+link(folder/'candidate.musicxml','扩大裁切候选 MusicXML')+' · '+link(Path(old[key]['candidate']),'首版候选 MusicXML')+' · '+link(folder/'plan.json','字与音符关联证据')
            models=''
            for title,rs in [('扩大裁切＋v4 OCR',rows),('初始分行＋v4 OCR',previous_rows),('初始分行＋v5 server OCR',server_rows)]:
                models+=f'<details><summary>{title}：{len(rs["rows"])} 个候选行</summary><ol>'
                for r in rs['rows']:
                    models+=f'<li>物理谱表 {r["staff_index"]}：{esc(r["text"] or "[空结果]")} · '+link(r['crop'],'原图行裁切')+'</li>'
                models+='</ol></details>'
            rf=render[key]['files']
            if rf:
                score_preview=f'<img src="{esc(rel(rf[0]["path"]))}" alt="候选重新排版第一页">'
                score_links=' · '.join(link(f['path'],f'排版 {i+1}')for i,f in enumerate(rf))
            else:
                score_preview='<p>排版失败，保留诊断。</p>';score_links=''
            warning=''
            if slug=='chishui'and page in [2,4,7]:
                split=ROUND/f'system-fragments-controls-v3/page-{page:02}/audit.json'
                warning='<p class="fail">首轮发生单声部串接。'+link(split,'独立系统片段证据')+'；片段仍未组成声部同步正确的完整总谱。</p>'
            notes=table(['原解码声部','原编码小节数','音高事件数','候选歌词字','待复核项','编码拍号/时长差异提示'],[[str(b['decoded_parts']),esc(a['structure']['part_measure_counts']),str(a['structure']['pitched_notes']),str(entry['proposed_syllables']),str(entry['review_items']),str(len(a['meter_extent_diagnostics']))]])
            review_rows=collections.Counter(r['reason']for r in plan['review'])
            cards.append(f'<article id="{slug}-{page}"><h3>{labels[slug]} · 第 {page} 页</h3>{warning}<p>{sources}</p>{notes}<p>检测布局：{esc(layout)}</p><p>待复核原因：{esc(dict(review_rows))}</p><details><summary>原图候选关联与重新排版</summary><p>蓝框、蓝线表示候选关联，尚未证明字词或音符正确。右图只显示重新排版的第一页；全部排版见链接。</p><div class="compare"><figure><img src="{esc(rel(image))}" alt="原图候选关联"><figcaption>源图与候选关联</figcaption></figure><figure>{score_preview}<figcaption>候选 MusicXML 重新排版；{score_links}</figcaption></figure></div></details>{models}<p class="fail">本页音符、节奏、声部、歌词及一字多音完整性：未验收。</p></article>')
        summary.append({'work':slug,'title':labels[slug],'pages':len(page_rows),
                        'proposed_syllables':count,'review_items':review,'perfect_support_verified':False})
    works_table=table(['作品','页数','候选歌词字数','待复核项','结果'],[[esc(w['title']),str(w['pages']),str(w['proposed_syllables']),str(w['review_items']),'未达到完美支持']for w in summary])
    text_table=table(['文本实验','人工核对范围','编辑差错','整行全对'],[[esc(name),'4 行 / 45 字',str(c['total_edits']),f'{c["exact_rows"]}/4']for name,c in controls.items()])
    native_table=table(['作品','首轮退出码','导出文件数','导出歌词节点数','核验'],[[esc(labels[r['work']]),str(r['exit_code']),str(len(r['scores'])),str(sum(s['lyrics']for s in r['scores'])),'存在错字/结构问题，未通过']for r in native])
    body=f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>四份合唱谱的 28 页实测 · Round72</title><style>
body{{font:16px/1.65 "Microsoft YaHei",sans-serif;max-width:1250px;margin:32px auto;padding:0 20px;color:#202329;background:#fafafa}} h1{{font-size:28px}}h2{{margin-top:42px}}a{{color:#095baf}}table{{border-collapse:collapse;width:100%;margin:16px 0;font-size:14px}}td,th{{border:1px solid #ccc;padding:9px;text-align:left;overflow-wrap:anywhere}}th{{background:#eee}}.fail{{color:#9c251f}}.compare{{display:grid;grid-template-columns:1fr 1fr;gap:12px}}figure{{margin:0;min-width:0}}img{{width:100%;height:auto}}article{{border-top:2px solid #ccc;margin-top:35px;padding:12px 0}}summary{{cursor:pointer;font-weight:bold;margin:10px 0}}li{{overflow-wrap:anywhere}}@media(max-width:850px){{.compare{{grid-template-columns:1fr}}table{{display:block;overflow:auto}}}}</style>
<h1>四份谱、28 页：识别与中文歌词实测</h1><p>2026-11-25 · 本地实验，原 PDF 未外传。</p><p class="fail"><strong>尚未实现“全部完美支持”。</strong>四份原谱的全部页面均已执行 homr、中文 OCR 和独立 Audiveris 对照。28 页候选均可导出并重新排版；这些检查不证明音符、节奏、声部、歌词完整或正确。</p>
{works_table}<p>“候选字数”仅是已有预测音符上建立的候选关联数量，不是原谱歌词总字数，也不是正确字数。待复核项不包含所有未知漏识别。</p>
<h2>已定位并验证的进展</h2><ul><li>双段歌词按原图基线分开，保留原字序与两个 verse；演唱者标记不自动唱作歌词。</li><li>《四渡赤水》第 2、4、7 页因隐藏声部布局不唯一而串接。已从原预测中恢复 8、11、8 个独立系统/声部片段，原音符、休止及时值均保留。跨系统角色和小节同步尚未解决。</li><li>《映山红》Audiveris 首轮在保存后重载时崩溃，原因是 4 个零宽图形的空 RunTable。隔离源码修复后 25 项相关 Java 测试通过，同一六页原 PDF 重新执行成功导出。仍出现 4 个声部及不同小节数 [77,77,77,73]，识别未通过。</li><li>较宽的歌词裁切找回《借我》末页漏掉的“借我”，但“一”被识别成横线。未按已知歌词强行替换。</li></ul>
<h2>文本对照的实际结果</h2>{text_table}<p>以上仅是逐原图抄录的 4 个开发控制行，不是 28 页歌词准确率。未引用网络歌词补写。较大的 v5 server 识别器仍有错字；扩大裁切也产生了新的噪声，未认定任一实验在全谱上更准确。</p><p>{link(ROUND/'lyric-text-reference-v1.json','独立抄录控制')} · {link(ROUND/'lyric-text-controls-v4.json','逐行差异')} · {link(ROUND/'row-crop-controls-v4/results.json','仍失败的完整行控制')}</p>
<h2>Audiveris 独立首轮</h2>{native_table}<p>{link(ROUND/'audiveris-chinese-first-v1/results.json','完整原始结果')} · {link(ROUND/'audiveris-runtable-retry-v1/results.json','映山红修复后整本重跑')} · {link(ROUND/'audiveris-runtable-regression-verification.json','25 项测试证据')}</p>
<h2>未解决的验收要求</h2><ul><li>每个音符、临时记号、谱号/八度线及节奏逐原图核对；目前没有完整数字真值，不能给出全谱音符准确率。</li><li>隐藏声部、跨页声部身份、钢琴与 SATB 总谱同步；《借我》的念白与男高音开头需要独立处理。</li><li>中文错字、漏字、多个 verse、同音延续与一字多音的 extend；本次未自动补造延音线。</li><li>连音/延音及重新导入警告。排版器成功载入仍输出了连线警告，日志原样保留。</li></ul><p>编码拍号/时长提示只表示候选内部不一致，也可能含弱起等合法写法；未据此自动改谱。</p>
<p>{link(ROUND/'candidate-audit-v1/results.json','全部页面内部诊断')} · {link(ROUND/'lyric-render-expanded-v1.log','重新排版原始警告')} · {link(ROUND/'source-inventory.json','源文件与哈希')}</p>
<h2>全部 28 页审阅</h2><nav>{' · '.join(f'<a href="#{s}-1">{labels[s]}</a>'for s in labels)}</nav>{''.join(cards)}<p>原始首轮、所有失败实验和之前冻结的 292 项输入均保留。通用目标仍在进行中。</p></html>'''
    report=ROOT/'report-round72.html'
    assert not report.exists()
    report.write_text(body,encoding='utf-8')
    record={'round':72,'date':'2026-11-25','pages_expected':28,'pages_tested':len(first),
            'works':summary,'pages':all_page_rows,'review_reason_counts':dict(reasons),
            'whole_score_perfect_support_verified':False,'full_note_accuracy_verified':False,
            'full_lyric_accuracy_verified':False,'melisma_completeness_verified':False,
            'general_goal_complete':False,'report':str(report),
            'original_lyrics':sum(r['proposed_syllables']for r in original),
            'expanded_lyrics':sum(r['proposed_syllables']for r in expanded),
            'text_controls':{k:{x:v[x]for x in ['total_reference_characters','total_edits','exact_rows','reference_rows']}for k,v in controls.items()},
            'audiveris_runtable_retry_exit_code':retry['exit_code'],
            'all_292_frozen_inputs_unchanged':all(sha(p['path'])==p['sha256']for p in load(ROOT/'round71/stack-final-frozen-v1.json'))}
    (ROUND/'evaluation-summary-v1.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(record['works'],ensure_ascii=False,indent=2))

if __name__=='__main__':main()
