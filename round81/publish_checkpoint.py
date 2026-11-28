"""Publish verified source chord candidates while keeping general goal active."""
import hashlib
import json
import shutil
import zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];ROUND=ROOT/'round81'
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
v=load(ROUND/'checkpoint-verification-v2.json');b=load(ROUND/'report-preview-verification-v2.json');summary=load(ROUND/'evaluation-summary-v2.json')
assert v['final_pitched_nodes']==7182 and v['final_lyric_nodes']==1210 and v['actual_full_file_import_and_excerpt_midi_equal']
assert b['articles']==28 and b['images']==56 and not any(b[k]for k in ['brokenImages','missingFiles','overflow','mobileOverflow'])
backup=ROUND/'previous-root-entrypoints';backup.mkdir(exist_ok=False)
for name in ['README.md','report.html','evaluation-summary.json']:shutil.copy2(ROOT/name,backup/name)
header='''## 当前实验入口：融合符头、同拍和弦及首节点符梁（第81轮，2026-11-25）

原图融合符头中心不能当作单音音高。《四渡赤水》第4页钢琴上谱表局部第1小节，实际A4/C5两实心符头共用一根符干。通用字形、完整墨迹/共同符干、各自测量音高、完整局部检测视图、独立token与实际邻接符梁共同约束，替代一个1/4拍内部空缺，两音同在小节相对起点3/4，不变为顺序两音。28页只新增此1组2音；原7180音的音高/时值/起点/声部和1210个歌词保持，现7182音。

真实MIDI发现第一版符梁挂到和弦附属节点会让导入器丢音，已改挂和弦首MusicXML节点，修正2处符梁节点。新增完整上谱表小节9个事件/8音通过原图、Music21整页导入和片段MIDI对比。校验器改用实际小节Voice容器，复核此前8个控制小节；现9个选定声部小节73事件/70音全部一致，均为开发控制，不代表全谱准确率。11项主流程控制通过。

《借我》第5页另一处末拍漏音已追到原导出链路：一个本应同时发声的音未标chord，严格节奏整理将小节相对起点1推到2（小节开始为0），后续挤移，末尾两音推到起点4后被4拍边界裁掉。原回放树精确一致，尚未修复该页。原图细符干有少量灰行；完整140阈值路径+至少94%深于120的实际路径实验及反例通过4项，尚未接入候选。

28页结构/可逆性/源证据和39个排版页通过。全量歌词、来/米、多段歌词/一字多音、跨页/压缩声部、四本完整总谱及原自由华彩51/51/未知连音要求仍未全部验收；目标继续。失败导出、失败MIDI、失败假设、原图和旧输入保持。

[最新28页对照](report-round81.html) · [9个完整声部小节/MIDI](round81/source-bars-import-midi-v3/results.json) · [全批核验](round81/checkpoint-verification-v2.json) · [候选谱包](round81/omr-candidates-round81-v2.zip) · [后续交接](round81/HANDOFF.json) · [上一轮](report-round80.html)

---

'''
(ROOT/'README.md').write_text(header+(backup/'README.md').read_text(encoding='utf-8'),encoding='utf-8')
shutil.copy2(ROOT/'report-round81.html',ROOT/'report.html');shutil.copy2(ROUND/'evaluation-summary-v2.json',ROOT/'evaluation-summary.json')
archive=ROUND/'omr-candidates-round81-v2.zip';assert not archive.exists()
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED)as z:
    z.writestr('README.txt','第81轮逐页实验候选，四份原谱共28页，尚未合并为已验收完整四本。\n本轮恢复1组A4/C5同时发声的十六分和弦，共2音；和弦符梁挂到首节点，已有歌词保持。\n9个选定完整声部小节73书写事件/70音通过原图、导入及片段MIDI开发控制，不代表全谱正确。\n仍有音符、节奏、声部、歌词、多段歌词、一字多音、跨页及原自由华彩要求未完成。\n目录taohua=三月桃花心中开4页，chishui=四渡赤水8页，yingshanhong=映山红6页，jiewo=借我10页。\n')
    for p in load(ROUND/'final-candidates-v2/results.json')['pages']:
        f=Path(p['candidate']);assert sha(f)==p['candidate_sha256'];z.write(f,f"{p['work']}/page-{p['page']:02}.musicxml")
    for name in ['evaluation-summary-v2.json','checkpoint-verification-v2.json']:z.write(ROUND/name,name)
with zipfile.ZipFile(archive)as z:assert z.testzip()is None and sum(n.endswith('.musicxml')for n in z.namelist())==28
handoff={'date':'2026-11-25','goal':'解决通用问题','status':'active','previous_turn_classification':'progress','no_live_jobs':True,
    'report':str(ROOT/'report-round81.html'),'candidates':str(ROUND/'final-candidates-v2'),'candidate_zip':str(archive),'verification':str(ROUND/'checkpoint-verification-v2.json'),'results':summary,
    'owning_code':['source_chord_gap.py','export_chord_gap.py','source_chord_beams_v2.py'],
    'provenance':'source_chord_gap composes filtered original source owners through round74 removal, round78 insertion, round79 insertion, round80 insertion. Native ownership None for recovered notes. For next phase also compose round81 music lineage; lyric/beam stages never change note count.',
    'verification_notes':'verify_complete_bar.py failed because getContextByClass Voice reaches sibling staff5 for a direct single-voice staff. verify_source_bars fixed actual-container selection; v2 then exposed real MIDI loss from our beam on a chord member. source_chord_beams_v2 walks to chord first node; finalv2 + verify_source_bars_v3 pass all9 source controls. Do not use the older voice-context test as general proof.',
    'next':['Prioritize generic native chord-flag repair for jiewo p5 before strict rhythm decode/clipping. Exact diagnostic: native-jiewo-p5-suppression-trace-v1.json proves original writer replay. Native staff7/bar0/part2 local m6: sym82 Cb4 x585.15 and54 Eb4 x585.2 both chordFalse with raw onset1; sym372 Cb4 x482 onset0; sym159/57 Cb4/Eb4 x682 onset2; sym246/160 Cb4/Eb4 x777 onset3. Strict _voices treats54 sequential:54 onset2,159 onset3,246 onset4; _chop(cut4) drops246/160. Current source says4 quarter attacks (first Cb4, then three Cb4/Eb4 chords). Do not simply append to full bar.',
        'Generic candidate discovery should group raw same staff/bar/voice/onset/duration and tightly aligned x notes, require positive image-only multiple filled bodies/shared stem and measured clef/pitches, then correct missing chord flags before native writer. No score name, expected counts or manual reference input. Already valid one-root chord groups should stay. Opposite stems/voices, duplicate heads and inconsistent values must reject.',
        'Source common-stem obstacle now diagnosed/prototyped: original round68 reader saw0 stems at native82/54 despite two positive bodies. Actual min 3-column stem at x593 has isolated rows over120, but continuous below140. source_faint_stem.py requires >=.985 path below140 AND >=.94 below120, observed end; source_filled_faint_stem_cluster.py otherwise exact round68 reader. faint-stem-controls-v2 has4 green checks (actual quarter cluster, erased stem reject, gray-only stripe reject, previous dark sixteenth cluster retained). Not integrated into any candidate yet. Earlier source_complete_common_stem.py merely filtering shared groups failed because groups empty; retain as failed hypothesis.',
        'Rerun native writer on source-proved flags with exact original replay as control; capture symbol IDs, compare structural/music delta, and transfer only source-supported chord/clock/restored-node changes into current refined candidate, preserving existing pitch corrections and lyrics by ownership. Check source last246/160 actual pitch/value/clef and text ownership. May recover 不/而 after music but must read original glyph/OCR, never copy text from a manual reference.',
        'Other remaining scalar sites: prior review7 taohua p4 chord member,27 yingshanhong p5 ledger pitch,28 jiewo p5 missing detector/token,30 jiewo p6 token absent. Source coverage is not pitch/rhythm accuracy.',
        'Full objective unchanged: entire four books all notes/rhythm/source text/roles/verses/melismas/cross-page identities, plus original free cadenza51/51 and unknown tuplets; page candidates are not accepted books'],
    'preserve':['all original PDFs/first predictions/old292 inputs and rounds78-80 seals','frozen-before-bar-transcription-v1 (initial output/code before source bar reference, not blind)','final-candidates-v1 (wrong chord beam owner)','source-bars-import-midi-v2/chishui-04-p3-m1 actual wrong MIDI only F4','failed shared-stem-controls-v1 and source_complete_common_stem hypothesis','all current source reference/evaluation versions'],
    'all_original_requirements_met':False,'whole_score_perfect_support_verified':False,'full_lyric_accuracy_verified':False}
(ROUND/'HANDOFF.json').write_text(json.dumps(handoff,ensure_ascii=False,indent=2),encoding='utf-8')
seal=ROUND/'checkpoint-files-v2.json';assert not seal.exists();files=sorted(p for p in ROUND.rglob('*')if p.is_file()and p!=seal)+[ROOT/'report-round81.html']
seal.write_text(json.dumps([{'path':str(p.resolve()),'sha256':sha(p)}for p in files],indent=2));assert all(sha(r['path'])==r['sha256']for r in load(seal))
print(json.dumps({'published_report':str(ROOT/'report-round81.html'),'sealed_files':len(files),'archive':str(archive),'whole_score_perfect_support_verified':False},ensure_ascii=False,indent=2))
