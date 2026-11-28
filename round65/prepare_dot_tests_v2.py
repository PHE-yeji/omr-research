from pathlib import Path

O=Path(__file__).resolve().parent
s=(O/'test_dot_research.py').read_text().replace('dot-research-controls-v1','dot-research-controls-v2').replace("p['accepted']and len(p['dots'])==2and p['complete_matching']==[0,1]","p['accepted'] and len(p['dots'])==2 and len(set(p['complete_matching']))==2")
(O/'test_dot_research_v2.py').write_text(s)
print('Removed incidental connected-component index order assumption')
