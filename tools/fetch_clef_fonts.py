"""Fetch pinned generic clef template fonts plus their original licenses."""
import hashlib
import json
from pathlib import Path
import urllib.request

ROOT=Path(__file__).resolve().parents[1]


def main():
    manifest=json.loads((ROOT/'project-records/clef-fonts.json').read_text(encoding='utf8'))
    out=ROOT/'accidental-cnn/fonts';out.mkdir(parents=True,exist_ok=True)
    for row in manifest['files']:
        path=out/row['file']
        if path.exists():
            if hashlib.sha256(path.read_bytes()).hexdigest()!=row['sha256']:
                raise ValueError('Existing font/license differs; keep it and inspect before replacing: '+row['file'])
            print('Verified existing '+row['file']);continue
        request=urllib.request.Request(row['url'],headers={'User-Agent':'omr-research-clef-font-setup'})
        with urllib.request.urlopen(request,timeout=30)as response:data=response.read()
        if hashlib.sha256(data).hexdigest()!=row['sha256']:raise ValueError('Download hash differs: '+row['file'])
        path.write_bytes(data);print('Downloaded verified '+row['file'])


if __name__=='__main__':main()
