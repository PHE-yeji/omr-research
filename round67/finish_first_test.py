"""Wait for this exact live inference process, then seal before evaluation."""
import argparse
import ctypes
from ctypes import wintypes
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

R=Path(__file__).resolve().parents[1];O=R/'round67';N=O/'unseen-op48no1';ap=argparse.ArgumentParser();ap.add_argument('--pid',type=int,required=True);a=ap.parse_args();state=N/'finish-controller.json';assert not state.exists(),'Inspect earlier controller state before any retry'
assert not(N/'first-seal.json').exists()and not(N/'evaluation-only-publisher.musicxml').exists()
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();frozen=json.loads((N/'frozen-before-acquisition.json').read_text());assert len(frozen)==273 and all(sha(q['path'])==q['sha256']for q in frozen)
q=subprocess.run(['powershell','-NoProfile','-Command',f"Get-CimInstance Win32_Process -Filter 'ProcessId={a.pid}' | Select-Object ProcessId,CommandLine | ConvertTo-Json -Compress"],capture_output=True,text=True,encoding='utf-8',errors='replace',creationflags=subprocess.CREATE_NO_WINDOW,check=True);process=json.loads(q.stdout);assert process['ProcessId']==a.pid and 'run_source_supported.py'in process['CommandLine']and 'unseen-op48no1/first-inference'in process['CommandLine'].replace('\\','/')
k=ctypes.WinDLL('kernel32',use_last_error=True);k.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD];k.OpenProcess.restype=wintypes.HANDLE;k.GetExitCodeProcess.argtypes=[wintypes.HANDLE,ctypes.POINTER(wintypes.DWORD)];k.GetExitCodeProcess.restype=wintypes.BOOL;k.CloseHandle.argtypes=[wintypes.HANDLE];handle=k.OpenProcess(0x1000,False,a.pid);assert handle,'Exact live inference process must be queryable'
record={'controller_pid':os.getpid(),'inference_pid':a.pid,'inference_command':process['CommandLine'],'stage':'waiting_for_confirmed_live_inference','reference_acquisition_forbidden_until_complete_first_seal':True,'started_local':time.strftime('%Y-%m-%d %H:%M:%S'),'completed_pages':0}
def save():state.write_text(json.dumps(record,indent=2))
save();started=time.monotonic();last=-1
try:
 while True:
  code=wintypes.DWORD();assert k.GetExitCodeProcess(handle,ctypes.byref(code))
  manifest=N/'first-inference/manifest.json'
  try:m=json.loads(manifest.read_text());pages=len(m.get('pages',[]))
  except(FileNotFoundError,json.JSONDecodeError):pages=0
  if pages!=last:
   record.update(completed_pages=pages,last_observed_local=time.strftime('%Y-%m-%d %H:%M:%S'));save();print(json.dumps({'confirmed_process_live':code.value==259,'completed_pages':pages,'expected_pages':6}),flush=True);last=pages
  if code.value!=259:record['inference_exit_code']=code.value;break
  if time.monotonic()-started>7200:
   record['stage']='observation_timeout_process_not_declared_stopped';save();raise TimeoutError('Re-poll the original inference process/handle; do not restart it')
  time.sleep(5)
 record['stage']='inference_terminal';save();assert record['inference_exit_code']==0,'Retain failed first inference; no reference will be downloaded'
 m=json.loads(manifest.read_text());assert m['complete_pdf_pages']==len(m['pages'])==6
 def run(script,log):
  record['stage']=script;save()
  with open(log,'x',encoding='utf-8')as output:subprocess.run([sys.executable,'-X','utf8',str(O/script)],cwd=R,stdout=output,stderr=subprocess.STDOUT,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
 run('seal_new_work.py',N/'first-seal.log')
 assert(N/'first-seal.json').exists()
 run('evaluate_new_work.py',N/'first-evaluation.log')
 run('finalize.py',O/'finalize.log')
 record['stage']='preview_report.cjs';save()
 with open(O/'preview-report.log','x',encoding='utf-8')as output:subprocess.run(['node',str(O/'preview_report.cjs')],cwd=R,stdout=output,stderr=subprocess.STDOUT,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
 assert all(sha(q['path'])==q['sha256']for q in frozen)
 result=json.loads((N/'first-whole-work-evaluation.json').read_text());record.update(stage='completed_needs_visual_preview_inspection',completed_local=time.strftime('%Y-%m-%d %H:%M:%S'),new_work_strict=result['strict'],new_work_actual_midi=result['actual_midi'],general_goal_complete=False,all273_inputs_unchanged=True);save();print(json.dumps(record,indent=2),flush=True)
except BaseException as exc:
 record.update(controller_error=repr(exc),error_local=time.strftime('%Y-%m-%d %H:%M:%S'));save();raise
finally:k.CloseHandle(handle)
