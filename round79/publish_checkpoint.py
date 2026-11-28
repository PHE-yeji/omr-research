"""Publish local review checkpoint only after evidence checks; no external writes."""
import hashlib
import json
import shutil
import zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];ROUND=ROOT/'round79'
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
summary=load(ROUND/'evaluation-summary-v2.json');verification=load(ROUND/'checkpoint-verification-v2.json');browser=load(ROUND/'report-preview-verification-v2.json')
assert verification['final_pitched_nodes']==7179 and verification['final_lyric_nodes']==1210
assert browser['articles']==28 and browser['images']==56 and not browser['brokenImages']and not browser['missingFiles']and not browser['overflow']and not browser['mobileOverflow']
backup=ROUND/'previous-root-entrypoints';backup.mkdir(exist_ok=False)
for name in ['README.md','report.html','evaluation-summary.json']:shutil.copy2(ROOT/name,backup/name)
header='''## 当前实验入口：跨谱漏音恢复、实际符梁与误延音修正（第79轮，2026-11-25）

同一源证据规则扫过四份原谱28页，新增7个有实际符头、符干/符梁、谱号/谱线音高、独立识别token、局部检测与等时值内部空缺支持的音符，涉及《四渡赤水》《映山红》《借我》。原7172音的音高、时值、起点及声部保持，共7179音；实际连续源符梁支持13处节点修正。新增“乌江天险”的“江”，原1209个歌词保持，共1210个。

真实MIDI对比发现首轮漏掉中间F4后误将前后D4视为延音，补音本身仍未修复发声合并。原图弧线和三个连续同声部源音符支持改回连奏，1对误延音已修正；失败初版/MIDI保留。7个完整受影响声部小节57个事件（55个有音高音符、2个休止符），最终XML、Music21整页导入及片段MIDI与原图手抄参考一致。均是开发控制，其他声部和完整演奏表达未验收。26项新回归/擦除反例通过。

既有45/132/86字控制差错为0/1/0；改变的三个声乐小节另核对12字0错，重叠未计为额外准确率。“来/米”仍有分歧；全部歌词、多段歌词、一字多音范围、跨页/压缩声部与原自由华彩51/51仍未完全验收。31处强疑点中17为非符头、7补回、7处实际音符归属等仍待核对；原211个待核对假设余204个，并非204处已证实漏音。

当前为28份逐页候选，四本完整总谱尚未完成验收，也不保证任意新PDF完美。旧输入及首轮结果保留，目标继续。

[最新28页对照](report-round79.html) · [完整7小节导入及MIDI](round79/complete-bar-import-midi-v2/results.json) · [实际歌词检查](round79/lyric-evaluation-v1.json) · [整批核验](round79/checkpoint-verification-v2.json) · [本地候选包](round79/omr-candidates-round79-v2.zip) · [后续交接](round79/HANDOFF.json) · [上一轮](report-round78.html)

---

'''
(ROOT/'README.md').write_text(header+(backup/'README.md').read_text(encoding='utf-8'),encoding='utf-8')
shutil.copy2(ROOT/'report-round79.html',ROOT/'report.html');shutil.copy2(ROUND/'evaluation-summary-v2.json',ROOT/'evaluation-summary.json')
readme='''第79轮逐页实验候选，2026-11-25。
四份原PDF共28页；MusicXML按原页存放，尚未合并为已验收的完整四本总谱。
三月桃花心中开(taohua):4页；四渡赤水(chishui):8页；映山红(yingshanhong):6页；借我(jiewo):10页。
本轮补7音、13处符梁节点、1对误延音分类、1个歌词“江”。
7个完整声部小节的57事件/55音经过原图转录、导入及片段MIDI控制。
仍有音符/声部/节奏/歌词/多段歌词/一字多音/跨页结构问题；不能作为全谱完美或任意谱通用准确率的证明。
这些是用于继续检查和开发的候选文件。原PDF和前版未覆盖。
源代码及逐项证据位于同级研究项目round79；可打开report-round79.html检查全部原谱对照。
'''
archive=ROUND/'omr-candidates-round79-v2.zip';assert not archive.exists()
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED)as z:
    z.writestr('README.txt',readme)
    for p in load(ROUND/'final-candidates-v2/results.json')['pages']:
        file=Path(p['candidate']);assert sha(file)==p['candidate_sha256'];z.write(file,f"{p['work']}/page-{p['page']:02}.musicxml")
    for name in ['evaluation-summary-v2.json','checkpoint-verification-v2.json','lyric-evaluation-v1.json']:z.write(ROUND/name,name)
with zipfile.ZipFile(archive)as z:assert z.testzip()is None and sum(n.endswith('.musicxml')for n in z.namelist())==28
handoff={'date':'2026-11-25','goal':'解决通用问题','status':'active','previous_turn_classification':'progress','report':str(ROOT/'report-round79.html'),'candidates':str(ROUND/'final-candidates-v2'),
    'candidate_zip':str(archive),'verification':str(ROUND/'checkpoint-verification-v2.json'),'no_live_jobs':True,'results':summary,
    'next':['Resolve seven remaining actual-note source positions from strong-source-review-v1 classification: taohua p4 chord, chishui p4 chord cluster, yingshanhong p4 explicit sharp and p5 ledger pitch, jiewo p5 two distinct issues and p6 missing homr token; these sites are not certified missing-note counts',
        'Trace all remaining204 independent segmentation hypotheses, include heads missed by segmentation; pixel proximity is not pitch/voice/timing proof',
        'Resolve 来/米 disagreement and audit entire source lyric text, rows never admitted to OCR, verses, punctuation, one-character multi-note ranges and performer identities',
        'Reconcile cross-page/condensed parts and assemble four complete books with full source references; current files are page candidates',
        'Continue original cadenza51/51 no missing note and free-time/unknown-tuplet requirements'],
    'owning_code':['source_missing_beamed.py','export_missing_beamed.py','source_beam_repair.py','export_recovered_lyrics.py','source_restored_slur.py'],
    'source_reference':'complete-bar-source-reference-v1.json','source_reference_freeze':'frozen-before-complete-bar-transcription-v1.json',
    'failed_versions_retained':['complete-bar-import-midi-v1 (real false-tie MIDI failure)','music-recovery-v1 (no final beams/lyrics)','final-candidates-v1 (false native D4 tie still present)','beamed-controls-v1 exception before results','recovered-lyric-controls-v1 exception before results','restored-slur-controls-v1 exception before results'],
    'all_original_requirements_met':False,'whole_score_perfect_support_verified':False,'full_lyric_accuracy_verified':False}
(ROUND/'HANDOFF.json').write_text(json.dumps(handoff,ensure_ascii=False,indent=2),encoding='utf-8')
seal=ROUND/'checkpoint-files-v2.json';assert not seal.exists();files=sorted(p for p in ROUND.rglob('*')if p.is_file()and p!=seal)+[ROOT/'report-round79.html']
seal.write_text(json.dumps([{'path':str(p.resolve()),'sha256':sha(p)}for p in files],indent=2))
assert all(sha(p['path'])==p['sha256']for p in load(seal))
print(json.dumps({'published_report':str(ROOT/'report-round79.html'),'sealed_files':len(files),'archive':str(archive),'archive_bytes':archive.stat().st_size,'whole_score_perfect_support_verified':False},ensure_ascii=False,indent=2))
