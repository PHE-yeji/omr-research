"""Seal the source-owned whole-second repair as progress on the full goal."""
import hashlib
import json
import shutil
import zipfile
from pathlib import Path

R=Path(__file__).resolve().parent;ROOT=R.parent
load=lambda p:json.loads(p.read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
v=load(R/'checkpoint-verification-v1.json')
assert v['pitched_nodes']==7185 and v['source_proved_whole_second_chords']==2 and v['all13_xml_full_file_import_and_excerpt_midi_equal']
preview=load(R/'report-preview-verification-v1.json')
assert preview['articles']==2 and preview['images']==6 and not preview['brokenImages']and not preview['missingFiles']and not preview['overflow']and not preview['mobileOverflow']
handoff=dict(date='2026-11-25',goal='解决通用问题',status='active',previous_turn_classification='progress',no_live_jobs=True,
             report=str(ROOT/'report-round86.html'),candidates=str(R/'final-candidates-v3'),render=str(R/'final-render-v3'),
             results=v,owning_code=['source_whole_seconds.py','native_whole_seconds.py','checked_whole_transfer.py','current_source_ownership86.py'],
             implementation='Two source-proved unstemmed displaced whole-note seconds. Original writer radius1.5sp loses members at1.8/1.7sp. Native predicate extends only actual verified (member,root) IDs, never pagewide radius or coordinates; exact original baseline required. Current p1 attaches existing C5 to B-natural4 without changing old notes/time/lyrics; current p7 restores source102 Eb5 with source glyphs/ruler/key context and target-key agreement after native clip disappears. No transcription/reference in inference.',
             new_image_entrypoint=str(R/'read_image.py'),
             source_identity='Use current_source_ownership86.provenance(folder) or current-ownership-v2, NOT round82 owner list after p7 insertion. Source102/staff6 is a true original model symbol newly emitted after native fix; flag not_emitted_in_original_native_export. All original owner records retained; no index zip with old list.',
             controls='12 focused controls green. Original32 native cases exact baseline;2 image-supported changes. 4 new image cases unchanged. Fresh independent output path runs raw local model on jiewo p7 image and reproduces/restores member without candidate history. Not an unseen/held-out accuracy benchmark. 13 selected whole-voice-bar controls97 written events93 pitched notes pass XML/full-file Music21/actual excerpt MIDI; nonblind development controls.',
             remaining=[
                 'Yingshanhong p1 m8/native staff2 bar3 actual opposite stem roles: symbols301 G4 up only,231 G5 up only,196 Bb4 up+down,336 D5 up+down; up stem nearx1968.5 free1147, down near1948 free1300. Could be shared-head polyphony, NOT a single unambiguous four-note chord. Actual stem paths saved opposite-stem-review-v1.json; no repair accepted.',
                 'Yingshanhong p1 m10/11 source tremolo candidates264/206 and305/261 remain below actual hollow/stem evidence gates; do not relax to force coverage. Previous round85 m9/m12 tremolos retained.',
                 'Jiewo p1 now removes4 imported extra beats at m3; full MIDI first vocal51.15 vs score52 still differs because early voice/tuplets/compensating gaps. Remaining differences in round86/import-diagnostic-v2-jiewo-01/diagnosis.json. Do not call full-score rhythm correct.',
                 'Original four books all notes/rhythm/Chinese lyrics/roles/verses/melismas/cross-page identity and merged complete outputs remain unfinished. Original free-cadenza51/51 and unknown tuplets remain unfinished.',
                 'read_image.py is only a reusable native whole-second correction entrypoint. It is not the complete all-stage new-PDF/lyrics pipeline.',
                 'Round83 homr raw XML schema/accidental/beam/volta/final-barline issues remain. Verovio still does not expand restored tremolo into alternating performance.'
             ],
             preserve=['original source PDFs/images and first predictions','round82-85 sealed files and before-reference round86 code/candidates','failed native32v1 no-added-pitch assumption and verification-tail false failure logs','round86 raw native v2 full before/after/provenance','independent fresh-image first prediction and all reference controls'])
(R/'HANDOFF.json').write_text(json.dumps(handoff,ensure_ascii=False,indent=2),encoding='utf-8')
backup=R/'previous-root-entrypoints';backup.mkdir(exist_ok=False)
for name in ['README.md','report.html','evaluation-summary.json']:
    if(ROOT/name).exists():shutil.copyfile(ROOT/name,backup/name)
shutil.copyfile(ROOT/'report-round86.html',ROOT/'report.html')
old=(ROOT/'README.md').read_text(encoding='utf-8')
intro='''## 当前实验入口：错位全音符和弦的归属与裁切（第86轮，2026-11-25）

相邻音级的全音符左右错开约1.8/1.7谱间距，超过原写出器1.5sp根音匹配范围，导致《借我》p1 B-natural4/C5顺序导入及p7 Eb5被严格小节边界裁掉。只有完整source whole/half/filled字形竞争、白腔、无实际符干、实测五线/相邻音级与raw同声部/同起点一致时，才为该符号对扩展原归属条件，不全局放宽距离。原32案例精确回放后2页改变，4个新图案例保持。

当前p1只修正现有成员chord归属及内部补偿backup；p7新增真实源符号102的Eb5，源G2/调号glyph读数及目标调号一致才转移。现7185个有音高节点、1213歌词；所有旧pitch/duration/local-onset/voice/staff/lyrics保持，26页XML字节不变，28页XSD及实际导入谱号保留。当前来源用current_source_ownership86或current-ownership-v2，新增成员不能zip旧序号。

12项正反例控制通过；13个选定完整声部小节97事件93音通过源参考/XML/整页Music21/实际片段MIDI控制，均非盲开发控制，不代表全谱准确率。新的read_image.py从原图重新运行本地模型，在新目录复现并修复p7，无旧候选/手抄参考依赖；仅是局部修复入口，尚非完整新PDF歌词流程。

映山红p1相反符干/共享符头、借我p1其余时序差、完整四本/中文歌词/跨页、自由华彩及round83导出问题仍未完成。禁止全局合并同拍音符。

[最新对照](report-round86.html) · [28页候选](round86/final-candidates-v3/results.json) · [核验](round86/checkpoint-verification-v1.json) · [13个完整控制](round86/source-bars-import-midi-v2/results.json) · [新图像入口](round86/read_image.py) · [交接](round86/HANDOFF.json)

---

'''
(ROOT/'README.md').write_text(intro+old,encoding='utf-8')
(ROOT/'evaluation-summary.json').write_text(json.dumps(dict(**v,report=str(ROOT/'report-round86.html'),candidates=str(R/'final-candidates-v3')),indent=2),encoding='utf-8')
files=[p for p in R.rglob('*')if p.is_file()and p.suffix not in {'.pyc','.zip','.npz','.npy'}and '__pycache__'not in p.parts and p.name!='checkpoint-files-v1.json']
files.append(ROOT/'report-round86.html')
(R/'checkpoint-files-v1.json').write_text(json.dumps([dict(path=str(p),sha256=sha(p))for p in sorted(files)],indent=2),encoding='utf-8')
files.append(R/'checkpoint-files-v1.json')
archive=R/'omr-whole-second-fix-round86-v3.zip'
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED)as z:
    for p in sorted(files):z.write(p,p.relative_to(ROOT))
with zipfile.ZipFile(archive)as z:assert z.testzip()is None
print(json.dumps(dict(report=str(ROOT/'report-round86.html'),archive=str(archive),files=len(files),archive_bytes=archive.stat().st_size,goal_status='active',classification='progress'),indent=2))
