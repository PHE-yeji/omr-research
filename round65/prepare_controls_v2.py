from pathlib import Path

R=Path(__file__).resolve().parents[1];O=R/'round65'
s=(O/'test_domain.py').read_text().replace('domain-controls-v1','domain-controls-v2').replace('import source_symbol_owned_hollow_cluster as prototype','import source_symbol_owned_hollow_cluster_v2 as prototype')
(O/'test_domain_v2.py').write_text(s)
s=(O/'development.py').read_text().replace("candidate_before_recovered_chord","candidate_before_document_context").replace('-v1','-v2')
(O/'development_v2.py').write_text(s)
print('Prepared v2 controls and composed development; v1 remains retained')
