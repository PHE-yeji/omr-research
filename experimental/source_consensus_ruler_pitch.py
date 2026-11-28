"""Read pitch against five measured long lines and proved lattice ledger strokes."""
from source_crosschecked_staff_ruler import measured_lines

def read(gray,head,staff,clef,unit,shape=None):
    if clef is None:return None
    lines=shape.get('actual_line_proofs')if shape is not None else None
    if lines is None:lines=measured_lines(gray,head,staff,unit)
    if lines is None:return None
    proof=lines['proofs'];staffproof=[p for p in proof if p['kind']=='actual_long_staff_stroke']
    if len(staffproof)!=5:return None
    ys=[p['y']for p in staffproof];u=lines['ruler_unit'];x,y=head['center'];sign,line,octave=clef;reference={'G':32,'F':24,'C':28}.get(sign)
    if reference is None or not 1<=line<=5:return None
    raw=reference-2*(line-1)+7*octave+(ys[-1]-y)/(u/2);index=round(raw);residual=abs(index-raw)
    if residual>.3:return None
    outside=min(abs(y-ys[0]),abs(y-ys[-1]))if y<ys[0]or y>ys[-1]else 0
    ledgers=[p for p in proof if p['kind']=='actual_lattice_ledger_stroke']
    if outside>1.3*u and not any(abs(p['y']-y)<.65*u for p in ledgers):return None
    return {'index':index,'raw_index':raw,'residual':residual,'method':'five_measured_long_staff_lines_and_fixed_lattice_ledgers','actual_ruler_proof':lines,'unconstrained_ledger_refit_not_used':True,'reference_used':False}
