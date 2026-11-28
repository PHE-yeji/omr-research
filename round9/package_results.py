"""Package the exact current code, inputs and tested results without models/JDK installations."""
import hashlib,json,re,shutil,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def main():
    folder=ROOT/'round9';snap=folder/'code';snap.mkdir(exist_ok=True)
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
    readme='''第九轮：通用目标仍未完成。先打开 general-omr/report.html。
Op27 No2开发页两组双音七连音28/28、14攻击、实际7:6和3/14拍核准；原meter6/8仍保留baseline3/4，伴奏仅事件保留未source-certified。
旧193+96+47+64所选开发片段保持，428不是全谱准确率。
新作Arabesque冻结测试首12可见音高全对，三连音节奏仍普通1/2拍；partial-measure/staff handoff未支持。
5/5最终像素控制通过，早期擦数字误认斜体文字FAIL保留。原谱号像素／Op53新14页回归等仍待补。
可选--measured-tuplets，实际入口输出与核准候选字节一致。需本机已有homr/optimal-omr、Python依赖与字体；不是独立安装包。
本包带音乐字体及OFL；Windows Times字体仅依赖本机，不打包。Mutopia作者/source许可保留，作者音符源码只供评估未传推理。
所有候选未自动核准。
'''
    (folder/'README-delivery.txt').write_text(readme,encoding='utf-8')
    included=set()
    def include(p):
        p=Path(p)
        if p.is_file():included.add(p.resolve())
    for p in paths:include(p)
    for p in (ROOT/'accidental-cnn/fonts').iterdir():include(p)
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
    for base in [snap,folder/'checks-final',folder/'ordinary-final',folder/'previews',folder/'new-work',folder/'arabesque-independent-test',folder/'runner-op27',folder/'evidence-controls',folder/'evidence-controls-final']:
        for p in base.rglob('*'):
            if '__pycache__'not in p.parts:include(p)
    for p in folder.glob('*'):
        if p.name!='delivery-integrity.json' and p.suffix in ['.json','.py','.cjs','.diff','.png','.txt','.html']:include(p)
    for p in ROOT.glob('*.py'):include(p)
    for name in ['README.md','NEXT.md','ACCEPTANCE.md','evaluation-summary.json','report-preview.png','render_report.cjs']:include(ROOT/name)
    for name in ['reference/arabesque1-opening12-manual-author-source.json','reference/rhapsody2-p5-cadenza47-manual.json','reference/nocturne-op9-no2-cadenza64-manual-author-source.json','reference/op27-no2-last-two-septuplets-manual-author-source.json','reference/liszt-p5-chromatic-manual.json','reference/liszt-cadenza-complete-manual.json']:include(ROOT/name)
    archive=ROOT/'general-omr-round9-measured-septuplets28-tested-20261111.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6)as z:
        for p in sorted(included):z.write(p,'general-omr/'+p.relative_to(ROOT).as_posix())
        for name,case in [('op27-page06',ROOT/'round8/op27-independent-test/baseline/page-06'),('nocturne-op9-page03',ROOT/'round7/nocturne-independent-test/baseline/page-03'),('rhapsody-p02',ROOT/'round5/rhapsody-test/baseline/page-02'),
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
