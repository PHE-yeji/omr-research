from pathlib import Path
OUT=Path(__file__).resolve().parent
for name in ['finalize.py','test_wrapper.py']:
    p=OUT/name;s=p.read_text()
    s=s.replace('round59/actual-complete-schumann','round59/actual-complete-schumann-v2').replace('round59/cached-complete-mendelssohn','round59/cached-complete-mendelssohn-v2')
    s=s.replace("OUT/'actual-complete-schumann/","OUT/'actual-complete-schumann-v2/").replace("'cached-complete-mendelssohn']","'cached-complete-mendelssohn-v2']")
    s=s.replace("prototype-frozen-v2.json","prototype-frozen-v3.json")
    p.write_text(s)
# Preserve the proof-replay tests; repeat them after owning-route correction.
p=OUT/'test_reflow.py';s=p.read_text().replace('reflow-controls-{a.shard}-v4','reflow-controls-{a.shard}-v5');p.write_text(s)
