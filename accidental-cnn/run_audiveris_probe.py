"""Run existing local Audiveris as an independent glyph-level comparison."""
import concurrent.futures,hashlib,json,os,subprocess,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent
LAUNCHER=Path(r'F:\workspace\audiveris\app\build\install\app\bin\Audiveris.bat')
env=dict(os.environ,JAVA_HOME=r'F:\workspace\.tools\jdk-25.0.5+8',TESSDATA_PREFIX=r'F:\workspace\audiveris\app\dev\tessdata')
def run(name):
    image=ROOT.parent.parent/'reuse-validation/runs'/name/'source.png';folder=ROOT/'audiveris-probe'/name;folder.mkdir(parents=True,exist_ok=True)
    command=[str(LAUNCHER),'-batch','-transcribe','-export','-save','-output',str(folder),'--',str(image)]
    start=time.perf_counter()
    with (folder/'run.log').open('w',encoding='utf-8')as stream:
        process=subprocess.run(command,env=env,stdout=stream,stderr=subprocess.STDOUT,timeout=300)
    result={'case':name,'source_sha256':hashlib.sha256(image.read_bytes()).hexdigest(),'command':command,
            'exit_code':process.returncode,'seconds':round(time.perf_counter()-start,2),
            'omr_files':[str(p)for p in folder.glob('*.omr')],'whole_score_accuracy_verified':False}
    (folder/'result.json').write_text(json.dumps(result,indent=2));print(json.dumps(result),flush=True);return result
with concurrent.futures.ThreadPoolExecutor(2)as pool:rows=list(pool.map(run,['liebestraum3-p02','liebestraum3-p05']))
(ROOT/'audiveris-probe/results.json').write_text(json.dumps(rows,indent=2))
