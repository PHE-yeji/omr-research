from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'rhythm/source_flag_values.py').read_text(encoding='utf-8').replace("a[:,:edge]=False if up else a[:,:edge]\n                if not up:a[:,-edge:]=False","a[:,:edge]=False")
source=source.replace("else:xa,xb=round(x-1.8*u),round(x-.15*u);ya,yb=round(max(fy-3.3*u,hy+.5*u)),round(fy+.15*u)","else:xa,xb=round(x+.15*u),round(x+1.8*u);ya,yb=round(max(fy-3.3*u,hy+.5*u)),round(fy+.15*u)")
source=source.replace("distance=(xx+xa-x)if up else(x-(xx+xa+w))","distance=xx+xa-x")
(ROOT/'round26/flag_values.py').write_text(source,encoding='utf-8')
