"""Publish local verified candidates and preserve unfulfilled original scope."""
import hashlib
import json
import shutil
import zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];ROUND=ROOT/'round82'
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
v=load(ROUND/'checkpoint-verification-v1.json');browser=load(ROUND/'report-preview-verification-v1.json');summary=load(ROUND/'evaluation-summary-v1.json')
assert v['final_pitched_nodes']==7184 and v['final_lyric_nodes']==1213 and v['actual_full_file_import_and_excerpt_midi_equal']
assert browser['articles']==28 and browser['images']==56 and not any(browser[k]for k in ['brokenImages','missingFiles','overflow','mobileOverflow'])
backup=ROUND/'previous-root-entrypoints';backup.mkdir(exist_ok=False)
for name in ['README.md','report.html','evaluation-summary.json']:shutil.copy2(ROOT/name,backup/name)
header='''## 当前实验入口：原导出和弦并发、末拍裁切与源歌词（第82轮，2026-11-25）

28页同一规则找到2组漏标和弦：实际多个实心符头/共同符干/无符尾或实际符梁、谱号/测量音高，加上原读数同声部/同起点/同写法/紧邻x列，先修正原写出器的chord决策，再整理节奏。细符干完整路径深于140且至少94%深于120，保留完整墨迹约束。擦断符干、不同声部/起点/写法时拒绝。

《借我》第5页局部第6小节的Cb4/Eb4不再误拆，原被推到小节相对起点4并裁掉的末拍2音恢复。《四渡赤水》第8页修复一个三音和弦成员。先证明原写出器旧树精确回放，确认只有对应2小节改变，再按来源身份转移最小差异到此前候选。4个已有事件变化中3音起点、2音chord状态变化（有重叠）；已有音高、时值、声部、歌词与其他表达保留，原7182音加2音，现7184音。

原图字形重读补回“不、言、而”，挂到修正后的三个和弦首音。原1210个歌词保持，现1213个；8份裁切内部像素/白边映射核验通过，窄墨迹边界裁切不宣称保留整个浅色字形。宽裁切“言/信”弱分歧保留，窄裁切两次高分一致“言”与原行一致，才补证；共享原图/模型的分数不是正确率。擦除“不”原字形后不补。

新增2个完整声部小节、连同之前9个，共11个选定完整声部小节93个书写事件/89音，通过XML、Music21整页导入及片段MIDI开发控制。片段上一小节延入的slur终点警告保留，不宣称表达完整。16项新控制通过，28页结构/可逆性/旧输入及39页排版核验通过。45/132/86字控制差错仍0/1/0，新小节3字0错，重叠未计为全谱准确率。

仍有17组未满足完整证据的原同拍候选，以及全量音符/节奏/歌词、多段歌词/一字多音、跨页声部/完整四本和原自由华彩51/51/未知连音要求未验收；目标继续。当前为逐页候选，全部旧版和失败记录保留。

[最新28页对照](report-round82.html) · [11个完整声部小节/MIDI](round82/source-bars-import-midi-v1/results.json) · [实际歌词检查](round82/lyric-evaluation-v1.json) · [全批核验](round82/checkpoint-verification-v1.json) · [候选谱包](round82/omr-candidates-round82-v1.zip) · [后续交接](round82/HANDOFF.json) · [上一轮](report-round81.html)

---

'''
(ROOT/'README.md').write_text(header+(backup/'README.md').read_text(encoding='utf-8'),encoding='utf-8')
shutil.copy2(ROOT/'report-round82.html',ROOT/'report.html');shutil.copy2(ROUND/'evaluation-summary-v1.json',ROOT/'evaluation-summary.json')
archive=ROUND/'omr-candidates-round82-v1.zip';assert not archive.exists()
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED)as z:
    z.writestr('README.txt','第82轮逐页实验候选，四份原谱共28页，尚未合并为已验收的完整四本。\n本轮修复2组源和弦漏标，恢复借我末拍2音及正确拍点，补回不/言/而3个歌词。原音高/时值/声部/歌词保持，4个已有事件的拍点/chord状态按源修正。\n11个选定完整声部小节93事件/89音通过原图、导入及片段MIDI开发控制，不代表全谱正确。\n仍有全量音符/节奏/声部/歌词/多段歌词/一字多音/跨页和原自由华彩要求未完成。\n目录taohua=三月桃花心中开4页；chishui=四渡赤水8页；yingshanhong=映山红6页；jiewo=借我10页。\n')
    for p in load(ROUND/'final-candidates-v1/results.json')['pages']:
        file=Path(p['candidate']);assert sha(file)==p['candidate_sha256'];z.write(file,f"{p['work']}/page-{p['page']:02}.musicxml")
    for name in ['evaluation-summary-v1.json','checkpoint-verification-v1.json','lyric-evaluation-v1.json']:z.write(ROUND/name,name)
with zipfile.ZipFile(archive)as z:assert z.testzip()is None and sum(n.endswith('.musicxml')for n in z.namelist())==28
handoff={'date':'2026-11-25','goal':'解决通用问题','status':'active','previous_turn_classification':'progress','no_live_jobs':True,
    'report':str(ROOT/'report-round82.html'),'candidates':str(ROUND/'final-candidates-v1'),'candidate_zip':str(archive),'verification':str(ROUND/'checkpoint-verification-v1.json'),'results':summary,
    'owning_code':['source_native_chord_flags.py','native_source_replay.py','transfer_native_delta.py','current_source_ownership.py','source_vacant_attack_lyrics.py','copisteria_current_lyrics.py','export_current_lyrics.py'],
    'implementation':'Source native decision plan for all28 produces2 groups: chishui p8 native staff2 bar3 sym400 F5 false .3105 -> chord (with native D5/Bb5); jiewo p5 staff7 bar0 sym54 Eb4 false .4845 -> chord (native82 Cb4 root). Original writer exact replay; only source-owned local measures change. transfer_native_delta copies existing refined nodes by composed original owner and synchronizes only changed chord/stem/beam fields; owning native skeleton changes timing. It validates new bodies, values, clef/pitch, same-height alteration context/no detected sign plus source-token group before adding246/160.',
    'provenance':'current_source_ownership.py composes original owner rows through round74 removal then78/79/80/81 insertions, then82 transfer lineage. Recovered independently segmented heads get stable synthetic negative symbol IDs with actual source boxes and provenance flag; original source writer identity never claimed for them. round82 added native160/246 have actual native IDs. Reuse this adapter for later source lyric planning; do not zip with original provenance.',
    'lyric_details':'vacant-lyric-rows-v1 uses raw full glyph groups and darker-ink bounding proposals to crop ORIGINAL untouched pixels at two white pad sizes.8 views for2 reread glyphs. 不 raw full high; 言 broad view言 .861/信 .524 disagreement retained, narrow dark bounds both言 .991/.957 and original source行言 .707 corroborate. No high-score conflicting view can pass. Core crop explicitly not full-glyph pixel preservation claim. 而 existing .984 source reading uses new native160/246 root; old raw row had no place to attach. Existing1210 lyric nodes exact;3 additions. Full lyric error still来/米 in yingshanhongp2.',
    'controls':'16 checks across native-flags-controls-v2(6), native-replay-controls-v1(1),current-transfer-controls-v1(3),current-lyric-plan-controls-v2(1),isolated-lyric-controls-v3(3),final-lyrics-controls-v1(2). Extended native flag and source-lyric tests retained under *_v2.py; earlier frozen test files restored byte-identically (LF) after extension. Inference files were unchanged.',
    'verification_limits':'All11 selected source voice bars93 written events89 pitched notes match final XML, Music21 full-file import and actual excerpt/reference MIDI. All are development controls and do not establish full score accuracy. Slur stop on first jiewo excerpt note has preceding-bar start outside excerpt; actual importer warning retained. Do not remove document expressions to silence excerpt warning.',
    'next':['Investigate remaining actual source positions from round79 review7 taohua p4 missing chord member,27 yingshanhong p5 ledger pitch,28 jiewo p5 missing detector/token,30 jiewo p6 missing token. Prior review29 jiewo p5 was fixed this round;15 chishui p4 fixed round81;26 E#3 fixedround80.',
        'Inspect unresolved-source-chord-decision-groups-v1.json:17 groups, stages14 not_one_supported_filled_chord_column,1 original_vertical_envelope_not_explained,1 independent_staff_ruler_unproved,1 unique_actual_common_stem_not_proved. They are raw same-onset hypotheses, NOT certified errors. Actual concurrency can have wrong model onsets, opposite stems or different x; require new source proof, never globally coalesce.',
        'Continue entire source-head coverage, including symbols absent from independent segmentation; raw proximity does not prove pitch/voice/timing. New native restored group may cover one formerly fused head hypothesis but coverage not rescored this round.',
        'Full source Chinese text/rows, 来米 ambiguity, verses/roles/melisma and cross-page/condensed parts remain. Existing page outputs not reconciled accepted four books. A truly reusable single-command end-to-end new-PDF pipeline and original free cadenza51/51/unknown-tuplet requirements remain incomplete. Do not declare perfect from schema/render/candidate counts or local controls.'],
    'preserve':['all original4 PDFs and first predictions','old292 owning inputs and rounds78-81 seals','frozen-before-new-bar-transcription-v1 original source refs excluded from inference','native before/after trees and source proof identities','isolated-lyric-controls-v1 failure from broadcrop言/信,controls-v2 success,controls-v3 erasedglyph','current-lyric-plan-controls-v1 failed import before stage fix','original frozen tests and extended *_v2.py files','all source reference and score candidates'],
    'all_original_requirements_met':False,'whole_score_perfect_support_verified':False,'full_lyric_accuracy_verified':False}
(ROUND/'HANDOFF.json').write_text(json.dumps(handoff,ensure_ascii=False,indent=2),encoding='utf-8')
seal=ROUND/'checkpoint-files-v1.json';assert not seal.exists();files=sorted(p for p in ROUND.rglob('*')if p.is_file()and p!=seal)+[ROOT/'report-round82.html']
seal.write_text(json.dumps([{'path':str(p.resolve()),'sha256':sha(p)}for p in files],indent=2));assert all(sha(r['path'])==r['sha256']for r in load(seal))
print(json.dumps({'published_report':str(ROOT/'report-round82.html'),'sealed_files':len(files),'archive':str(archive),'whole_score_perfect_support_verified':False},ensure_ascii=False,indent=2))
