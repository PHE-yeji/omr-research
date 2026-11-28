"""Package the exact current code, inputs and tested results without models/JDK installations."""
import hashlib,json,re,shutil,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def main():
    folder=ROOT/'round8';snap=folder/'code';snap.mkdir(exist_ok=True)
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
    readme='''第八轮：通用目标仍未完成。先打开 general-omr/report.html。
Op9 No2开发华彩64/64音高与64书写值源图核准；前置和弦／伴奏不在核准范围。原193+96+47核准片段保持。
新作品Op27 No2冻结测试失败，真实两组七连音应14次28头，基线12次24头且没有7:6比例。
4/4本轮真实像素反证通过，8/8普通页未误选；旧谱号擦除反证缺口仍未解决。
本包含当前拥有源码／权重／输入缓存／评估参考／成功与失败结果；运行仍需本机homr/optimal-omr及Python依赖。
PDF与作者评估源来自Mutopia，作者署名许可保留；作者音符源码只在评估侧使用，不提供推理。
原Op53新完整节奏入口尚未全14页重新验收。候选均未自动核准。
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
    for base in [snap,folder/'checks-run1',folder/'ordinary-final',folder/'previews',folder/'new-work',folder/'op27-independent-test',folder/'runner-nocturne',folder/'evidence-controls']:
        for p in base.rglob('*'):
            if '__pycache__'not in p.parts:include(p)
    for p in folder.glob('*'):
        if p.name!='delivery-integrity.json' and p.suffix in ['.json','.py','.cjs','.diff','.png','.txt','.html']:include(p)
    for p in ROOT.glob('*.py'):include(p)
    for name in ['README.md','NEXT.md','ACCEPTANCE.md','evaluation-summary.json','report-preview.png','render_report.cjs']:include(ROOT/name)
    for name in ['reference/rhapsody2-p5-cadenza47-manual.json','reference/nocturne-op9-no2-cadenza64-manual-author-source.json','reference/op27-no2-last-two-septuplets-manual-author-source.json','reference/liszt-p5-chromatic-manual.json','reference/liszt-cadenza-complete-manual.json']:include(ROOT/name)
    archive=ROOT/'general-omr-round8-short-beams64-source-checked-20261111.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6)as z:
        for p in sorted(included):z.write(p,'general-omr/'+p.relative_to(ROOT).as_posix())
        for name,case in [('nocturne-op9-page03',ROOT/'round7/nocturne-independent-test/baseline/page-03'),('rhapsody-p02',ROOT/'round5/rhapsody-test/baseline/page-02'),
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
