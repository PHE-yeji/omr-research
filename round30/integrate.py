"""Integrate the unchanged source planner with narrower output guards."""
import ast,hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round30';snapshot=OUT/'before-integration';snapshot.mkdir(exist_ok=True)
old=json.loads((ROOT/'round29/production-frozen.json').read_text())
for r in old:assert hashlib.sha256(Path(r['path']).read_bytes()).hexdigest()==r['sha256'],r['path']
shutil.copy2(ROOT/'run_free_cadenza.py',snapshot/'run_free_cadenza.py')
prototype=(OUT/'numbered_clock.py').read_text(encoding='utf-8');new=prototype
new=new.replace('Prototype only. No reference','Experimental optional pass. No reference')
new=new.replace('current=read_notes(root);changes=[];withheld=[]','current=read_notes(root);changes=[];withheld=[];already_correct=[]')
oldmatch="old=original[row['ordinal']];matches=[n for n in actual if all(n[k]==old[k]for k in ['part','measure','staff','voice','onset','duration','grace','chord','step','alter'])and n['octave']in [old['octave'],old['octave']+1,old['octave']-1]]"
newmatch="""old=original[row['ordinal']];j=unit['rows'].index(row);target_onset=F(unit['start'])+j*F(unit['duration'])
                matches=[n for n in actual if all(n[k]==old[k]for k in ['part','measure','staff','voice','grace','chord','step','alter'])and (n['onset'],n['duration'])in [(old['onset'],old['duration']),(str(target_onset),unit['duration'])]and n['octave']in [old['octave'],old['octave']+1,old['octave']-1]]"""
assert new.count(oldmatch)==1;new=new.replace(oldmatch,newmatch)
anchor="        part=root.findall('part')[pr['part']-1];m=part.findall('measure')[pr['measure']-1];div=1"
insert="""        # Uniform full rails cannot override independently read extra beams.
        # Only a final bare-stem sample beyond a proved rail endpoint may
        # have read quarter; its actual stem must match the source contact.
        for unit in pr['units']:
            if not unit.get('beam_proof'):continue
            for j,row in enumerate(unit['rows']):
                vp=row['proof'];contacts=unit['beam_proof']['actual_contacts']
                endpoint_quarter=j==len(unit['rows'])-1 and vp['type']=='quarter'and vp['beam_level']==0
                if vp['type']!=unit['type']and not endpoint_quarter:valid=False;break
                if not any(abs(c['stem_x']-vp['stem']['x'])<.3*unit['beam_proof']['actual_rails'][0]['unit']for c in contacts):valid=False;break
        if not valid:withheld.append({'measure':pr['measure'],'reason':'source_local_value_or_stem_conflict'});continue
        equal=True
        for unit in pr['units']:
            for j,row in enumerate(unit['rows']):
                n=bindings[row['ordinal']];node=n['node'];ratio=unit['ratio']
                equal &= F(n['onset'])==F(unit['start'])+j*F(unit['duration'])and n['duration']==unit['duration']and node.findtext('type')==unit['type']and len(node.findall('dot'))==unit['dots']and node.findtext('time-modification/actual-notes')==(str(ratio[0])if ratio else None)and node.findtext('time-modification/normal-notes')==(str(ratio[1])if ratio else None)
        if equal:already_correct.append(pr['measure']);continue
"""
assert new.count(anchor)==1;new=new.replace(anchor,insert+anchor)
oldnotes="""                    for tag in ['dot','time-modification']:
                        for e in node.findall(tag):node.remove(e)"""
newnotes="""                    for tag in ['dot','time-modification','beam','stem']:
                        for e in node.findall(tag):node.remove(e)"""
assert new.count(oldnotes)==1;new=new.replace(oldnotes,newnotes)
beforeappend="                    children.append(node)"
beamwrite="""                    stem=ET.Element('stem');stem.text='up'if row['proof']['up']else'down'
                    insert=next((k for k,e in enumerate(node)if e.tag in ['notehead','staff','notations','lyric']),len(node));node.insert(insert,stem)
                    if unit.get('beam_proof'):
                        count=unit['beam_proof']['count']
                        for level in range(1,count+1):
                            beam=ET.Element('beam',{'number':str(level)});beam.text='begin'if j==0 else'end'if j==len(unit['rows'])-1 else'continue'
                            insert=next((k for k,e in enumerate(node)if e.tag in ['notations','lyric']),len(node));node.insert(insert,beam)
"""
assert new.count(beforeappend)==1;new=new.replace(beforeappend,beamwrite+beforeappend)
new=new.replace("return {'changes':changes,'withheld':withheld,'reference_used':False}","return {'changes':changes,'withheld':withheld,'already_correct_measures':already_correct,'reference_used':False}")
getplan=lambda s:next(n for n in ast.parse(s).body if isinstance(n,ast.FunctionDef)and n.name=='plan')
assert ast.dump(getplan(prototype),include_attributes=False)==ast.dump(getplan(new),include_attributes=False)
(ROOT/'rhythm/source_numbered_clock.py').write_text(new,encoding='utf-8')
runner=(ROOT/'run_free_cadenza.py').read_text(encoding='utf-8')
line="    ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()"
assert runner.count(line)==1;runner=runner.replace(line,"    ap.add_argument('--source-numbered-clock',action='store_true',help='Experimental: reread complete single-voice staff streams and prove printed tuplet intervals from an independent source accompaniment')\n"+line)
runner=runner.replace("              'source_closed_octave_transfer_enabled':args.source_closed_octaves,","              'source_closed_octave_transfer_enabled':args.source_closed_octaves,\n              'source_numbered_clock_enabled':args.source_numbered_clock,")
anchor="        schema.assertValid(etree.parse(str(candidate)))"
step="""        numbered_measures=[];numbered_audit={'changes':[],'withheld':[],'already_correct_measures':[]}
        if args.source_numbered_clock:
            from source_numbered_clock import plan as plan_numbered,apply as apply_numbered
            numbered_plan=plan_numbered(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,beams,graph['octave_spans'])
            (folder/'source-numbered-clock-plan.json').write_text(json.dumps(numbered_plan,indent=2))
            if numbered_plan['proposals']:
                shutil.copy2(candidate,folder/'candidate-before-source-numbered-clock.musicxml')
                numbered_audit=apply_numbered(numbered_plan,candidate,candidate)
            (folder/'source-numbered-clock-audit.json').write_text(json.dumps(numbered_audit,indent=2))
            numbered_measures=[p['measure']for p in numbered_audit['changes']]
"""
assert runner.count(anchor)==1;runner=runner.replace(anchor,step+anchor)
runner=runner.replace('|set(closed_octave_measures)),','|set(closed_octave_measures)|set(numbered_measures)),')
runner=runner.replace("             'source_closed_octave_measures':closed_octave_measures,","             'source_numbered_clock_measures':numbered_measures,\n             'source_numbered_clock_withheld':len(numbered_audit['withheld']),\n             'source_closed_octave_measures':closed_octave_measures,")
(ROOT/'run_free_cadenza.py').write_text(runner,encoding='utf-8')
(OUT/'integration.json').write_text(json.dumps({'prototype_source_plan_function_ast_identical':True,'old74files_verified_before_changes':True,'new_option':'--source-numbered-clock','source_inference_unchanged':True,'production_output_has_additional_value_guard_and_noop_preservation_and_actual_beams':True},indent=2))
print('Integrated optional source numbered clock; source planner AST unchanged.')
