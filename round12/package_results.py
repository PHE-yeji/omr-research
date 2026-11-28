"""Exact current sources, imported-time evidence and retained failures."""
import hashlib,importlib.metadata,json,platform,shutil,sys,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];folder=ROOT/'round12';included=set()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def include(p):
    if p.is_file()and '__pycache__'not in p.parts and p.name!='delivery-integrity.json':included.add(p.resolve())
def tree(p):
    if p.exists():
        for f in p.rglob('*'):include(f)
files=sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))+[ROOT/p for p in ['run_score.py','run_free_cadenza.py','run_audiveris_reuse.py','accidental-cnn/glyph_reader.py','accidental-cnn/experiment.py','accidental-cnn/experiment3/model.pt']]
manifest=[]
for p in files:
    target=folder/'code'/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target);manifest.append({'path':str(p),'sha256':sha(p)})
(folder/'final-code-manifest.json').write_text(json.dumps(manifest,indent=2))
versions={}
for package in ['verovio','numpy','torch','onnxruntime-gpu','opencv-python','PyMuPDF','lxml']:
    try:versions[package]=importlib.metadata.version(package)
    except importlib.metadata.PackageNotFoundError:versions[package]='not under this distribution name'
(folder/'environment.json').write_text(json.dumps({'python':sys.version,'platform':platform.platform(),'packages':versions},indent=2))
frozen=json.loads((folder/'new-work/frozen-before-new-work.json').read_text());drift=[r for r in frozen if sha(Path(r['path']))!=r['sha256']]
assert len(drift)==1 and Path(drift[0]['path']).name=='run_free_cadenza.py'
assert sha(folder/'new-work/code/run_free_cadenza.py')==drift[0]['sha256']
(folder/'README-delivery.txt').write_text('''第十二轮实验检查点，目标未完成。打开general-omr/report.html。
新source_clock：实际beam/head与持续bass支持独立逻辑声部跨物理staff，仅取消一个有证据的多余wait，不改pitch/duration。
新short_octave_source：8形状＋2-3短dash＋terminal＋完整攻击head几何；p5短8va两音恢复并写正确8va记谱。
新voice_serialization：最终按完整逻辑voice输出。早期XML字段通过而实际导入仅48/200的失败保留；最后Moonlight整页Verovio真实导入200/200音高＋时间＋时值，总48quarter。Schubert开发页真实导入220/220，总58quarter（含1quarter弱起）。这些是开发页，不是新作品泛化通过。
Op53新14页缓存实际回归50/51、四华彩仍只有1/4完整通过；旧专用51/51、242/242最终文件另随包历史备份，不作新结果。
冻结后新作Pathetique慢板第一页16bar，267记谱voice事件＋5rest。pitch multiset267/267，local rhythm264/272；m8漏两组3:2、m14quarter错eighth。错误使后续整体晚半拍，实际导入仅173/267、终点32.5vs32，整页FAIL。其余4页未测。
13/13实际像素反证，30页clock无额外修复、31页short只p5两音、32页canonical保持完整事件集合与XSD；这些是重复阶段回归，不能相加为93独立页。
入口run_free_cadenza.py --pdf INPUT --glyph-model accidental-cnn/experiment3/model.pt --measured-tuplets --source-accidentals --source-clock --short-octaves --out EMPTY_DIR。--case支持同图缓存，--masks可复用同hash掩膜。
本包为源码与复现实验资料，非独立安装器。依赖已有homr checkpoint509、optimal-omr辅助脚本／schema、Python各包和本机Times字体。大型模型只记录SHA，不重复分发。通用音乐字体与OFL包含，Windows字体不分发。
新作Mutopia295，Chris Sawer/Javier Ruiz-Alma，Public Domain原PDF／源码留存。所有author source和reference只供评估，推理不读。自由华彩不承诺固定秒数。
''',encoding='utf-8')
for p in files:include(p)
for base in [folder,ROOT/'round11',ROOT/'reference',ROOT/'accidental-cnn/fonts']:tree(base)
for rel in ['round10/checks-final','round10/runner-arabesque','round10/handoff-controls','round10/prior-evidence-controls','round10/schubert-independent-test','round10/new-work','round9/arabesque-independent-test','round8/op27-independent-test','round7/nocturne-independent-test','round5/rhapsody-test','round6/regression-p2-run1','round6/regression-p5-run1']:
    tree(ROOT/rel)
for name in ['README.md','NEXT.md','ACCEPTANCE.md','report.html','report-round11.html','report-round10.html','report-round9.html','evaluation-summary.json','evaluation-summary-round11.json','evaluation-summary-round10.json','evaluation-summary-round9.json','report-preview.png','render_report.cjs']:include(ROOT/name)
for rel in ['round10','round9','round8','round7']:
    for p in (ROOT/rel).glob('*.py'):include(p)
for case in [ROOT/'heldout'/f'debussy-clair-de-lune-p{i:02}'for i in [1,3,5,6]]+[ROOT/'heldout-round3/schumann'/f'page-{i:02}'for i in [3,6,9,12]]:tree(case)
archive=ROOT/'general-omr-round12-clock-short8va-native-tested-20261111.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6)as z:
    for p in sorted(included):z.write(p,'general-omr/'+p.relative_to(ROOT).as_posix())
    z.write(ROOT.parent/'chopin-op53-comparison/input/chopin-op53.pdf','inputs/chopin-op53.pdf')
    z.write(ROOT.parent/'optimal-omr/reference/manual-reference.json','inputs/op53-manual51-reference.json')
    z.write(ROOT/'regression-op53-round3/verification.json','inputs/op53-historical-source-verification.json')
    for page in range(1,15):z.write(ROOT.parent/'homr-cadenza/fresh-run/final'/f'page-{page:02}.musicxml',f'historical-specialized-op53/page-{page:02}.musicxml')
    for p in [ROOT.parent/'reuse-validation/runs'/f'liebestraum3-p{i:02}'for i in [2,5]]:
        for leaf in ['source.png','source.musicxml','tokens.json','segmentation.json']:z.write(p/leaf,'inputs/'+p.name+'/'+leaf)
with zipfile.ZipFile(archive)as z:
    error=z.testzip();assert error is None
    result={'archive':str(archive),'members':len(z.namelist()),'bytes':archive.stat().st_size,'crc_error':error,
      'final_source_model_snapshot_files':len(manifest),'initial_new_work_frozen_files':len(frozen),
      'known_later_change':'Final entrypoint calls new representation-only voice_serialization; old entrypoint snapshot matches initial freeze.',
      'general_goal_complete':False,'standalone_installer':False}
assert all(sha(Path(r['path']))==r['sha256']for r in manifest)
(folder/'delivery-integrity.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
