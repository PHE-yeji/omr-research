from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'round28/evaluate_unseen.py').read_text(encoding='utf-8').replace("ROOT/'round28/unseen-op62'","ROOT/'round29/unseen-op55no2'").replace("baseline/page-06/source.musicxml","baseline/page-05/source.musicxml").replace('86<=int(m.get(\'number\'))<=94','58<=int(m.get(\'number\'))<=67').replace('list(range(86,95))','list(range(58,68))').replace('range(1,10)','range(1,11)').replace("'source_label':mi+85","'source_label':mi+57").replace('Chopin Op62No1 Noctave last PDF page','Chopin Op55No2 Noctave last PDF page').replace("'source_page_labels':[86,94]","'source_page_labels':[58,67]").replace('frozen131_files_unchanged','frozen_files_unchanged')
exec(compile(source,str(ROOT/'round28/evaluate_unseen.py'),'exec'))
