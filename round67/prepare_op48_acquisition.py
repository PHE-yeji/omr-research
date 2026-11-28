from pathlib import Path

O=Path(__file__).resolve().parent
s=(O/'acquire_unseen_work.py').read_text().replace('unseen-liebestraum','unseen-op48no1').replace('liszt-reve-d-amour-3','chopin-nocturne-op48-1').replace('Liszt Liebestraum No.3 full edition','Chopin Nocturne Op.48 No.1 full edition').replace('assert pages==8','assert pages==6')
(O/'acquire_op48.py').write_text(s)
print('Prepared acquisition of untouched full six-page work')
