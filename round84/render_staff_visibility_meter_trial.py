"""Apply declared MusicXML staff visibility to an imported MEI tree.

The installed importer consumes first-measure <attributes> as staffDefs, then
cannot see their staff-details when it builds the first measure. Later measures
also do not inherit that visibility. This bridge carries the declared state;
it changes only MEI staff/@visible, never any notes or rhythmic content.
"""
import copy
import xml.etree.ElementTree as ET
from fractions import Fraction as F


def _space_duration(duration):
    for value,name in [(F(8),'breve'),(F(4),'1'),(F(2),'2'),(F(1),'4'),(F(1,2),'8'),(F(1,4),'16'),(F(1,8),'32'),(F(1,16),'64'),(F(1,32),'128')]:
        for dots in range(4):
            if value*(2-F(1,2**dots))==duration:
                return dict(dur=name,**({'dots':str(dots)}if dots else{}))
    raise ValueError('Unsupported exact hidden-space duration; cannot guess rhythm')


def _carry_meters(xml,mei):
    """Carry later MusicXML meters into the scoped staffDefs they override.

    Initial MEI staffDefs have their own meters. A later common scoreDef meter
    does not override those staff meters, which is how this importer writes
    MusicXML changes. Keep the part/staff scopes and explicit print visibility.
    """
    ns={'m':'http://www.music-encoding.org/ns/mei'};prefix='{'+ns['m']+'}'
    measures=mei.findall('.//m:measure',ns);updates={};offset=0
    for part in xml.findall('part'):
        count=max([int(s.text)for s in part.findall('.//staves')]+[1]);last={}
        ms=part.findall('measure')
        if len(ms)!=len(measures):raise ValueError('Scoped meter columns cannot be matched')
        for i,m in enumerate(ms):
            for time in m.findall('attributes/time'):
                beats=time.findtext('beats');unit=time.findtext('beat-type')
                if beats is None or unit is None:raise ValueError('Unsupported unmetered scoped staff context')
                value=(beats,unit,time.get('print-object','yes'))
                numbers=[int(time.get('number'))]if time.get('number')else range(1,count+1)
                for number in numbers:
                    if i and last.get(number)!=value:updates.setdefault(i,[]).append((offset+number,value))
                    last[number]=value
        offset+=count
    parents={child:parent for parent in mei.iter()for child in parent};audit=[]
    for index,staffs in updates.items():
        definition=ET.Element(prefix+'scoreDef');group=ET.SubElement(definition,prefix+'staffGrp')
        for number,(beats,unit,shown)in staffs:
            staff=ET.SubElement(group,prefix+'staffDef',n=str(number))
            attrs=dict(count=beats,unit=unit)
            if shown=='no':attrs['visible']='false'
            ET.SubElement(staff,prefix+'meterSig',attrs)
            audit.append(dict(kind='scoped_meter',measure=index+1,mei_staff=number,beats=beats,beat_type=unit,printed=shown))
        target=measures[index];parent=parents[target];parent.insert(list(parent).index(target),definition)
    return audit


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
        state={};divisions=F(1)
        for i,(source,target)in enumerate(zip(ms,measures),1):
            if source.findtext('attributes/divisions')is not None:
                divisions=F(source.findtext('attributes/divisions'))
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
                    audit.append(dict(kind='staff_visibility',part=part.get('id'),measure=i,staff=number,mei_staff=staff_offset+number,before=old,after=visible))
                # A forward-only hidden part must retain its explicit duration.
                # The importer substitutes an mSpace; with polymetric staffDefs
                # that can last 4 beats even where XML carries only 2 beats.
                if visible=='false'and source.find('note')is None and source.find('backup')is None and source.findall('forward'):
                    if count!=1:raise ValueError('Partial-grand-staff silence needs explicit source ownership')
                    duration=sum((F(f.findtext('duration'))/divisions for f in source.findall('forward')),F(0))
                    spaces=staff.findall('.//m:mSpace',ns)
                    if len(spaces)!=1:raise ValueError('Hidden forward import is not one known full-bar mSpace')
                    space=spaces[0];previous=copy.deepcopy(space.attrib)
                    space.tag='{'+ns['m']+'}space'
                    space.attrib.update(_space_duration(duration))
                    units=duration*divisions
                    if units.denominator!=1:raise ValueError('Exact ppq duration cannot be represented')
                    space.set('dur.ppq',str(units.numerator))
                    audit.append(dict(kind='silent_forward_duration',part=part.get('id'),measure=i,staff=number,mei_staff=staff_offset+number,quarter_duration=str(duration),before=previous,after=copy.deepcopy(space.attrib)))
        staff_offset+=count
    if audit:audit.extend(_carry_meters(xml,result))
    return result,audit
