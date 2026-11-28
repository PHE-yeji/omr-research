"""All28 current pages: source concurrency, native clipping and Chinese syllables."""
import html
import json
import os
from pathlib import Path
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1];ROUND=ROOT/'round82'
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
esc=lambda x:html.escape(str(x))
rel=lambda p:os.path.relpath(Path(p).resolve(),ROOT).replace('\\','/')
link=lambda p,t:f'<a href="{esc(rel(p))}">{esc(t)}</a>'
titles={'taohua':'三月桃花心中开','chishui':'四渡赤水出奇兵','yingshanhong':'映山红','jiewo':'借我 SATB'}
file=ROOT/'report-round82.html';assert not file.exists();assets=ROUND/'review-assets-v1';assets.mkdir(exist_ok=False)
pages=load(ROUND/'final-candidates-v1/results.json')['pages'];renders={(p['work'],p['page']):p for p in load(ROUND/'final-render-v1/results.json')['pages']};cards=[]
for p in pages:
    work,index=p['work'],p['page'];folder=f'{work}/page-{index:02}';ma=load(ROUND/'music-candidates-v1'/folder/'audit.json');la=load(Path(p['candidate']).with_name('audit.json'))
    im=Image.open(ROOT/'round72/pages'/folder/'source.png').convert('RGB');draw=ImageDraw.Draw(im)
    if ma['native_audit']:
        native=load(ma['native_audit'])
        for group in native['source_plan']['proposals']:
            for body in group['bodies']:
                x,y=body['head']['center'];w,h=body['head']['size'];draw.rectangle((x-w/2-4,y-h/2-4,x+w/2+4,y+h/2+4),outline='#bc6000',width=4)
    if ma['new_geometry']:
        for proof in ma['new_geometry']['new_note_proofs']:
            body=proof['source_body'];x,y=body['head']['center'];w,h=body['head']['size'];draw.rectangle((x-w/2-4,y-h/2-4,x+w/2+4,y+h/2+4),outline='#007a44',width=4)
    for r in la['additions']:
        q=r['source_box'];xx=[v[0]for v in q];yy=[v[1]for v in q];draw.rectangle((min(xx)-3,min(yy)-3,max(xx)+3,max(yy)+3),outline='#126aba',width=4)
    im.thumbnail((1400,2000));image=assets/f'{work}-{index:02}-source.png';im.save(image);render=renders[work,index]
    layouts=' · '.join(link(f['path'],f'排版{j+1}')for j,f in enumerate(render['files']))
    cards.append(f'''<article id="{work}-{index}"><h2>{esc(titles[work])} · 原第{index}页</h2><p>本轮源音乐变更 {len(ma['measure_changes'])} 小节；新增音符 {len(ma['new_notes'])}；新增歌词 {len(la['additions'])}。整页正确性尚未验收。</p><p>{link(p['candidate'],'最新候选MusicXML')} · {layouts} · {link(ROUND/'music-candidates-v1'/folder/'audit.json','源并发/原导出/候选变更依据')} · {link(Path(p['candidate']).with_name('audit.json'),'原字形与歌词音符关联')}</p><details><summary>原图与候选排版对照</summary><div class="compare"><figure><img src="{esc(rel(image))}" alt="原谱：橙色并发和弦组、绿色补回音、蓝色补回歌词"><figcaption>橙色：并发判断；绿色：补回音；蓝色：新增歌词。</figcaption></figure><figure><img src="{esc(rel(render['files'][0]['path']))}" alt="当前候选重新排版首页"><figcaption>文件可排版不证明整页音符、节奏和歌词正确。</figcaption></figure></div></details></article>''')
summary={'date':'2026-11-25','pages_tested':28,'source_chord_flag_groups':2,'source_changed_measures':2,'new_source_notes':2,'existing_event_changes':4,'existing_note_onset_changes':3,'existing_chord_status_changes':2,
    'new_source_lyric_nodes':3,'final_pitched_nodes':7184,'final_lyric_nodes':1213,'all_old_pitch_duration_voice_staff_expression_and_lyric_content_preserved':True,
    'selected_complete_source_voice_bars':11,'selected_written_events':93,'selected_pitched_notes':89,'actual_full_file_import_and_excerpt_midi_equal':True,'main_green_controls':16,
    'known45_lyric_edits':0,'expanded132_lyric_edits':1,'additional86_lyric_edits':0,'new_source_bar3_character_edits':0,'source_ocr_crop_views_verified':8,
    'ocr_views_are_correlated_not_calibrated_accuracy':True,'dark_ink_bounding_crops_do_not_assert_complete_glyph_pixel_retention':True,'raw_simultaneous_group_reviews_remaining':17,
    'whole_score_perfect_support_verified':False,'full_lyric_accuracy_verified':False,'all_original_requirements_met':False,'general_goal_complete':False,'report':str(file),'candidates':str(ROUND/'final-candidates-v1')}
(ROUND/'evaluation-summary-v1.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
text=f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>四份原谱28页：和弦误拆、末拍裁切与歌词补回 · 第82轮</title>
<style>body{{font:16px/1.65 system-ui,"Microsoft YaHei",sans-serif;max-width:1420px;margin:32px auto;padding:0 20px;color:#17202c;background:#f7f8fa}}h1{{line-height:1.3}}article,section{{background:white;padding:22px;margin:22px 0;border:1px solid #d8dee6;border-radius:8px}}a{{color:#135c9b;overflow-wrap:anywhere}}details{{margin:14px 0}}summary{{cursor:pointer;font-weight:600}}.compare{{display:grid;grid-template-columns:1fr 1fr;gap:14px}}figure{{margin:0;min-width:0}}img{{width:100%;height:auto}}figcaption{{font-size:13px}}.status{{color:#9d3612;font-weight:600}}@media(max-width:700px){{body{{padding:0 10px;margin-top:18px}}article,section{{padding:12px}}.compare{{grid-template-columns:1fr}}}}</style>
<h1>四份原谱28页：和弦并发与末拍漏音</h1><p>2026-11-25 · 第82轮</p><p class="status">四份谱全量音符、节奏、声部和歌词仍未通过完整验收。当前为逐页实验候选。</p>
<section><h2>修复发生在原导出器整理节奏之前</h2><p>《借我》第5页局部第6小节，本应在同一个四分音符拍点发声的Cb4/Eb4被当作两个顺序音。原导出严格整理节奏后，将Eb4从相对起点1推到2，再挤移后面的和弦，末尾Cb4/Eb4从相对起点3推到4并被4拍边界裁掉。原始检测和读数实际包含这两音。</p><p>现在按原图实际多个实心符头、唯一共用符干、无符尾写法、谱号和谱线音高，结合原模型同声部、同起点、同写法和紧邻x列，为原导出器提供明确的和弦标记。原细符干约束要求至少98.5%路径深于140、同时至少94%路径深于120且有实际端点，保留完整源字形/共同符干检查；擦断符干、不同声部、不同原起点或不同写法时不合并。该标记为来源约束的二值写入，不当作模型置信度。</p><p>整批28页找到两组符合规则的原和弦决策：《借我》修复时序并补回2音，《四渡赤水》第8页钢琴三音和弦修复1个漏标的chord。原导出器逐树精确回放作为对照，修正只改变对应两小节；再按原符号身份将最小差异转移到此前候选，已有音高修正、歌词、连奏/延音等表达保留。4个已有音符事件变化中，3个改回原拍点、2个改为和弦成员，存在重叠；时值和声部不改。原7182音保留，新增末拍2音，现7184音。</p><p>{link(ROUND/'native-flags-v1/results.json','28页源和弦判断')} · {link(ROUND/'native-replays-v1/results.json','原导出最小变化')} · {link(ROUND/'music-candidates-v1/results.json','与原有候选合并')} · {link(ROUND/'checkpoint-verification-v1.json','整批独立逆转及输入核验')}</p></section>
<section><h2>原图字形补回“不、言、而”</h2><p>音符和拍点修复后，“不、言、而”分别挂到小节相对起点1、2、3的和弦首节点，同拍附属音不重复带字。“而”来自先前读对的源字形；“不”在原行遗漏；“言”的原行分数偏低。只在实际改变的声乐小节、尚无歌词的音符列附近读取真实原图字形，不传入常用词或手抄文本。</p><p>原图完整字形边界和较深墨迹边界各裁两种白边视图，所有裁切内部像素原样保留，8份像素映射均逐像素核验。较深墨迹边界裁切不宣称保留整个浅色字形像素；“言”的宽裁切保留了言/信弱分歧，窄裁切的两个高分一致读数与原行“言”一致，候选才获得补证。不同高分字形冲突不覆盖，低分分歧完整保留。所有视图共享原图和模型，具有相关性，分数不是校准正确率；擦掉原图“不”后不能靠词组恢复。</p><p>原1210个歌词节点不变，新增3个，共1213个。45/132/86字既有开发控制差错为0/1/0，132字中的“来/米”仍未解决；新小节3字核对0错，与旧控制重叠未统计，不能相加成整谱准确率。歌词的完整延长范围、多段歌词和未进入现有OCR基线的源字仍未验收。</p><p>{link(ROUND/'vacant-lyric-rows-v1/results.json','全部局部字形重读及读数')} · {link(ROUND/'lyric-evaluation-v1.json','实际XML歌词检查')} · {link(ROUND/'isolated-lyric-controls-v3/results.json','原字形与擦除反例')} · {link(ROUND/'final-lyrics-controls-v1/results.json','同时发声和弦歌词归属')}</p></section>
<section><h2>完整小节与实际播放复核</h2><p>本轮两处完整声部小节包括《借我》的单音Cb4后接3个Cb4/Eb4四分和弦，以及《四渡赤水》的八分休止后两组D5/F5/Bb5十六分和弦、两组相同八分和弦。原图参考在代码/首批音乐结果封存后转录，先前看过片段，属于开发控制。新版11个选定完整声部小节93个书写事件、89个有音高音符，在实际XML、Music21整页导入及真实片段MIDI中均与源参考一致。</p><p>这些局部一致性不能证明全页/全谱演奏表达正确。提取《借我》片段时，原有上一小节延入的连奏终点没有起点，导入器发出未配对slur警告；原文件表达不因此删改，跨小节曲线完整性仍待核对。播放器默认提前1 tick关音。</p><p>{link(ROUND/'changed-source-bars-v1/inventory.json','两处原图完整小节')} · {link(ROUND/'complete-bar-source-reference-v1.json','独立源转录')} · {link(ROUND/'source-bars-import-midi-v1/results.json','11个完整声部小节导入/MIDI')} · {link(ROUND/'source-bars-import-midi-v1/jiewo-05-p2-m6/actual-excerpt.mid','借我修正后的片段MIDI')}</p></section>
<section><h2>仍需继续解决</h2><p>原同拍同列候选中还有17组未满足完整源证据，不能称为17处已证实错误。源分割没有发现的真音符、漏掉的和弦成员、加线音高、跨谱表声部归属及不同原预测拍点的真实同时发声组仍需检查。四本完整总谱跨页合并、全量汉字/多段歌词/一字多音、原自由华彩51/51和未知连音要求均未完成。16项本轮控制和28页结构/逆转性/39页排版通过，目标继续。</p><p>{link(ROUND/'unresolved-source-chord-decision-groups-v1.json','17组未决同拍候选')} · {link(ROOT/'report-round81.html','上一轮证据与未决范围')} · {link(ROUND/'evaluation-summary-v1.json','机器摘要')}</p></section>
{''.join(cards)}</html>'''
file.write_text(text,encoding='utf-8');print(json.dumps(summary,ensure_ascii=False,indent=2))
