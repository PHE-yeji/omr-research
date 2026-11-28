"""Verify current files and preserve old entrypoints before pointing to Round84."""
import hashlib
import json
import shutil
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

from lxml import etree

R=Path(__file__).resolve().parent;ROOT=R.parent
sys.path[:0]=[str(ROOT/'round9'),str(ROOT/'round73')]
from run_checks import schema
from copisteria_replay import reading
from source_staff_context import repair

load=lambda p:json.loads(p.read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

rows=load(R/'final-candidates-v3/results.json')['pages']
assert len(rows)==28
assert sum(bool(r['changes'])for r in rows)==7
validator=schema();notes=0;lyrics=0;unchanged=0;reversible=0
for row in rows:
    path=Path(row['candidate']);oldpath=Path(row['source'])
    assert sha(path)==row['candidate_sha256']and sha(oldpath)==row['source_sha256']
    assert validator.validate(etree.parse(str(path))),list(validator.error_log)
    old=ET.parse(oldpath).getroot();new=ET.parse(path).getroot()
    assert [ET.tostring(n)for n in old.findall('.//note')]==[ET.tostring(n)for n in new.findall('.//note')]
    notes+=len(new.findall('.//pitch'));lyrics+=len(new.findall('.//lyric'))
    if not row['changes']:
        assert path.read_bytes()==oldpath.read_bytes();unchanged+=1
    else:
        folder=f'{row["work"]}/page-{row["page"]:02}'
        again,changes=repair(new,reading(ROOT/'round73/copisteria-first-v1'/folder))
        assert changes==[]and ET.tostring(again)==ET.tostring(new)
        # Exact previous source file is retained and hashed for reversibility.
        reverse=path.parent/'reverse.json'
        reverse.write_text(json.dumps(dict(previous_candidate=str(oldpath),sha256=sha(oldpath),all_added_context_is_separate_from_existing_notes=True),indent=2),encoding='utf-8')
        reversible+=1
assert(notes,lyrics,unchanged,reversible)==(7184,1213,21,7)
preserved=[]
for manifest in [ROOT/'round82/checkpoint-files-v1.json',ROOT/'round83/checkpoint-files-v1.json']:
    records=load(manifest)
    for f in records:
        assert sha(Path(f['path']))==f['sha256'],f['path']
    preserved.append(dict(manifest=str(manifest),files=len(records),all_unchanged=True))
preview=load(R/'report-preview-verification-v1.json')
assert preview['articles']==7 and preview['images']==21 and not preview['brokenImages']and not preview['missingFiles']and not preview['overflow']and not preview['mobileOverflow']
timing=load(R/'import-timing-v6/results.json')
assert len(timing['entries'])==7 and timing['music21_entry_timing_verified']and timing['all28_imported_staff_defs_have_clefs']
assert sum(x['midi_entry_matches_xml_columns']for x in timing['entries'])==4
controls=(R/'targeted-controls-final-v1.log').read_text(encoding='utf-8')
assert'Ran 8 tests'in controls and'\nOK'in controls
verification=dict(date='2026-11-25',pages=28,source_proved_delayed_entry_parts=7,
                  all28_actual_imported_staff_definitions_have_clefs=True,
                  all28_xsd_valid=True,old_notes_byte_exact=True,old_lyrics_byte_exact=True,
                  pitched_nodes=notes,lyric_nodes=lyrics,unchanged_xml_files=unchanged,
                  changed_files_with_reversible_old_source=reversible,
                  targeted_controls_passed=8,additional_midi_regression_passed=False,
                  full_suite_all_passed=False,music21_source_entry_times_passed=7,
                  verovio_midi_first_entry_matches=4,verovio_midi_first_entry_not_verified=3,
                  renderer_bridge_changes_only_staff_visibility=True,
                  prior_checkpoints=preserved,source_transcription_used_in_inference=False,
                  general_goal_complete=False,whole_score_perfect_support_verified=False,
                  full_lyric_accuracy_verified=False)
(R/'checkpoint-verification-v1.json').write_text(json.dumps(verification,indent=2),encoding='utf-8')
handoff=dict(date='2026-11-25',goal='解决通用问题',status='active',previous_turn_classification='progress',
             no_live_jobs=True,report=str(ROOT/'report-round84.html'),candidates=str(R/'final-candidates-v3'),
             render=str(R/'final-render-v3'),verification=str(R/'checkpoint-verification-v1.json'),results=verification,
             owning_code=['source_staff_context.py','render_staff_visibility.py','run_cohort_v3.py'],
             next=['Three actual MIDI first-entry checks unresolved: chishui p1 24 vs XML22; yingshanhong p1 18 vs XML16; jiewo p1 55.15 vs XML52. Do not call full MIDI rhythm correct. Scoped-meter/mSpace trial failed actual MIDI; not in current renderer bridge.',
                   'Latest three clean/photo cases round83 still have homr XML schema/accidental/beam/repeat issues; no correction there this round.',
                   'Original four complete books/lyrics/voice ownership/cross-page merge and free cadenza51/51 remain active. Round82 source controls are not whole-book accuracy.',
                   'Generic repair runs on saved source reading/layout; true fresh-PDF one-command pipeline still missing. Staff planning inherited from owning writer; source glyph proof required before seeding.'],
             preserve=['all original PDFs/images and first predictions','all old round82/83 sealed inputs','failed logs/tests and experimental scoped meter code in round84','v1/v2 incorrect-intermediate exports and v3 recommended output'])
(R/'HANDOFF.json').write_text(json.dumps(handoff,ensure_ascii=False,indent=2),encoding='utf-8')

backup=R/'previous-root-entrypoints';backup.mkdir(exist_ok=False)
for name in ['report.html','README.md','evaluation-summary.json']:
    if(ROOT/name).exists():shutil.copyfile(ROOT/name,backup/name)
shutil.copyfile(ROOT/'report-round84.html',ROOT/'report.html')
old=(ROOT/'README.md').read_text(encoding='utf-8')
intro='''## 当前实验入口：延后加入声部的谱号与静默上下文修复（第84轮，2026-11-25）

用户指出《四渡赤水》第4页男声没有低音谱号。实际源图和模型均有 F4；原写出器只在进入小节给谱号，开头没有定义，导入后 staffDef 无 clef。28页相同规则修复7页7个延后加入声部；需原图实际谱号glyph与高分源小节读数一致，才补初始谱号/拍号/调号，隐藏原本未出现的声部，并明确静默时长及前奏换拍。既有7184音符/1213歌词节点逐节点字节保持，21页XML字节不变。

28页XSD及实际导入所有谱号定义通过；7个Music21进入时间及已有书写音符内容通过。8项针对性控制通过，另1个新增MIDI控制失败保留：实际Verovio MIDI首音进入4/7通过，3页仍未验收；未通过的scoped-meter/mSpace尝试已退出当前代码。可见性适配器仅传递MusicXML声明的staff可见性到MEI。

本轮修复不等于四本音符/歌词/节奏全量完美；原自由华彩、三张新图导出问题和一键全流程仍在目标内。

[最新修复对照](report-round84.html) · [28页候选](round84/final-candidates-v3/results.json) · [导入及MIDI真实结果](round84/import-timing-v6/results.json) · [核验](round84/checkpoint-verification-v1.json) · [交接](round84/HANDOFF.json) · [三张新图](report-round83.html)

---

'''
(ROOT/'README.md').write_text(intro+old,encoding='utf-8')
(ROOT/'evaluation-summary.json').write_text(json.dumps(dict(**verification,report=str(ROOT/'report-round84.html'),candidates=str(R/'final-candidates-v3')),indent=2),encoding='utf-8')

files=[p for p in R.rglob('*')if p.is_file()and p.suffix not in {'.pyc','.zip'}and '__pycache__'not in p.parts and p.name!='checkpoint-files-v1.json']
files.append(ROOT/'report-round84.html')
(R/'checkpoint-files-v1.json').write_text(json.dumps([dict(path=str(p),sha256=sha(p))for p in sorted(files)],indent=2),encoding='utf-8')
files.append(R/'checkpoint-files-v1.json')
archive=R/'omr-staff-clef-fix-round84-v3.zip'
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED)as z:
    for p in sorted(files):z.write(p,p.relative_to(ROOT))
with zipfile.ZipFile(archive)as z:assert z.testzip()is None
print(json.dumps(dict(**verification,archive=str(archive),archive_files=len(files)),indent=2))
