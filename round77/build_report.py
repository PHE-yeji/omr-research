"""Full28 review, original failures and new source controls in one report."""
import html
import json
import os
from pathlib import Path
from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parents[1];ROUND=ROOT/'round77'
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
esc=lambda s:html.escape(str(s))
rel=lambda p:os.path.relpath(Path(p).resolve(),ROOT).replace('\\','/')
link=lambda p,t:f'<a href="{esc(rel(p))}">{esc(t)}</a>'

def main():
    target=ROOT/'report-round77.html';assert not target.exists()
    assets=ROUND/'review-assets-v3';assets.mkdir(exist_ok=False)
    final=load(ROUND/'final-candidates-v2/results.json');evaluations=load(ROUND/'lyric-evaluation-v2.json')
    renders={(r['work'],r['page']):r for r in load(ROUND/'final-render-v2/results.json')['pages']}
    titles={'taohua':'三月桃花心中开','chishui':'四渡赤水出奇兵','yingshanhong':'映山红','jiewo':'借我 SATB'}
    cards=[];works=[]
    for work,title in titles.items():
        rows=[p for p in final['pages']if p['work']==work]
        works.append({'work':work,'title':title,'pages':len(rows),'new_lyric_candidates':sum(r['new_candidates']for r in rows),
            'text_conflicts':sum(r['text_conflicts']for r in rows),
            'horizontal_stroke_reviews':sum(r['horizontal_stroke_reviews']for r in rows),
            'whole_score_perfect_support_verified':False})
        for page in rows:
            index=page['page'];folder=f'{work}/page-{index:02}';audit=load(Path(page['candidate']).with_name('audit.json'))
            image=Image.open(ROOT/'round72/pages'/folder/'source.png').convert('RGB');draw=ImageDraw.Draw(image)
            for p in audit['additions']:
                q=p['source_box'];xs=[v[0]for v in q];ys=[v[1]for v in q]
                draw.rectangle((min(xs)-3,min(ys)-4,max(xs)+3,max(ys)+4),outline='#007e50',width=4)
            for item in audit['horizontal_stroke_review']:
                q=item['proposal']['source_box'];xs=[v[0]for v in q];ys=[v[1]for v in q]
                draw.rectangle((min(xs)-4,min(ys)-7,max(xs)+4,max(ys)+7),outline='#d45b0a',width=4)
            image.thumbnail((1400,2000));overlay=assets/f'{work}-{index:02}-source.png';image.save(overlay)
            rendered=renders[work,index];layout_links=' · '.join(link(f['path'],f'排版{n+1}')for n,f in enumerate(rendered['files']))
            newrows=''.join(f'<tr><td>{esc(p["text"])}</td><td>{p["note_ordinal_with_rests"]}</td><td>{p["source_row_id"]}</td><td>{"括号/装饰音组挂接" if p.get("attachment_basis") else "延音终点下实际印有歌词" if p.get("note",{}).get("tie_stop_retained") else "实际字形与识别视图补证"}</td></tr>'for p in audit['additions'])
            conflicts=''.join(f'<li>{esc(p["existing_text"])} / {esc(p["proposal"]["text"])}；原行{p["proposal"]["source_row_id"]}，未自动覆盖。</li>'for p in audit['conflicts'])
            cards.append(f'''<article id="{work}-{index}"><h2>{esc(title)} · 原第{index}页</h2>
<p>新增 {page['new_candidates']} 个歌词候选，{page['text_conflicts']} 项已有文字/标点分歧，{page['horizontal_stroke_reviews']} 个单横候选待核对。{link(page['candidate'],'最终MusicXML')} · {link(Path(page['candidate']).with_name('audit.json'),'逐项来源与保留性审计')} · {layout_links}</p>
<details><summary>原图标注与候选排版</summary><div class="compare"><figure><img src="{esc(rel(overlay))}"><figcaption>绿框：本轮新增；橙框：单横待核对。原水印保留。</figcaption></figure><figure><img src="{esc(rel(rendered['files'][0]['path']))}"><figcaption>候选重新排版；可显示不代表识别正确，其余排版页见链接。</figcaption></figure></div></details>
<details><summary>新增音节与文本分歧</summary><table><tr><th>新增文本</th><th>原音符序号</th><th>原行ID</th><th>证据</th></tr>{newrows}</table><ul>{conflicts}</ul></details></article>''')
    # Do not collapse the three sample cohorts into a full-score accuracy claim.
    def table(data):
        rows=''.join(f'<tr><td>{esc(titles[r["work"]])} p{r["page"]} r{r["source_row_id"]}</td><td>{esc(r["text"]) if r["text"] else "（非歌词）"}</td><td>{esc(r["new_actual_export"]) if r["new_actual_export"] else "（无歌词）"}</td><td>{r["new_edits"]}</td></tr>'for r in data['rows'])
        return f'<div class="scroll"><table><tr><th>原页/行</th><th>源图转录</th><th>实际MusicXML歌词</th><th>汉字差错</th></tr>{rows}</table></div>'
    worktable=''.join(f'<tr><td>{esc(r["title"])}</td><td>{r["pages"]}</td><td>{r["new_lyric_candidates"]}</td><td>{r["text_conflicts"]}</td><td>{r["horizontal_stroke_reviews"]}</td></tr>'for r in works)
    summary={'date':'2026-11-25','works':works,'pages_tested':28,'source_rows_reread_with_server_model':184,
        'old_lyric_nodes_retained_exactly':1166,'new_lyric_candidates':24,'lyric_candidates':1190,
        'pitched_music_nodes_preserved_exactly':7171,'horizontal_stroke_reviews':10,'text_conflicts':40,
        'pure_white_unowned_dash_hypotheses_withheld':1,'known45_edits':0,'known45_exact_rows':4,
        'expanded132_old_edits':7,'expanded132_new_edits':1,'expanded132_exact_rows':13,'expanded132_rows':14,
        'additional86_old_edits':9,'additional86_new_edits':8,'additional_exact_rows':11,'additional_rows':15,
        'additional_non_lyric_negatives_correct':3,'additional_positive_lyric_exact_rows':8,'additional_positive_lyric_rows':12,
        'code_and_outputs_frozen_before_additional_transcription':True,'not_a_blind_or_full_score_benchmark':True,
        'performance_tie_interpretation_and_full_melisma_verified':False,'whole_score_perfect_support_verified':False,
        'full_lyric_accuracy_verified':False,'all_original_requirements_met':False,'general_goal_complete':False,
        'report':str(target),'candidates':str(ROUND/'final-candidates-v2')}
    (ROUND/'evaluation-summary-v2.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    report=f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>四份原谱28页：括号字形、延音终点歌词与新页复核 · 第77轮</title>
<style>body{{font:16px/1.65 system-ui,"Microsoft YaHei",sans-serif;max-width:1420px;margin:32px auto;padding:0 20px;color:#17202c;background:#f7f8fa}}h1{{line-height:1.3}}article,section{{background:white;padding:22px;margin:22px 0;border:1px solid #d8dee6;border-radius:8px}}a{{color:#135c9b;overflow-wrap:anywhere}}table{{border-collapse:collapse;width:100%;font-size:14px}}td,th{{border:1px solid #d8dee6;padding:8px;text-align:left;vertical-align:top;overflow-wrap:anywhere}}th{{background:#eef2f6}}.scroll{{overflow:auto}}details{{margin:14px 0}}summary{{cursor:pointer;font-weight:600}}.compare{{display:grid;grid-template-columns:1fr 1fr;gap:14px}}figure{{margin:0;min-width:0}}img{{width:100%;height:auto}}figcaption{{font-size:13px}}.status{{color:#9d3612;font-weight:600}}@media(max-width:700px){{body{{padding:0 10px;margin-top:18px}}article,section{{padding:12px}}.compare{{grid-template-columns:1fr}}table{{font-size:12px}}}}</style>
<h1>四份原谱28页：括号歌词与新页复核</h1><p>2026-11-25 · 第77轮 · 原PDF、首轮输出、参考版本及失败反例保留。</p>
<p class="status">四份谱仍未达到音符、节奏、声部、歌词全部正确；263个已转录汉字也不是全谱参考。</p>
<section><h2>改进及全28页复跑</h2><p>第二套本地模型重新识别全部184条既有基线，并保留反向像素映射；仅收紧纯白字距。实际曲线括号与内部字形分别分组，找回“哪”；明确的“男/女”角色标签不作为歌词。两套视图及单字源图复核支持原有低分或缺失字，所有分数保留，不能看作统计独立证据或正确率。</p>
<p>实际印在延音终点下的字也可挂到该源音符，保留原有延音线、连奏线和全部时序；例如“最”不再被一概过滤。真实前括号与音符对齐时可证明括号字的偏移；两枚小装饰音、实际短符梁/符干和主音符源头共同证明另一种挂接。不从模糊短梁推导梁数或演奏时长，也不臆造完整一字多音延长线。</p>
<p>新增24个歌词候选，原1166个歌词节点和7171个已有有音高音符完整保留，合计1190个歌词候选；40项旧文本/标点分歧、10个单横仍待核对。原图完全纯白区域的1个派生横线候选撤回，新候选“一—”改为“一”；失败版保留。新增数量不等于正确字数。</p>
<div class="scroll"><table><tr><th>作品</th><th>原页数</th><th>本轮新增</th><th>文本分歧</th><th>单横待核对</th></tr>{worktable}</table></div>
<p>{link(ROUND/'checkpoint-verification-v2.json','全28页保留性核验')} · {link(ROUND/'evaluation-summary-v2.json','机器摘要')} · {link(ROUND/'HANDOFF.json','后续工作')} · {link(ROOT/'report-round76.html','上一轮报告')}</p></section>
<section><h2>已知45字：4/4行汉字匹配</h2><p>原四条开发控制行保持0处汉字编辑差错。参考排除标点与演唱者标签，不能证明所有节奏、声部和歌词延长正确。</p>{table(evaluations['known45'])}</section>
<section><h2>原132字扩大控制：7处差错降至1处</h2><p>14条歌词行中13行汉字一致；剩下《映山红》退化字形“来/米”的源识别分歧未自动覆盖。局部裁切、不同源边界与阈值视图也未给出稳定一致读数，完整保留诊断。</p>{table(evaluations['expanded132'])}
<p>{link(ROUND/'lai-two-original-glyphs.png','同页两个原字的像素放大')} · {link(ROUND/'source-margin-glyph-probe-v1/results.json','裁切/阈值诊断')} · {link(ROUND/'lyric-evaluation-v2.json','全部实际导出评估')}</p></section>
<section><h2>新增4页86字：仍有8处差错</h2><p>先封存115项代码/输出，再转录其他4页15条基线。3条是谱面、速度说明、水印，正确导出为空；12条正向歌词中8条全对。合计11/15条基线一致，汉字编辑差错由9处降至8处。部分页面片段此前已查看，不宣称盲测；转录后代码与输出保持。</p>{table(evaluations['additional'])}
<p>新失败主要是《四渡赤水》的“一家人哪”漏字、《借我》开头“一”以及“啦/啊”哼唱音节错漏。完整保存这批失败，后续修正不能重新称为未见样本成功。</p>
<p>{link(ROUND/'additional-lyric-reference-v1.json','86字及3条非歌词源转录')} · {link(ROUND/'frozen-before-next-source-transcription-v1.json','新转录前封存')} · {link(ROUND/'additional-source-controls-v1/selection-before-transcription.json','源图选择记录')}</p></section>
<section><h2>可回放控制与剩余范围</h2><p>{link(ROUND/'parenthesis-controls-v2/results.json','括号与内部字形')} · {link(ROUND/'performer-label-controls-v1/results.json','角色标签')} · {link(ROUND/'tie-stop-lyric-controls-v1/results.json','延音终点下歌词')} · {link(ROUND/'cross-view-controls-v1/results.json','双视图与擦除反例')} · {link(ROUND/'parenthesis-attack-controls-v3/results.json','括号偏移/短梁/缺头反例')} · {link(ROUND/'blank-dash-controls-v1/results.json','纯白区域虚假横线')} · {link(ROUND/'final-lyrics-controls-v1/results.json','实际导出与音乐保留')}</p>
<p>28页仍为逐页候选，尚未完成四本总谱的跨页/压缩声部协调、全量音符/节奏/汉字/多段歌词/一字多音验收。音乐沿用第74轮，229处音高提议未全部独立验收，原自由华彩与未知连音要求仍未完成。导入排成39页仅证明排版可用。不能宣称通用零漏音、零节奏错误或歌词全部正确。</p></section>
{''.join(cards)}</html>'''
    target.write_text(report,encoding='utf-8');print(json.dumps({k:v for k,v in summary.items()if k!='works'},ensure_ascii=False,indent=2))

if __name__=='__main__':main()
