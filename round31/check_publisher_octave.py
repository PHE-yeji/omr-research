"""Renderer-only diagnosis; never pass reference answers to recognition."""
import hashlib,json,subprocess,sys,xml.etree.ElementTree as ET
from pathlib import Path
import verovio
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round23/upstream'));from xml_octave_audit import compare,expected
REPO=Path('F:/workspace/omr-research/verovio-pr4542');CLI=REPO/'build/cli-zig/verovio.exe';old=json.loads((ROOT/'round23/upstream/patch-results.json').read_text());assert hashlib.sha256(CLI.read_bytes()).hexdigest()==old['binary_sha256'];OUT=ROOT/'round31/publisher-octave-diagnosis';OUT.mkdir(exist_ok=True);ns={'m':'http://www.music-encoding.org/ns/mei'};results={}
for name,file in [('publisher',ROOT/'round29/unseen-op55no2/evaluation-only-last-page.musicxml'),('candidate',ROOT/'round31/op55-development.musicxml')]:
    root=ET.parse(file)
    for mi,m in enumerate(root.findall('part/measure'),1):
        for ni,n in enumerate(m.findall('note')):
            if n.find('pitch')is not None:n.set('id',f'{name}-m{mi}-n{ni}')
    xml=OUT/(name+'.musicxml');root.write(xml,encoding='utf-8');kit=verovio.toolkit();kit.setOptions({'inputFrom':'musicxml'});assert kit.loadFile(str(xml));baseline=OUT/(name+'-baseline.mei');baseline.write_text(kit.getMEI(),encoding='utf-8');patched=OUT/(name+'-patched.mei');cmd=[str(CLI),'-r',str(REPO/'data'),'-f','musicxml','-t','mei','-o',str(patched),str(xml)];r=subprocess.run(cmd,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=60);(OUT/(name+'-patched.log')).write_text(r.stdout+'\n'+r.stderr);assert r.returncode==0
    a,b=compare(xml,baseline),compare(xml,patched);target=[e for e in expected(xml)if e['measure']==6 and e['onset']=='0'and e['staff']=='1'and e['sounding_octave']in [3,4]];detail=[]
    for e in target:
        bn=ET.parse(baseline).find('.//m:note[@xml:id="'+e['id']+'"]',{'m':ns['m'],'xml':'http://www.w3.org/XML/1998/namespace'});pn=ET.parse(patched).find('.//m:note[@xml:id="'+e['id']+'"]',{'m':ns['m'],'xml':'http://www.w3.org/XML/1998/namespace'})
        if bn is not None and pn is not None:detail.append({**e,'pname':bn.get('pname'),'baseline_written_octave':bn.get('oct'),'baseline_sounding_octave':bn.get('oct.ges',bn.get('oct')),'patched_written_octave':pn.get('oct'),'patched_sounding_octave':pn.get('oct.ges',pn.get('oct'))})
    results[name]={'baseline_written_audit':[a['passes'],a['checked']],'patched_written_audit':[b['passes'],b['checked']],'source63_first_roles':detail};assert b['all_pass']
result={'renderer_test_only':True,'frozen_upstream_pr_head':old['pr_head'],'unchanged_prebuilt_binary_sha256':old['binary_sha256'],'results':results,'pdf_low_note_visual_written_octave':3,'publisher_musicxml_sounding_octave':4,'candidate_sounding_octave_kept':3,'source_pdf_producer_not_proven':True,'inference_reference_used':False,'recognition_score_not_increased_by_renderer_fix':True,'remaining_source_reference_discrepancy_requires_explicit_policy':True};(OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
