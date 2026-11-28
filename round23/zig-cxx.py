import subprocess,sys
from pathlib import Path
zig=Path(__file__).resolve().parent/"buildtools/ziglang/zig.exe"
args=sys.argv[1:]
extra=["-include","F:/workspace/omr-research/verovio-pr4542/include/win32/win_time.h"] if any(a.replace("\\","/").endswith("/src/vrv.cpp") for a in args) else []
raise SystemExit(subprocess.run([str(zig),"c++","-target","x86_64-windows-gnu"]+extra+args).returncode)
