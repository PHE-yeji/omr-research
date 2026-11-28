"""Package the exact current code, inputs and tested results without models/JDK installations."""
import hashlib,json,re,shutil,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def main():
    folder=ROOT/'round6';snap=folder/'code';snap.mkdir(exist_ok=True)
    paths=sorted((ROOT/'scripts').glob('*.py'))+sorted((ROOT/'rhythm').glob('*.py'))
    paths+=[ROOT/name for name in ['run_score.py','run_free_cadenza.py','run_audiveris_reuse.py',
             'accidental-cnn/glyph_reader.py','accidental-cnn/experiment.py','accidental-cnn/experiment3/model.pt']]
    frozen=[]
    for p in paths:
        target=snap/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target)
        frozen.append({'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
    (folder/'final-code-manifest.json').write_text(json.dumps(frozen,indent=2))
    for old in [folder/'checks-final/frozen.json',folder/'ordinary-final/frozen.json']:
        assert all(hashlib.sha256(Path(x['path']).read_bytes()).hexdigest()==x['sha256']for x in json.loads(old.read_text()))
    readme='''第六轮：通用识谱仍未完成。先打开 general-omr/report.html。
本包保留源码、冻结权重、上游PR原始补丁/源码/编译类、实际输入与测试日志。
新的匈牙利狂想曲候选未逐音核准，不能当成正确成品；47头只是物理候选，37/47只是Audiveris位置覆盖。
旧193+96个所选片段的音乐事件与第五轮保持；不代表整页正确。
运行需要本机已有homr/optimal-omr、Python依赖、Audiveris安装与JDK；不含完整运行时。
run_audiveris_reuse.py 提供 baseline、pr1073、small-symbols、pr1073-small-symbols 四种真实配置。
补丁classes只支持binary-identity.json记录的baseline JAR；换版本需重编译三个公开源文件。
原上游：https://github.com/Audiveris/audiveris/pull/1073 （2026-10-01合并，AGPL许可见附带源码头与LICENSE）。
'''
    (folder/'README-delivery.txt').write_text(readme,encoding='utf-8')
    included=set()
    def include(p):
        p=Path(p)
        if p.is_file():included.add(p.resolve())
    for p in paths:include(p)
    # Follow local report dependencies, retaining historical evidence honestly.
    pending=[ROOT/'report.html'];visited=set()
    while pending:
        p=pending.pop().resolve()
        if p in visited or not p.is_file():continue
        visited.add(p);include(p)
        for u in re.findall(r'(?:href|src)=[\"\']([^\"\']+)',p.read_text(encoding='utf-8')):
            if '://'in u or u.startswith('#'):continue
            target=(p.parent/u.split('#')[0]).resolve()
            if not target.is_relative_to(ROOT):continue
            include(target)
            if target.suffix=='.html':pending.append(target)
    for base in [snap,folder/'checks-final',folder/'ordinary-final',folder/'audiveris-crossstaff-probe',
                 folder/'audiveris-pr1073-overlay',folder/'audiveris-small-symbols',folder/'audiveris-reusable-entrypoint-check']:
        for p in base.rglob('*'):
            if '__pycache__'not in p.parts:include(p)
    for p in folder.glob('*'):
        if p.name!='delivery-integrity.json' and p.suffix in ['.json','.py','.diff','.png','.txt','.html']:include(p)
    for p in ROOT.glob('*.py'):include(p)
    for name in ['README.md','NEXT.md','ACCEPTANCE.md','evaluation-summary.json','report-preview.png','render_report.cjs']:include(ROOT/name)
    for name in ['reference/rhapsody-p2-main-glyph46-manual.json','reference/liszt-p5-chromatic-manual.json','reference/liszt-cadenza-complete-manual.json']:include(ROOT/name)
    archive=ROOT/'general-omr-round6-source-beams-upstream-tested-20261111.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6)as z:
        for p in sorted(included):z.write(p,'general-omr/'+p.relative_to(ROOT).as_posix())
        for name,case in [('rhapsody-p02',ROOT/'round5/rhapsody-test/baseline/page-02'),
                          ('rhapsody-p05',ROOT/'round5/rhapsody-test/baseline/page-05'),
                          ('liebestraum-p02',ROOT.parent/'reuse-validation/runs/liebestraum3-p02'),
                          ('liebestraum-p05',ROOT.parent/'reuse-validation/runs/liebestraum3-p05')]:
            for leaf in ['source.png','source.musicxml','tokens.json','segmentation.json']:
                z.write(case/leaf,'inputs/'+name+'/'+leaf)
    with zipfile.ZipFile(archive)as z:
        bad=z.testzip();assert bad is None
        result={'archive':str(archive),'members':len(z.namelist()),'bytes':archive.stat().st_size,'crc_error':bad,
                'runtime_source_files_frozen':len(frozen),'original_tests_code_identity_unchanged':True,
                'general_goal_complete':False,'automatic_publication_approved':False}
    (folder/'delivery-integrity.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))

if __name__=='__main__':main()
