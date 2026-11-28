"""Full28 source/lyric comparison, including frozen expanded failures."""
import html
import json
import os
from pathlib import Path
from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parents[1];ROUND=ROOT/'round76'
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
esc=lambda s:html.escape(str(s))
rel=lambda p:os.path.relpath(Path(p).resolve(),ROOT).replace('\\','/')
link=lambda p,t:f'<a href="{esc(rel(p))}">{esc(t)}</a>'

def main():
    target=ROOT/'report-round76.html';assert not target.exists()
    assets=ROUND/'review-assets-v3';assets.mkdir(exist_ok=False)
    final=load(ROUND/'final-candidates-v3/results.json')
    render={(r['work'],r['page']):r for r in load(ROUND/'final-render-v3/results.json')['pages']}
    titles={'taohua':'三月桃花心中开','chishui':'四渡赤水出奇兵','yingshanhong':'映山红','jiewo':'借我 SATB'}
    known=load(ROUND/'lyric-export-evaluation-v3.json');expanded=load(ROUND/'expanded-lyric-evaluation-v1.json')
    cards=[];works=[]
    for work,title in titles.items():
        pages=[p for p in final['pages']if p['work']==work]
        works.append({'work':work,'title':title,'pages':len(pages),
            'added_candidates':sum(p['new_candidates_after_round75']for p in pages),
            'source_bound_text_corrections':sum(p['lyric_text_corrections']for p in pages),
            'whole_score_perfect_support_verified':False})
        for p in pages:
            index=p['page'];folder=f'{work}/page-{index:02}'
            added=[];corrections=[]
            for stage in ['lyric-additions-v1','lyric-additions-v3','final-candidates-v1','final-candidates-v2','final-candidates-v3']:
                audit=load(ROUND/stage/folder/'audit.json');added+=audit.get('additions',[])
                corrections+=audit.get('lyric_text_corrections',[])
            image=Image.open(ROOT/'round72/pages'/folder/'source.png').convert('RGB');draw=ImageDraw.Draw(image)
            for r in added:
                q=r['source_box'];xs=[v[0]for v in q];ys=[v[1]for v in q]
                draw.rectangle((min(xs)-3,min(ys)-4,max(xs)+3,max(ys)+4),outline='#007e50',width=4)
            remaining=load(ROUND/'lyric-additions-v3'/folder/'audit.json')['horizontal_stroke_review']
            for r in remaining:
                q=r['source_box'];xs=[v[0]for v in q];ys=[v[1]for v in q]
                draw.rectangle((min(xs)-4,min(ys)-7,max(xs)+4,max(ys)+7),outline='#d45b0a',width=4)
            image.thumbnail((1400,2000));overlay=assets/f'{work}-{index:02}-source.png';image.save(overlay)
            rendered=render[work,index]
            links=' · '.join(link(f['path'],f'排版{n+1}')for n,f in enumerate(rendered['files']))
            rows=''.join(f'<tr><td>{esc(r["text"])}</td><td>{r["note_ordinal_with_rests"]}</td><td>{r.get("source_row_id",r.get("row_id"))}</td><td>{"原图组居中" if r.get("source_centered_beam") else "同页字形匹配" if r.get("source_repeat_match") else "正文一/普通字形定位" if r.get("source_horizontal_text_support") else "源OCR补证/关联"}</td></tr>'for r in added)
            crows=''.join(f'<li>{esc(r["old_text"])} → {esc(r["new_text"])}；{esc(r["basis"])}</li>'for r in corrections)
            audit_links=' · '.join(link(ROUND/s/folder/'audit.json',s)for s in ['lyric-additions-v1','lyric-additions-v3','final-candidates-v1','final-candidates-v2','final-candidates-v3'])
            cards.append(f'''<article id="{work}-{index}"><h2>{esc(title)} · 原第{index}页</h2>
<p>比第75轮新增 {len(added)} 个歌词候选，修正 {len(corrections)} 处有来源的派生文本；仍有 {len(remaining)} 个单横候选待核对。{link(p['candidate'],'本轮MusicXML')} · {links}</p>
<details><summary>原图标注与候选排版</summary><div class="compare"><figure><img src="{esc(rel(overlay))}"><figcaption>绿框：本轮新增候选；橙框：未解决的单横。原水印保留。</figcaption></figure><figure><img src="{esc(rel(rendered['files'][0]['path']))}"><figcaption>候选重新排版；能显示不代表识别正确。</figcaption></figure></div></details>
<details><summary>新增音节、派生文本修正与原图证据</summary><table><tr><th>候选文本</th><th>原音符序号</th><th>原行ID</th><th>证据类型</th></tr>{rows}</table><ul>{crows}</ul><p>{audit_links}</p></details></article>''')
    def table_rows(data):
        return ''.join(f'<tr><td>{esc(titles[r["work"]])} p{r["page"]}</td><td>{esc(r["text"])}</td><td>{esc(r["new_actual_export"])}</td><td>{r.get("new_edits",0)}</td></tr>'for r in data['rows'])
    worktable=''.join(f'<tr><td>{esc(r["title"])}</td><td>{r["pages"]}</td><td>{r["added_candidates"]}</td><td>{r["source_bound_text_corrections"]}</td><td>未完成整谱验收</td></tr>'for r in works)
    summary={'date':'2026-11-25','works':works,'pages_tested':28,'known_source_rows':184,
        'retained_previous_lyric_nodes':1154,'added_lyric_candidates':12,'lyric_candidates':1166,
        'source_bound_text_corrections':2,'same_original_glyph_corroborations':19,
        'same_page_repeated_glyph_hypotheses':18,'supported_literal_one_hypotheses':8,
        'centered_parenthesized_lyric_added':1,'remaining_horizontal_stroke_reviews':15,
        'known_development_lyric_characters':45,'known_development_lyric_edits':0,'known_development_exact_rows':4,
        'expanded_source_lyric_characters':132,'expanded_source_lyric_edits':7,'expanded_source_exact_rows':8,
        'expanded_source_rows':14,'expanded_code_and_outputs_frozen_before_transcription':True,
        'not_a_blind_benchmark':True,'punctuation_accuracy_verified':False,
        'pitched_music_nodes_preserved':7171,'rendered_pages':39,
        'whole_score_perfect_support_verified':False,'full_lyric_accuracy_verified':False,
        'all_original_requirements_met':False,'general_goal_complete':False,
        'report':str(target),'candidates':str(ROUND/'final-candidates-v3')}
    (ROUND/'evaluation-summary-v3.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    report=f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>四份原谱28页：源图补证、重复字形与扩大歌词复核 · 第76轮</title>
<style>body{{font:16px/1.65 system-ui,"Microsoft YaHei",sans-serif;max-width:1420px;margin:32px auto;padding:0 20px;color:#17202c;background:#f7f8fa}}h1{{line-height:1.3}}article,section{{background:white;padding:22px;margin:22px 0;border:1px solid #d8dee6;border-radius:8px}}a{{color:#135c9b;overflow-wrap:anywhere}}table{{border-collapse:collapse;width:100%;font-size:14px}}td,th{{border:1px solid #d8dee6;padding:8px;text-align:left;vertical-align:top;overflow-wrap:anywhere}}th{{background:#eef2f6}}.scroll{{overflow:auto}}details{{margin:14px 0}}summary{{cursor:pointer;font-weight:600}}.compare{{display:grid;grid-template-columns:1fr 1fr;gap:14px}}figure{{margin:0;min-width:0}}img{{width:100%;height:auto}}figcaption{{font-size:13px}}.status{{color:#9d3612;font-weight:600}}@media(max-width:700px){{body{{padding:0 10px;margin-top:18px}}article,section{{padding:12px}}.compare{{grid-template-columns:1fr}}table{{font-size:12px}}}}</style>
<h1>四份原谱28页：歌词补证与扩大复核</h1><p>2026-11-25 · 第76轮 · 原PDF、首轮预测、旧参考与失败反例均保留。</p>
<p class="status">仍未达到四份谱音符、节奏、声部、歌词全部正确；以下是实际开发候选与失败证据。</p>
<section><h2>已实现并对28页复跑的改进</h2><p>原图两套OCR在同一个实际字形上同字且无冲突时，可补证收紧字距视图的低分读字；保留原始分数，不视为统计独立证据或校准概率。同页其他声部的已识别字形可为漏读字提供形状候选，要求实际墨迹相近、偏旁完整、竞争字形有足够区分，并保留第二模型的同字读数。新增18个字形假设，只11个普通/字形/正文“一”候选通过关联后补入。</p>
<p>“一”需要两套识别一致并符合原图正文字符宽度与垂直位置；下划线、过长横线、缺原图墨迹或第二模型不一致均不能直接转换。原图连续符梁与符干确认一组两音时，可将居中的单个括号衬词放到首音；本轮补出1个“呦”，不推断完整延长线。新增合计12个歌词候选，1154个旧歌词节点保留，合计1166个；另外2处派生标点文本修正以同一个原OCR记号的来源关联为依据，并可逐项逆转。</p>
<p>全部7171个已有有音高音符、全部音乐事件和其他XML字段保持；新增候选数不能当作正确字数。15个单横候选仍待复核。音乐继续采用第74轮，229处音高提议尚未全部独立验收，完整跨页/压缩声部仍未协调。</p>
<div class="scroll"><table><tr><th>作品</th><th>原页数</th><th>本轮新增候选</th><th>派生文本修正</th><th>状态</th></tr>{worktable}</table></div>
<p>{link(ROUND/'checkpoint-verification-v3.json','全28页保留性核验')} · {link(ROUND/'evaluation-summary-v3.json','机器摘要')} · {link(ROUND/'HANDOFF.json','后续工作')} · {link(ROOT/'report-round75.html','上一轮歌词结果')} · {link(ROOT/'report-round74.html','音乐与源图对照')}</p></section>
<section><h2>已知开发行：45字，4/4行汉字匹配</h2><p>前面用于定位问题的4条歌词行共45个汉字，实际导出从3处编辑差错降至0。标点不计；不验证全谱音符、声部、歌词延长范围或完整性。</p>
<div class="scroll"><table><tr><th>原页</th><th>原图转录</th><th>实际最终MusicXML歌词</th><th>汉字差错</th></tr>{table_rows(known)}</table></div>
<p>{link(ROUND/'lyric-export-evaluation-v3.json','实际导出评估')} · {link(ROUND/'yo-source-context.png','括号衬词与连音原图')} · {link(ROUND/'repeat-source-review-v1.png','18个重复字形候选原图')}</p></section>
<section><h2>扩大复核仍失败：132字，8/14行全对，7处汉字差错</h2><p>新增规则和所有28页输出先封存，再抄录4个其他页面的14条完整歌词基线；有些页面片段此前已查看，因此不宣称盲测。代码与输出在转录后保持。这14行实际导出由10处编辑差错降至7处，不能据前面的45字全对宣称通用完美。</p>
<div class="scroll"><table><tr><th>原页</th><th>原图转录</th><th>实际最终MusicXML歌词</th><th>汉字差错</th></tr>{table_rows(expanded)}</table></div>
<p>例子：开头“一针一线”的“一”和“一家人”的“一”仍未自动补出；括号内“哪/呦”仍有漏出；《映山红》“来”在旧候选中误为“米”；《借我》有一处“最”漏出。保留这些失败，后续从对应原图与归属原因继续处理。</p>
<p>{link(ROUND/'expanded-lyric-evaluation-v1.json','14行实际输出评估')} · {link(ROUND/'expanded-lyric-reference-v1.json','132字原图转录与范围')} · {link(ROUND/'frozen-before-expanded-lyric-transcription-v1.json','转录前231项代码/输出封存')}</p></section>
<section><h2>可回放证据与剩余范围</h2><p>{link(ROUND/'corroboration-controls-v1/results.json','源OCR补证与冲突否决')} · {link(ROUND/'repeat-glyph-controls-v2/results.json','重复字形与擦除/残偏旁控制')} · {link(ROUND/'literal-one-controls-v1/results.json','正文一与下划线/长横反例')} · {link(ROUND/'centered-lyric-controls-v2/results.json','居中衬词与断梁反例')} · {link(ROUND/'reclassified-dash-controls-v1/results.json','旧横线来源修正')} · {link(ROUND/'repeated-punctuation-controls-v1/results.json','重复标点来源修正')}</p>
<p>28页仍为逐页候选；尚未证明所有音符完整、节奏正确、跨页/压缩声部身份准确、所有中文文本/多段歌词/一字多音延长正确。原自由华彩要求和未知连音的完整验收仍未完成。28页加载并排成39页只证明导入/排版可用，不能证明音乐准确。</p></section>
{''.join(cards)}</html>'''
    target.write_text(report,encoding='utf-8');print(json.dumps({k:v for k,v in summary.items()if k!='works'},ensure_ascii=False,indent=2))

if __name__=='__main__':main()
