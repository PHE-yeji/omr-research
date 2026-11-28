"""Archive this exact test checkpoint; external installations stay external."""
import hashlib,json,shutil,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];folder=ROOT/'round10'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for rel in ['checks-final/frozen.json','ordinary-final/frozen.json','handoff-controls/frozen.json','prior-evidence-controls/frozen.json','new-work/frozen-before-new-work.json']:
    assert all(digest(Path(x['path']))==x['sha256']for x in json.loads((folder/rel).read_text())),rel
paths=sorted((ROOT/'scripts').glob('*.py'))+sorted((ROOT/'rhythm').glob('*.py'))
paths += [ROOT/p for p in ['run_score.py','run_free_cadenza.py','run_audiveris_reuse.py','accidental-cnn/glyph_reader.py','accidental-cnn/experiment.py','accidental-cnn/experiment3/model.pt']]
snapshot=folder/'code';snapshot.mkdir(exist_ok=True);frozen=[]
for p in paths:
    target=snapshot/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target)
    frozen.append({'path':str(p),'sha256':digest(p)})
(folder/'final-code-manifest.json').write_text(json.dumps(frozen,indent=2))
(folder/'README-delivery.txt').write_text('''第十轮实测检查点，通用零错识别仍未完成。打开general-omr/report.html。
舒伯特Op90 No2第1页，首次冻结测试：220音中218个音高／时间吻合，234个音符／休止节奏事件吻合。第4、12印刷小节E#4被识别为E4，整页FAIL；其余12页未测。候选保留两处错误，禁止把220音计数当220个正确音。
Arabesque首小节修复后12/12，四组3:2和双手接续正确；这已是开发样本。旧193/96/47/64/28片段回归。8页普通负控制、12/12像素反证通过；历史谱号反证FAIL保留。
本包包含当前源码、分类器权重、通用音乐字体及许可、输入几何／缓存、实际输出、参考与失败证据；依赖现有homr checkpoint509、optimal-omr辅助脚本、MusicXML schema、Python/OpenCV/torch/onnxruntime、Verovio及本机Times字体，不是独立安装包。大型homr权重不重复分发；身份在冻结文件中。Windows字体不分发。
推理不读reference或evaluation-only作者音符源码。参考仅评估读取。Mutopia公开谱source信息和原许可保留。
原Op53旧51/51和242/242产物未改变；新节奏入口14页完整回归尚未完成。
''',encoding='utf-8')
included=set()
def include(p):
    if p.is_file()and '__pycache__'not in p.parts:included.add(p.resolve())
def tree(p):
    if p.exists():
        for f in p.rglob('*'):include(f)
for p in paths:include(p)
tree(folder)
for leaf in ['README.md','ACCEPTANCE.md','NEXT.md','report.html','report-round9.html','evaluation-summary.json','evaluation-summary-round9.json','report-preview.png','render_report.cjs']:include(ROOT/leaf)
tree(ROOT/'reference');tree(ROOT/'accidental-cnn/fonts')
for p in [ROOT/'round9',ROOT/'round8',ROOT/'round7']:
    for f in p.glob('*.py'):include(f)
for rel in ['round9/checks-run1/op27','round9/checks-final/op27','round9/evidence-controls','round9/evidence-controls-final','round8/ordinary-final','round8/checks-run1/nocturne','round8/checks-run1/rhapsody-p2','round8/checks-run1/rhapsody-p5','round8/checks-run1/liebestraum-p2','round8/checks-run1/liebestraum-p5','round9/arabesque-independent-test','round9/new-work','round8/op27-independent-test','round7/nocturne-independent-test']:
    tree(ROOT/rel)
for rel in ['round5/rhapsody-test/baseline/page-02','round5/rhapsody-test/baseline/page-05','round5/rhapsody-test/page-02','round5/rhapsody-test/page-05','round5/runner-p2','round5/runner-p5','round6/regression-p2-run1','round6/regression-p5-run1']:
    tree(ROOT/rel)
for p in [ROOT/'heldout'/f'debussy-clair-de-lune-p{i:02}'for i in[1,3,5,6]]+[ROOT/'heldout-round3/schumann'/f'page-{i:02}'for i in[3,6,9,12]]:tree(p)
archive=ROOT/'general-omr-round10-new-score-test-20261111.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6)as z:
    for p in sorted(included):
        if p.name!='delivery-integrity.json':z.write(p,'general-omr/'+p.relative_to(ROOT).as_posix())
    for p in [ROOT.parent/'reuse-validation/runs'/f'liebestraum3-p{i:02}'for i in[2,5]]:
        for leaf in ['source.png','source.musicxml','tokens.json','segmentation.json']:
            z.write(p/leaf,'inputs/'+p.name+'/'+leaf)
with zipfile.ZipFile(archive)as z:
    bad=z.testzip();assert bad is None
    result={'archive':str(archive),'members':len(z.namelist()),'bytes':archive.stat().st_size,'crc_error':bad,'current_source_snapshot_files':len(frozen),'pre_new_work_frozen_code_model_files_unchanged':77,'general_goal_complete':False}
(folder/'delivery-integrity.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
