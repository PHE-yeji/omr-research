"""Package final source identity and complete positive/negative evidence."""
import hashlib,json,shutil,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];folder=ROOT/'round11';included=set()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def include(p):
    if p.is_file()and '__pycache__'not in p.parts and p.name!='delivery-integrity.json':included.add(p.resolve())
def tree(p):
    if p.exists():
        for f in p.rglob('*'):include(f)
files=sorted((ROOT/'scripts').glob('*.py'))+sorted((ROOT/'rhythm').glob('*.py'))+[ROOT/p for p in['run_score.py','run_free_cadenza.py','run_audiveris_reuse.py','accidental-cnn/glyph_reader.py','accidental-cnn/experiment.py','accidental-cnn/experiment3/model.pt']]
manifest=[]
for p in files:
    snap=folder/'code'/p.relative_to(ROOT);snap.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,snap)
    manifest.append({'path':str(p),'sha256':sha(p)})
(folder/'final-code-manifest.json').write_text(json.dumps(manifest,indent=2))
frozen=json.loads((folder/'new-work/frozen-before-new-work.json').read_text())
drift=[x for x in frozen if sha(Path(x['path']))!=x['sha256']]
assert len(drift)==1 and Path(drift[0]['path']).name=='source_cadenza.py'
assert sha(folder/'new-work/code/rhythm/source_cadenza.py')==drift[0]['sha256']
(folder/'README-delivery.txt').write_text('''第十一轮实验检查点。先打开general-omr/report.html；通用目标未实现。
普通变音新增source_accidentals／accidental_shapes，两类独立像素证据共同支持；新入口可选--source-accidentals，需--glyph-model。
舒伯特开发页220/220音高、234/234节奏事件；另外9处只核准实际变音含义，不能当整谱全正确。
冻结后新作《月光》第一页音高200/200，但末小节4音晚1拍、节奏201/205，整页FAIL。
原Op53全14页新入口49/51，四华彩仅1/4段完整通过。历史专用51/51、242/242原文件未改，不能拿历史替代新失败。
原PDF entrypoint因p7 backup duration0中断，修复空声部后由完整14页baseline缓存继续7-14，无模型重复运行；全14最终文件XSD有效。旧失败日志、错误候选都保留。
下载新谱前冻结84项，初次评估全部未改；之后只改零backup exporter，原拥有版本留snapshot，最终15个有效候选重导出字节同，包括新谱。
本包为实验复现资料，依赖本机现有homr509、optimal-omr辅助脚本和MusicXML schema、Python/OpenCV/torch/ONNX、Verovio及Times字体；非独立安装器。完整大模型仅保留身份，不重复分发。通用音乐字体及OFL保留，Windows字体不分发。
Moonlight来源Mutopia276，排版Stewart Holmes，维护Chris Sawer，CC BY-SA2.5，原PDF及作者来源保留。作者LilyPond和reference只评估读取。
''',encoding='utf-8')
for p in files:include(p)
tree(folder);tree(ROOT/'round10');tree(ROOT/'reference');tree(ROOT/'accidental-cnn/fonts')
for name in ['README.md','ACCEPTANCE.md','NEXT.md','report.html','report-round10.html','report-round9.html','evaluation-summary.json','evaluation-summary-round10.json','evaluation-summary-round9.json','report-preview.png','render_report.cjs']:include(ROOT/name)
for rel in ['round9/arabesque-independent-test','round8/op27-independent-test','round7/nocturne-independent-test','round5/rhapsody-test','round6/regression-p2-run1','round6/regression-p5-run1']:
    tree(ROOT/rel)
for case in [ROOT/'heldout'/f'debussy-clair-de-lune-p{i:02}'for i in[1,3,5,6]]+[ROOT/'heldout-round3/schumann'/f'page-{i:02}'for i in[3,6,9,12]]:tree(case)
for rel in ['round9','round8','round7']:
    for p in (ROOT/rel).glob('*.py'):include(p)
archive=ROOT/'general-omr-round11-accidentals-and-full-regression-20261111.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6)as z:
    for p in sorted(included):z.write(p,'general-omr/'+p.relative_to(ROOT).as_posix())
    z.write(ROOT.parent/'chopin-op53-comparison/input/chopin-op53.pdf','inputs/chopin-op53.pdf')
    z.write(ROOT.parent/'optimal-omr/reference/manual-reference.json','inputs/op53-manual51-reference.json')
    z.write(ROOT/'regression-op53-round3/verification.json','inputs/op53-historical-cadenza-source-reference.json')
    for p in [ROOT.parent/'reuse-validation/runs'/f'liebestraum3-p{i:02}'for i in[2,5]]:
        for leaf in ['source.png','source.musicxml','tokens.json','segmentation.json']:z.write(p/leaf,'inputs/'+p.name+'/'+leaf)
with zipfile.ZipFile(archive)as z:
    bad=z.testzip();assert bad is None
    result={'archive':str(archive),'members':len(z.namelist()),'bytes':archive.stat().st_size,'crc_error':bad,
      'final_source_and_model_snapshot_files':len(manifest),'new_work_initial_frozen_files':len(frozen),
      'known_post_test_changes':['source_cadenza.py empty-staff zero-backup exporter fix'],
      'general_goal_complete':False,'standalone_installer':False}
assert all(sha(Path(x['path']))==x['sha256']for x in manifest)
(folder/'delivery-integrity.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
