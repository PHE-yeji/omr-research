"""Map model source coordinates to MusicXML notes, including repeated graces.

Note identity is ordinal, never just (onset,pitch): many grace notes share the
same onset. Chord-order differences are permitted only for identical pitch /
grace multisets; no predicted note is silently dropped to make alignment fit.
"""
import collections
import sys
from pathlib import Path
from fractions import Fraction

LIFTS={'_':0,'b':-1,'#':1,'bb':-2,'##':2,'N':0,'n':0,'.':0}

def replay_identity(root,voices):
    """Recover provenance through the actual generator, only on exact replay.

    Rebalancing voices and sorting chord pitches is not an identity guess.
    Tag each input symbol while replaying the unmodified owning generator;
    accept tags only when every resulting pitched event equals the input XML.
    """
    sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'homr'))
    import homr.music_xml_generator as generator
    from homr.transformer.vocabulary import EncodedSymbol
    built=[];indexed={}
    for pi,voice in enumerate(voices,1):
        symbols=[]
        for ti,t in enumerate(voice):
            symbol=EncodedSymbol(**{k:t[k] for k in ['rhythm','pitch','lift','articulation','slur','position']})
            symbol._omr_source=(pi,ti)
            symbols.append(symbol);indexed[(pi,ti)]={**t,'token_index':ti}
        built.append(symbols)
    original=generator.build_note_or_rest
    def tagged(model_note,*args,**kwargs):
        note=original(model_note,*args,**kwargs)
        identity=getattr(model_note,'_omr_source',None)
        if identity is not None:note.set('omr-source-token',str(identity[0])+':'+str(identity[1]))
        return note
    try:
        generator.build_note_or_rest=tagged
        replay=generator.generate_xml(generator.XmlGeneratorArguments(),built,'')
    finally:generator.build_note_or_rest=original
    actual_notes=read_notes(root);replayed_notes=read_notes(replay)
    fields=['part','measure','staff','voice','onset','duration','grace','chord','step','alter','octave','clef']
    if len(actual_notes)!=len(replayed_notes):return None
    matched=[]
    for actual,generated in zip(actual_notes,replayed_notes):
        if any(actual[k]!=generated[k] for k in fields):return None
        token_id=generated['node'].get('omr-source-token')
        if token_id is None:return None
        identity=tuple(map(int,token_id.split(':')))
        matched.append({**actual,'token':indexed[identity],'alignment':'verified_generator_replay'})
    return matched

def read_notes(root):
    notes=[]
    for pi,part in enumerate(root.findall('part'),1):
        clefs={};divisions=1
        for mi,measure in enumerate(part.findall('measure'),1):
            cursor=Fraction(0);last=Fraction(0)
            for child in measure:
                if child.tag=='attributes':
                    if child.findtext('divisions'):divisions=int(child.findtext('divisions'))
                    for c in child.findall('clef'):
                        clefs[c.get('number','1')]=(c.findtext('sign'),int(c.findtext('line','2')),int(c.findtext('clef-octave-change','0')))
                elif child.tag in ['backup','forward']:
                    d=Fraction(int(child.findtext('duration','0')),divisions)
                    cursor+=d*(-1 if child.tag=='backup' else 1)
                elif child.tag=='note':
                    grace=child.find('grace') is not None
                    chord=child.find('chord') is not None
                    onset=last if chord else cursor
                    if not chord:last=onset
                    duration=Fraction(int(child.findtext('duration','0')),divisions)
                    if child.find('pitch') is not None:
                        staff=child.findtext('staff','1')
                        notes.append({'node':child,'part':pi,'measure':mi,'staff':staff,
                                      'voice':child.findtext('voice','1'),'onset':str(onset),
                                      'duration':str(duration),'grace':grace,'chord':chord,
                                      'step':child.findtext('pitch/step'),
                                      'alter':int(float(child.findtext('pitch/alter','0'))),
                                      'octave':int(child.findtext('pitch/octave')),
                                      'clef':clefs.get(staff)})
                    if not grace and not chord:cursor+=duration
    return notes

def align(root,voices):
    replayed=replay_identity(root,voices)
    if replayed is not None:return replayed,[]
    xml=read_notes(root);grouped=collections.defaultdict(list)
    for n in xml:grouped[(n['part'],n['measure'],n['staff'])].append(n)
    tokens=collections.defaultdict(list)
    for pi,voice in enumerate(voices,1):
        mi=1
        for ti,s in enumerate(voice):
            if 'barline' in s['rhythm'] or 'repeat' in s['rhythm']:mi+=1
            elif s['rhythm'].startswith('note'):
                pitch=s['pitch']
                if len(pitch)<2 or not pitch[1:].isdigit() or s['lift'] not in LIFTS:continue
                staff='2' if s['position'].startswith('lower') else '1'
                tokens[(pi,mi,staff)].append({**s,'step':pitch[0],'octave':int(pitch[1:]),
                                              'alter':LIFTS[s['lift']],'grace':'G' in s['rhythm'],'token_index':ti})
    def sig(n):return (n['step'],n['alter'],n['octave'],n['grace'])
    matched=[];rejected=[]
    for key,nn in grouped.items():
        tt=tokens.get(key,[])
        if len(nn)!=len(tt) or collections.Counter(map(sig,nn))!=collections.Counter(map(sig,tt)):
            rejected.append({'part_measure_staff':key,'reason':'nonidentical_note_multisets','xml_notes':len(nn),'tokens':len(tt)})
            continue
        if list(map(sig,nn))==list(map(sig,tt)):
            pairs=zip(nn,tt);quality='exact_sequence'
        else:
            bypitch=collections.defaultdict(collections.deque)
            for t in tt:bypitch[sig(t)].append(t)
            pairs=((n,bypitch[sig(n)].popleft()) for n in nn);quality='pitch_multiset_occurrence'
        for n,t in pairs:
            matched.append({**n,'token':t,'alignment':quality})
    return matched,rejected
