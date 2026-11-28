"""Seal this progress checkpoint; keep the complete original objective active."""
import hashlib
import json
import shutil
import zipfile
from pathlib import Path

R=Path(__file__).resolve().parent;ROOT=R.parent
load=lambda p:json.loads(p.read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
verification=load(R/'checkpoint-verification-v1.json')
assert verification['source_supported_tremolo_pairs']==3
preview=load(R/'report-preview-verification-v1.json')
assert preview['articles']==2 and preview['images']==6 and not preview['brokenImages']and not preview['missingFiles']and not preview['overflow']and not preview['mobileOverflow']
handoff=dict(date='2026-11-25',goal='解决通用问题',status='active',previous_turn_classification='progress',no_live_jobs=True,
             report=str(ROOT/'report-round85.html'),candidates=str(R/'final-candidates-v2'),render=str(R/'final-render-v2'),
             results=verification,owning_code=['source_double_tremolo.py','run_cohort_v2.py'],
             source_rules='Actual floating ink rails and hollow-body cavity/physical stem support; raw same staff/bar/voice and onset step1; exact source identity; only local duration/type/tremolo and compensating backup rewrite. Unmodified source pixels; no expected source notes/counts or manual transcription in inference.',
             rejected_hypothesis='Fermatas do NOT explain yingshanhong p1 or jiewo p1 timing differences: diagnostic-only suppression leaves actual MIDI entry unchanged. All candidate fermatas retained. Do not repeat earlier unverified speculation.',
             remaining=[
                 'yingshanhong p1 first technical onset disagreement at local m8 top piano: G4 and Bb4/G5/D5 half notes all start0 in XML but same voice is serialized with backup, and Verovio appends later chord at2. Native staff2/bar3 group symbols196,231,301,336 aroundx1959. Need actual source multiple hollow bodies/shared stem before native chord correction; round82 flags support filled only.',
                 'yingshanhong p1 top piano local m10/m11 raw half pairs264/206 and305/261 have source floating beam342/418 respectively; current rule rejects weak whole-glyph/ring or physical stem evidence. Do not lower gates solely to cover them. m9 andm12 recovered.',
                 'jiewo p1 source m3 lower staff unstemmed whole-note chord serialized as separate same-voice notes. Candidate p2/m3/staff2 XML B4-natural/C5 onset0 but importer appends. Native staff1/bar2 whole symbols5 (member .6251 centerx1389.5) and62 (root centerx1364) may exceed owning writer 1.5sp nearest-root radius due side-by-side adjacent-step whole heads. Check actual image, native staffspace, complete hollow bodies and ownership before changing attachment.',
                 'jiewo p1 early bars also include native rhythm errors, incomplete tuplets, whole/split voices and compensating fractional gaps. Full source/voice/time audit needed, not only first-entry time.',
                 'Default Verovio MIDI does not expand restored fTrem into repeated alternation. Actual notation and total bar time are restored, playback tremolo rate is not accepted.',
                 'Original full four PDFs all notes/rhythm/lyrics/roles/verses/melisma/cross-page identity and book merge; free cadenza51/51/unknown tuplets; real new-PDF one-command pipeline all remain active.',
                 'Round83 three image homr raw XML schema/order, accidental/beam display, repeat/volta and final-barline errors remain uncorrected.'
             ],
             preserve=['all original source PDFs/images and first predictions','round82/83/84 sealed files','round85 failed controls and initial one-pair v1','diagnostic tagged-note copies never replace actual candidates','all existing source references remain evaluation-only'])
(R/'HANDOFF.json').write_text(json.dumps(handoff,ensure_ascii=False,indent=2),encoding='utf-8')
backup=R/'previous-root-entrypoints';backup.mkdir(exist_ok=False)
for name in ['README.md','report.html','evaluation-summary.json']:
    if(ROOT/name).exists():shutil.copyfile(ROOT/name,backup/name)
shutil.copyfile(ROOT/'report-round85.html',ROOT/'report.html')
old=(ROOT/'README.md').read_text(encoding='utf-8')
intro='''## 当前实验入口：实际浮动震音与导入时轴（第85轮，2026-11-25）

28页同规则恢复3处原图支持的双音震音：《四渡赤水》p1本地m4、《映山红》p1本地m9/m12。必须实际空心符头/独立符干、完整平行浮动墨迹、raw时序及原来源身份相符；不读手抄参考。6个note节点增加标准震音，4个duration、2个type改变，移除对应局部补偿backup。7184音高节点和1213歌词保持，26页XML字节不变。

《四渡赤水》p1全部212书写事件起点与实际导入时轴相等，实际MIDI声部进入24→22拍。7项正反例控制及此前11个完整小节/XML/完整导入/片段MIDI控制通过。28页XSD及导入谱号定义保留。Verovio仍未把震音展开成交替演奏，因此只确认记号和总拍值，不声称播放完整。

另两页延长记号假设已被诊断控制排除：去掉fermata并不改变首音时间；实际候选从未删除fermata。映山红p1 m8同voice半音符和弦、借我p1早期全音符和弦/连音/重叠时序仍未修复。完整四本与歌词/跨页、原自由华彩、新PDF一键流程及round83导出问题继续保留在目标内。

[最新对照](report-round85.html) · [28页候选](round85/final-candidates-v2/results.json) · [核验](round85/checkpoint-verification-v1.json) · [具体未决源事件](round85/unresolved-first-timing-disagreements-v1.json) · [交接](round85/HANDOFF.json) · [上轮谱号修复](report-round84.html)

---

'''
(ROOT/'README.md').write_text(intro+old,encoding='utf-8')
(ROOT/'evaluation-summary.json').write_text(json.dumps(dict(**verification,report=str(ROOT/'report-round85.html'),candidates=str(R/'final-candidates-v2')),indent=2),encoding='utf-8')
files=[p for p in R.rglob('*')if p.is_file()and p.suffix not in {'.pyc','.zip'}and '__pycache__'not in p.parts and p.name not in ['checkpoint-files-v1.json','w3c-tremolo-reference.txt']]
files.append(ROOT/'report-round85.html')
(R/'checkpoint-files-v1.json').write_text(json.dumps([dict(path=str(p),sha256=sha(p))for p in sorted(files)],indent=2),encoding='utf-8')
files.append(R/'checkpoint-files-v1.json')
archive=R/'omr-tremolo-fix-round85-v2.zip'
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED)as z:
    for p in sorted(files):z.write(p,p.relative_to(ROOT))
with zipfile.ZipFile(archive)as z:assert z.testzip()is None
print(json.dumps(dict(report=str(ROOT/'report-round85.html'),archive=str(archive),files=len(files),goal_status='active',classification='progress'),indent=2))
