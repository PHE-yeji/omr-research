"""Source-reviewable full28 lyric experiment; distinguish OCR from exported text."""
import html
import json
import os
from pathlib import Path
from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parents[1]
ROUND=ROOT/'round75'
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
esc=lambda s:html.escape(str(s))
rel=lambda p:os.path.relpath(Path(p).resolve(),ROOT).replace('\\','/')
link=lambda p,t:f'<a href="{esc(rel(p))}">{esc(t)}</a>'

def main():
    out=ROOT/'report-round75.html';assert not out.exists()
    assets=ROUND/'review-assets-v4';assets.mkdir(exist_ok=False)
    result=load(ROUND/'lyric-additions-v4/results.json')
    rendered={(r['work'],r['page']):r for r in load(ROUND/'final-render-v4/results.json')['pages']}
    evaluation=load(ROUND/'lyric-export-evaluation-v4.json')
    titles={'taohua':'三月桃花心中开','chishui':'四渡赤水出奇兵','yingshanhong':'映山红','jiewo':'借我 SATB'}
    summaries=[];cards=[]
    for work,title in titles.items():
        rows=[r for r in result['pages']if r['work']==work]
        summaries.append({'work':work,'title':title,'pages':len(rows),
            'added_lyric_candidates':sum(r['added_candidates']for r in rows),
            'horizontal_stroke_reviews':sum(r['horizontal_stroke_reviews']for r in rows),
            'text_conflicts':sum(r['conflicts']for r in rows),'whole_score_perfect_support_verified':False})
        for row in rows:
            page=row['page'];folder=f'{work}/page-{page:02}'
            audit=load(Path(row['candidate']).with_name('audit.json'))
            image=Image.open(ROOT/'round72/pages'/folder/'source.png').convert('RGB');draw=ImageDraw.Draw(image)
            for r in audit['additions']:
                q=r['source_box'];xs=[p[0]for p in q];ys=[p[1]for p in q]
                draw.rectangle((min(xs)-3,min(ys)-3,max(xs)+3,max(ys)+3),outline='#007849',width=4)
            for r in audit['horizontal_stroke_review']:
                q=r['source_box'];xs=[p[0]for p in q];ys=[p[1]for p in q]
                draw.rectangle((min(xs)-4,min(ys)-7,max(xs)+4,max(ys)+7),outline='#d05510',width=4)
            image.thumbnail((1400,2000));source=assets/f'{work}-{page:02}-source.png';image.save(source)
            render=rendered[work,page]
            figures=''.join(link(f['path'],f'排版{n+1}')+' 'for n,f in enumerate(render['files']))
            original=load(ROOT/'round72/lyric-rows-v4'/folder/'rows.json')['rows']
            packed=load(ROUND/'spacing-rows-v1'/folder/'rows.json')['rows']
            texts=''.join(f'<tr><td>{a["row_id"]}</td><td>{esc(a["text"])}</td><td>{esc(b["text"])}</td></tr>'for a,b in zip(original,packed))
            addition=''.join(f'<tr><td>{esc(a["text"])}</td><td>{a["note_ordinal_with_rests"]}</td><td>{a["source_row_id"]}</td><td>{a["ocr_confidence"]:.3f}</td></tr>'for a in audit['additions'])
            cards.append(f'''<article id="{work}-{page}"><h2>{esc(title)} · 原第{page}页</h2>
<p>新增候选 {row['added_candidates']}；单横待核对 {row['horizontal_stroke_reviews']}；文字/标点分歧 {row['conflicts']}。{link(row['candidate'],'MusicXML')} · {link(Path(row['candidate']).with_name('audit.json'),'来源与保留性记录')} · {figures}</p>
<details><summary>原图标注与候选排版（排版能显示不代表识别正确）</summary><div class="compare"><figure><img src="{esc(rel(source))}"><figcaption>绿框：新增候选；橙框：单横歧义。原水印保留。</figcaption></figure><figure><img src="{esc(rel(render['files'][0]['path']))}"><figcaption>候选重新排版；其余排版页见上方链接。</figcaption></figure></div></details>
<details><summary>逐行OCR原始读数与收紧字距读数</summary><div class="scroll"><table><tr><th>原行ID</th><th>原OCR</th><th>收紧空白字距OCR</th></tr>{texts}</table></div></details>
<details><summary>新增候选音节清单</summary><table><tr><th>文本</th><th>原音符序号</th><th>原行</th><th>OCR分数（非正确率）</th></tr>{addition}</table></details></article>''')
    summary={'date':'2026-11-25','works':summaries,'pages_tested':28,'existing_lyric_rows_reread':184,
        'added_lyric_candidates':result['total_additions'],'retained_previous_lyric_candidates':1051,
        'total_lyric_candidates':1051+result['total_additions'],'horizontal_stroke_reviews':result['horizontal_stroke_reviews'],
        'text_conflicts':result['conflicts'],'source_glyph_binding_unanchored_hypotheses':126,
        'selected_lyric_control_characters':45,'selected_lyric_control_actual_export_old_edits':10,
        'selected_lyric_control_actual_export_new_edits':3,'selected_lyric_control_exact_export_rows':1,
        'selected_raw_ocr_edits':1,'raw_recognition_is_not_export_accuracy':True,
        'music_basis':'round74/combined-candidates-v2','whole_score_perfect_support_verified':False,
        'full_lyric_accuracy_verified':False,'cross_page_part_identity_verified':False,
        'all_original_requirements_met':False,'general_goal_complete':False,
        'report':str(out),'candidates':str(ROUND/'lyric-additions-v4')}
    (ROUND/'evaluation-summary-v4.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    worktable=''.join(f'<tr><td>{esc(r["title"])}</td><td>{r["pages"]}</td><td>{r["added_lyric_candidates"]}</td><td>{r["horizontal_stroke_reviews"]}</td><td>{r["text_conflicts"]}</td><td>未通过整谱验收</td></tr>'for r in summaries)
    controls=''.join(f'<tr><td>{esc(titles[r["work"]])}</td><td>{esc(r["text"])}</td><td>{esc(r["observations"]["old_actual_export"])}</td><td>{esc(r["observations"]["new_actual_export"])}</td><td>{r["edit_distances"]["new_actual_export"]}</td></tr>'for r in evaluation['rows'])
    report=f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>四份原谱28页：歌词字距、和弦关联与实际导出核验 · 第75轮</title>
<style>body{{font:16px/1.65 system-ui,"Microsoft YaHei",sans-serif;max-width:1420px;margin:32px auto;padding:0 20px;color:#17202c;background:#f7f8fa}}h1{{line-height:1.3}}article,section{{background:white;padding:22px;margin:22px 0;border:1px solid #d8dee6;border-radius:8px}}a{{color:#135c9b;overflow-wrap:anywhere}}p{{max-width:1100px}}table{{border-collapse:collapse;width:100%;font-size:14px}}td,th{{border:1px solid #d8dee6;padding:8px;text-align:left;vertical-align:top;overflow-wrap:anywhere}}th{{background:#eef2f6}}.scroll{{overflow:auto}}details{{margin:14px 0}}summary{{cursor:pointer;font-weight:600}}.compare{{display:grid;grid-template-columns:1fr 1fr;gap:14px}}figure{{margin:0;min-width:0}}img{{width:100%;height:auto}}figcaption{{font-size:13px}}.status{{color:#9d3612;font-weight:600}}@media(max-width:700px){{body{{padding:0 10px;margin-top:18px}}article,section{{padding:12px}}.compare{{grid-template-columns:1fr}}table{{font-size:12px}}}}</style>
<h1>四份原谱28页：歌词关联实测</h1><p>2026-11-25 · 第75轮 · 原PDF、首轮输出与失败反例均保留。</p>
<p class="status">四份谱仍未达到音符、节奏、声部、歌词全部正确；本报告为开发候选与复核证据。</p>
<section><h2>本轮结果</h2><p>重读全部28页已定位的184条歌词行，只移除纯白列，保留字形像素与反向坐标映射。再用原图实际墨迹约束文字位置。相同声部、时刻、时值且原图符头横向对齐的显式和弦归为一个歌词位置，避免和弦的多个符头竞争同一个字。没有使用手抄参考修改推理输出。</p>
<p>新增{result['total_additions']}个来源可追溯的歌词候选；原1051个候选与全部音乐节点保留。新增总数不等于正确字数。{result['horizontal_stroke_reviews']}个单横字形无法仅凭形状区分“一”、横线或延长记号，保留为待核对项；{result['conflicts']}项既有文字/标点分歧继续保留。原有错字、漏字和错误标点仍可能存在。</p>
<div class="scroll"><table><tr><th>作品</th><th>原页数</th><th>新增候选</th><th>单横待核对</th><th>文本分歧</th><th>状态</th></tr>{worktable}</table></div>
<p>{link(ROOT/'report-round74.html','第74轮完整音乐/原图对照')} · {link(ROUND/'lyric-export-evaluation-v4.json','实际导出歌词评估')} · {link(ROUND/'evaluation-summary-v4.json','机器摘要')} · {link(ROUND/'checkpoint-verification-v4.json','整批保留性核验')} · {link(ROUND/'HANDOFF.json','后续工作')}</p></section>
<section><h2>文字读对之后，还要正确挂到音符</h2><p>四条已知开发控制行共45个汉字，标点及演唱者标签不计。原始OCR为2处编辑差错，收紧字距OCR为1处；真正导出的歌词从10处差错降至3处，只有1/4行完全一致。这些是已用于开发的行，不能视为盲测或全谱准确率。</p>
<div class="scroll"><table><tr><th>作品</th><th>原图手抄参考</th><th>上轮实际导出</th><th>本轮实际导出</th><th>剩余编辑差错</th></tr>{controls}</table></div>
<p>剩余例子：“唻”漏读；“呦”在收紧字距识别中低于候选阈值；《借我》真正的“一”已找到，但与其他单横字形一起保留待核对。原v1参考将“唻”抄成“哎”，现按放大原图修正为v2，旧参考与旧评估完整保留。{link(ROUND/'lyric-text-reference-v2.json','参考修订记录')} · {link(ROUND/'chishui-disputed-glyph-source.png','争议字原图放大')}</p></section>
<section><h2>保留的反例与范围</h2><p>收紧字距也会丢失哼唱词；直接取反向文字框的中点会将“借”移入长空白；标点与汉字竞争同一投影组会误删汉字；单横字形会产生假的“一”。失败版保留，现分别通过原图墨迹定位、汉字归属和单横复核处理。已有歌词不被整批替换。</p>
<p>{link(ROUND/'spacing-controls-v3/results.json','字距及像素控制')} · {link(ROUND/'spacing-position-controls-v3/results.json','原图坐标/擦除反例')} · {link(ROUND/'punctuation-ownership-controls-v2/results.json','标点归属控制')} · {link(ROUND/'chord-lyric-controls-v2/results.json','和弦关联及否决控制')} · {link(ROUND/'horizontal-stroke-controls-v3/results.json','横线歧义控制')}</p>
<p>音乐沿用第74轮候选，229处音高提议尚未全部独立验收；所选70/70声乐事件、17/17低音系统与16/16钢琴音符是重叠开发控制。整谱漏音、未知连音、跨页/压缩声部、歌词完整性与一字多音仍未全部核实，28页仍是逐页候选，尚非完全校对的四本总谱。</p></section>
{''.join(cards)}</html>'''
    out.write_text(report,encoding='utf-8')
    print(json.dumps({k:v for k,v in summary.items()if k!='works'},ensure_ascii=False,indent=2))

if __name__=='__main__':main()
