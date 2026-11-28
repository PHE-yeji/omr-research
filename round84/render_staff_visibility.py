"""Apply declared MusicXML staff visibility to an imported MEI tree.

The installed importer consumes first-measure <attributes> as staffDefs, then
cannot see their staff-details when it builds the first measure. Later measures
also do not inherit that visibility. This bridge carries the declared state;
it changes only MEI staff/@visible, never any notes or rhythmic content.
"""
import copy


def carry_visibility(xml,mei):
    result=copy.deepcopy(mei);audit=[]
    ns={'m':'http://www.music-encoding.org/ns/mei'}
    measures=result.findall('.//m:measure',ns)
    staff_offset=0
    for part in xml.findall('part'):
        ms=part.findall('measure')
        count=max([int(s.text)for s in part.findall('.//staves')]+[int(s.text)for s in part.findall('.//staff')]+[1])
        if not part.findall(".//staff-details[@print-object]"):
            staff_offset+=count;continue
        if len(ms)!=len(measures):raise ValueError('Imported MEI measure columns do not match MusicXML')
        state={}
        for i,(source,target)in enumerate(zip(ms,measures),1):
            for details in source.findall('attributes/staff-details'):
                show=details.get('print-object')
                if show not in ['yes','no']:continue
                numbers=[int(details.get('number'))]if details.get('number')else list(range(1,count+1))
                for number in numbers:state[number]='true'if show=='yes'else'false'
            for number,visible in state.items():
                staff=target.find(f'm:staff[@n="{staff_offset+number}"]',ns)
                if staff is None:raise ValueError('Imported MEI has no declared staff')
                old=staff.get('visible')
                if old!=visible:
                    staff.set('visible',visible)
                    audit.append(dict(part=part.get('id'),measure=i,staff=number,mei_staff=staff_offset+number,before=old,after=visible))
        staff_offset+=count
    return result,audit
