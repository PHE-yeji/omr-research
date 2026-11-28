"""Package the exact current code, inputs and tested results without models/JDK installations."""
import hashlib,json,re,shutil,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def main():
    folder=ROOT/'round7';snap=folder/'code';snap.mkdir(exist_ok=True)
    paths=sorted((ROOT/'scripts').glob('*.py'))+sorted((ROOT/'rhythm').glob('*.py'))
    paths+=[ROOT/name for name in ['run_score.py','run_free_cadenza.py','run_audiveris_reuse.py',
             'accidental-cnn/glyph_reader.py','accidental-cnn/experiment.py','accidental-cnn/experiment3/model.pt']]
    frozen=[]
    for p in paths:
        target=snap/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target)
        frozen.append({'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
    (folder/'final-code-manifest.json').write_text(json.dumps(frozen,indent=2))
    for old in [folder/'checks-run1/frozen.json',folder/'ordinary-final/frozen.json']:
        assert all(hashlib.sha256(Path(x['path']).read_bytes()).hexdigest()==x['sha256']for x in json.loads(old.read_text()))
    readme='''第七轮：通用目标仍未完成。先打开 general-omr/report.html。
47音跨谱表长华彩已源图核对，前置和弦／下一系统不在核准范围。原193+96个开发片段事件保持。
新作品Nocturne Op9 No2冻结测试失败，64音段只输出60；8va未处理，末四音时值错误。
真实像素反证3/4通过，谱号擦除测试失败，不要把输出或XSD当音乐正确。
本包含当前拥有源码／权重／真实缓存输入／评估参考／失败结果；实际运行仍需本机homr/optimal-omr及Python依赖。
PDF来自Mutopia，作者评估源码与署名许可随原件保留；该源码仅评估使用，未供图像推理。
所有候选均未自动核准。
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
    for base in [snap,folder/'checks-run1',folder/'ordinary-final',folder/'previews',folder/'new-work',folder/'nocturne-independent-test',folder/'evidence-controls']:
        for p in base.rglob('*'):
            if '__pycache__'not in p.parts:include(p)
    for p in folder.glob('*'):
        if p.name!='delivery-integrity.json' and p.suffix in ['.json','.py','.cjs','.diff','.png','.txt','.html']:include(p)
    for p in ROOT.glob('*.py'):include(p)
    for name in ['README.md','NEXT.md','ACCEPTANCE.md','evaluation-summary.json','report-preview.png','render_report.cjs']:include(ROOT/name)
    for name in ['reference/rhapsody2-p5-cadenza47-manual.json','reference/nocturne-op9-no2-cadenza64-manual-author-source.json','reference/liszt-p5-chromatic-manual.json','reference/liszt-cadenza-complete-manual.json']:include(ROOT/name)
    archive=ROOT/'general-omr-round7-crossstaff47-ledger-tested-20261111.zip'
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
