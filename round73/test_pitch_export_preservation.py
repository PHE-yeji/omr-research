"""Pitch-only source fixes must not reinterpret a slur as a tie."""
import argparse
import copy
import json
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
def canonical(root):
    root=copy.deepcopy(root)
    for n in root.iter():
        n.tail=None
        if n.text is not None and not n.text.strip():n.text=None
    for n in root.iter('note'):
        for child in list(n):
            if child.tag in ['pitch','accidental']:n.remove(child)
    return ET.tostring(root)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--cohort',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(exist_ok=False)
    checks=[]
    for r in json.loads((a.cohort/'results.json').read_text())['pages']:
        original=ROOT/f'round73/copisteria-first-v1/{r["work"]}/page-{r["page"]:02}/source.musicxml'
        before=ET.parse(original).getroot();after=ET.parse(r['candidate']).getroot()
        checks.append({'work':r['work'],'page':r['page'],
            'all_slurs_ties_marks_attributes_and_clocks_exact':canonical(before)==canonical(after)})
    result={'checks':checks,'all_passed':all(c['all_slurs_ties_marks_attributes_and_clocks_exact']for c in checks)}
    (a.out/'results.json').write_text(json.dumps(result,indent=2))
    print('non-pitch preservation:',sum(c['all_slurs_ties_marks_attributes_and_clocks_exact']for c in checks),'/',len(checks))
    assert result['all_passed']
