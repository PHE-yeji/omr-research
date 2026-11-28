"""Reproduce the isolated Audiveris source-fix/small-symbol comparison.

Accepts any local image/PDF. This exports experimental baseline or patched
results; successful execution never implies musical accuracy.
"""
import argparse,hashlib,json,os,subprocess,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('source',type=Path);ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--variant',choices=['baseline','pr1073','small-symbols','pr1073-small-symbols'],default='baseline')
    ap.add_argument('--app',type=Path,default=Path(r'F:\workspace\audiveris\app\build\install\app'))
    ap.add_argument('--jdk',type=Path,default=Path(r'F:\workspace\.tools\jdk-25.0.5+8'))
    ap.add_argument('--tessdata',type=Path,default=Path(r'F:\workspace\audiveris\app\dev\tessdata'))
    args=ap.parse_args();source=args.source.resolve();out=args.out.resolve()
    if not source.is_file():ap.error('Source is not a local file')
    if out.exists()and any(out.iterdir()):ap.error('Use an empty output folder')
    out.mkdir(parents=True,exist_ok=True)
    script=(args.app/'bin/Audiveris.bat').read_text()
    cp=next(line.split('=',1)[1]for line in script.splitlines()if line.startswith('set CLASSPATH='))
    cp=cp.replace('%APP_HOME%',str(args.app.resolve()))
    files=[args.app/'lib/audiveris.jar']
    if args.variant.startswith('pr1073'):
        overlay=ROOT/'round6/audiveris-pr1073-overlay'
        identity=json.loads((overlay/'binary-identity.json').read_text())
        if not all(Path(x['path']).exists()and hashlib.sha256(Path(x['path']).read_bytes()).hexdigest()==x['sha256']for x in identity['files']):
            ap.error('Baseline/overlay binary identity changed; rebuild the three upstream source files against the new baseline')
        cp=str(overlay/'classes')+';'+cp;files+=sorted((overlay/'classes').rglob('*.class'))
    command=[str(args.jdk/'bin/java.exe'),'--add-exports=java.desktop/sun.awt.image=ALL-UNNAMED',
             '--enable-native-access=ALL-UNNAMED','-Dsun.java2d.uiScale.enabled=true','-cp',cp,'Audiveris',
             '-batch','-transcribe','-export','-save','-output',str(out)]
    if args.variant.endswith('small-symbols'):
        command+=['-option','org.audiveris.omr.sheet.ProcessingSwitches.smallHeads=true',
                  '-option','org.audiveris.omr.sheet.ProcessingSwitches.smallBeams=true']
    command+=['--',str(source)]
    frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in files]
    result={'source':str(source),'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
            'variant':args.variant,'command':command,'binaries':frozen,'full_pitch_rhythm_accuracy_verified':False}
    (out/'manifest.json').write_text(json.dumps(result,indent=2))
    env=dict(os.environ,JAVA_HOME=str(args.jdk),TESSDATA_PREFIX=str(args.tessdata));started=time.perf_counter()
    with(out/'run.log').open('w',encoding='utf-8')as log:
        process=subprocess.run(command,env=env,stdout=log,stderr=subprocess.STDOUT)
    result.update(exit_code=process.returncode,seconds=round(time.perf_counter()-started,2))
    (out/'manifest.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k not in ['command','binaries']},indent=2))
    if process.returncode:raise SystemExit(process.returncode)

if __name__=='__main__':main()
