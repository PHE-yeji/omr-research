"""Publish verified local candidates; leave the full general objective active."""
import hashlib
import json
import shutil
import zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];ROUND=ROOT/'round80'
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
verify=load(ROUND/'checkpoint-verification-v1.json');browser=load(ROUND/'report-preview-verification-v1.json');summary=load(ROUND/'evaluation-summary-v1.json')
assert verify['final_pitched_nodes']==7180 and verify['final_lyric_nodes']==1210 and verify['actual_full_file_import_and_excerpt_midi_equal']
assert browser['articles']==28 and browser['images']==56 and not any(browser[k]for k in ['brokenImages','missingFiles','overflow','mobileOverflow'])
backup=ROUND/'previous-root-entrypoints';backup.mkdir(exist_ok=False)
for f in ['README.md','report.html','evaluation-summary.json']:shutil.copy2(ROOT/f,backup/f)
header='''## 当前实验入口：实际临时升号约束的漏音恢复（第80轮，2026-11-25）

同一规则扫过全部28页，补回《映山红》第4页低音局部第15小节缺失的E♯3十六分音符。通用字形、既有扫描CNN和原检测的同一个实际升号须一致，另由独立token、符头/符干/双符梁、五线音高、实际谱号和恰好1/4拍内部空缺支持。源升号擦除即拒绝，不按调号或参考填音；打印明确升号，2处符梁节点按原图连续连接修正。

该完整低音小节7音的XML、Music21整页导入和真实片段MIDI与独立原图转录一致；这是局部开发控制。原7179音的音高、时值、起点/声部和1210个歌词保持，现7180音。4项新控制通过，28页格式/可逆性/来源与39个排版页检查通过。

曾在工作说明中误疑五/六升号输出分歧；直接核查原图、keySig_5s和XML后确认均为五升号，无需改调号。源参考v1的误判元数据由v2纠正，抄录音符时值未改变。原图、旧候选及失败记录保留。

两处融合符头获得实际多实心符头/共同符干证据，尚未完成和弦归属/拍点修复。全量歌词、来/米、声部/多段歌词/一字多音、跨页完整四本与自由华彩51/51仍未验收。目标继续，当前仍是逐页实验候选。

[最新28页对照](report-round80.html) · [完整低音小节/MIDI](round80/complete-bar-import-midi-v2/results.json) · [全批核验](round80/checkpoint-verification-v1.json) · [候选谱包](round80/omr-candidates-round80-v1.zip) · [后续交接](round80/HANDOFF.json) · [上一轮](report-round79.html)

---

'''
(ROOT/'README.md').write_text(header+(backup/'README.md').read_text(encoding='utf-8'),encoding='utf-8')
shutil.copy2(ROOT/'report-round80.html',ROOT/'report.html');shutil.copy2(ROUND/'evaluation-summary-v1.json',ROOT/'evaluation-summary.json')
archive=ROUND/'omr-candidates-round80-v1.zip';assert not archive.exists()
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED)as z:
    z.writestr('README.txt','第80轮逐页实验候选：四份原谱28页，尚未合并为已验收的四本完整总谱。\n本轮补回带明确升号的E#3，7音完整低音小节通过原图/导入/片段MIDI对比。\n原有7179音的音高/时值/起点/声部与1210个歌词保持；2处符梁节点按原图修正。\n仍有歌词、音符/节奏/声部、跨页和原自由华彩要求未完成，不能称完美支持。\n目录taohua=三月桃花心中开4页，chishui=四渡赤水8页，yingshanhong=映山红6页，jiewo=借我10页。\n')
    for p in load(ROUND/'final-candidates-v1/results.json')['pages']:
        f=Path(p['candidate']);assert sha(f)==p['candidate_sha256'];z.write(f,f"{p['work']}/page-{p['page']:02}.musicxml")
    for f in ['evaluation-summary-v1.json','checkpoint-verification-v1.json']:z.write(ROUND/f,f)
with zipfile.ZipFile(archive)as z:assert z.testzip()is None and sum(p.endswith('.musicxml')for p in z.namelist())==28
handoff={'date':'2026-11-25','goal':'解决通用问题','status':'active','previous_turn_classification':'progress','no_live_jobs':True,
    'report':str(ROOT/'report-round80.html'),'candidates':str(ROUND/'final-candidates-v1'),'candidate_zip':str(archive),'verification':str(ROUND/'checkpoint-verification-v1.json'),'results':summary,
    'new_rules':'Actual explicit accidental requires existing experiment3 scan-window CNN contract + generic-font shape + owning detector mark overlap + homr token; all old source clef/pitch/value/exact forward gap requirements stay. Current provenance composed through rounds74,78,79. No manual reference input.',
    'key_correction':'Earlier commentary and source-reference-v1 metadata wrongly suspected five/six key discrepancy. Actual XML key5 from local m9 and keySig_5s/source all agree. Refv2 corrects metadata only, pitch/duration transcription unchanged.',
    'remaining_source_diagnosis':'round80/remaining-source-shapes-v1.json: unchanged round68 filled cluster reader accepts source clusters at prior review15 chishui p4 and29 jiewo p5. Their score ownership/timing has not been repaired. Other four remaining actual source positions need more evidence.',
    'next':['First inspect accepted source cluster15 chishui p4: native part3 local m1 has exact1/4 forward after F4/A4 chord; actual source merged blob has >=2 filled bodies/common stem and crop18 has two note_16th detections. Derive pitches individually, do not use B4 merged centroid. No expected count in inference.',
        'Inspect source cluster29 jiewo p5: two quarter detections at same column suppressed from native exporter; no simple forward in current target voice. Map full source bar and raw detector/reading before assigning part/voice/clock. Do not append into already full measure.',
        'Remaining scalar review sites7 taohua p4 missing chord member,27 yingshanhong p5 ledger pitch,28 jiewo p5 detection/token gap,30 jiewo p6 independent token absent. Already recovered review26 E#3.',
        'Preserve all previous scope: entire four books full notes/rhythm/lyrics/verses/melismas/cross-page roles and original free cadenza51/51 requirements; page candidates are not accepted books'],
    'owning_code':['source_explicit_gap.py','explicit_accidental_evidence.py','export_explicit_gap.py','source_explicit_beams.py'],
    'preserve':['round79 checkpoint525 files','round80 first source crop with wrong bar index (not recommended; corrected-v2 is owning crop)','source-reference-v1 incorrect key-discrepancy metadata superseded byv2','first controls and all old inputs'],
    'all_original_requirements_met':False,'whole_score_perfect_support_verified':False,'full_lyric_accuracy_verified':False}
(ROUND/'HANDOFF.json').write_text(json.dumps(handoff,ensure_ascii=False,indent=2),encoding='utf-8')
seal=ROUND/'checkpoint-files-v1.json';assert not seal.exists();files=sorted(p for p in ROUND.rglob('*')if p.is_file()and p!=seal)+[ROOT/'report-round80.html']
seal.write_text(json.dumps([{'path':str(p.resolve()),'sha256':sha(p)}for p in files],indent=2));assert all(sha(r['path'])==r['sha256']for r in load(seal))
print(json.dumps({'published_report':str(ROOT/'report-round80.html'),'sealed_files':len(files),'archive':str(archive),'whole_score_perfect_support_verified':False},ensure_ascii=False,indent=2))
