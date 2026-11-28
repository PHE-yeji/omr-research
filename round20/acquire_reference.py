"""Fetch publisher reference only after immutable first-run verification."""
import datetime,hashlib,json,urllib.request
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin
ROOT=Path(__file__).resolve().parents[1];out=ROOT/'round20/new-work';assert (out/'first-inference-frozen-result.json').exists()
class Links(HTMLParser):
    def __init__(self):super().__init__();self.urls=[]
    def handle_starttag(self,tag,attrs):
        if tag=='a':self.urls.extend(v for k,v in attrs if k=='href')
page='https://noctavepiano.com/en/sheet-music/chopin-nocturne-op15-2/'
p=Links();p.feed(urllib.request.urlopen(page,timeout=45).read().decode())
urls=[urljoin(page,u)for u in p.urls if u.lower().endswith(('.mxl','.musicxml','.xml'))];print(urls)
assert len(set(urls))==1;url=urls[0]
data=urllib.request.urlopen(url,timeout=45).read();suffix=Path(url).suffix;target=out/('evaluation-only-publisher'+suffix);assert not target.exists();target.write_bytes(data)
record={'url':url,'file':str(target),'sha256':hashlib.sha256(data).hexdigest(),'acquired_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'after_first_inference_verified':True,'reference_used_by_inference':False}
(out/'reference-intake.json').write_text(json.dumps(record,indent=2));print(json.dumps(record,indent=2))
