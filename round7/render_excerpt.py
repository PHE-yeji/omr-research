"""Render the selected source-checked run; baseline prefix remains unverified."""
import argparse,copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import verovio
ROOT=Path(__file__).resolve().parents[1]

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--folder',type=Path,required=True);args=ap.parse_args()
    out=ROOT/'round7/previews';out.mkdir(exist_ok=True)
    root=ET.parse(args.folder/'candidate.musicxml').getroot();part=root.find('part');mm=part.findall('measure');context={}
    for m in mm[:9]:
        for aa in m.findall('attributes'):
            for child in aa:
                if child.tag!='time':context[(child.tag,child.get('number',''))]=copy.deepcopy(child)
    for i,m in enumerate(mm,1):
        if i!=10:part.remove(m)
    inherited=ET.Element('attributes')
    for c in context.values():inherited.append(c)
    part.find('measure').insert(0,inherited)
    text=ET.Element('direction',{'placement':'above'});dt=ET.SubElement(text,'direction-type');ET.SubElement(dt,'words').text='Free cadenza: nominal written values; no fixed performance time. Prefix chord is baseline-derived.'
    part.find('measure').insert(1,text)
    xml=out/'rhapsody-cadenza47-excerpt.musicxml';ET.ElementTree(root).write(xml,encoding='utf-8',xml_declaration=True)
    kit=verovio.toolkit();kit.setOptions({'inputFrom':'musicxml','pageWidth':6500,'pageHeight':3100,'scale':40,'adjustPageHeight':True,'header':'none','footer':'none','breaks':'encoded'})
    assert kit.loadData(xml.read_text(encoding='utf-8'))
    for i in range(1,kit.getPageCount()+1):(out/f'rhapsody47-{i}.svg').write_text(kit.renderToSVG(i),encoding='utf-8')
    print(json.dumps({'pages':kit.getPageCount(),'excerpt':str(xml)}))

if __name__=='__main__':main()
