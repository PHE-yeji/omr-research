"""Keep the raw reference score while accurately describing its scope."""
from pathlib import Path

O=Path(__file__).resolve().parent;p=O/'finalize.py';s=p.read_text();marker="'schumann_raw_midi_is_not_a_pure_note_error_rate':True,"
assert marker not in s
anchor="'schumann_complete_cached_pages':2,";assert s.count(anchor)==1;s=s.replace(anchor,anchor+marker)
anchor='舒曼完整缓存两页389/401、MIDI125/479仍有错误；';assert s.count(anchor)==1;s=s.replace(anchor,'舒曼完整缓存两页389/401、原始参考MIDI对照125/479；该对照也含倚音分配／导入差异，另行记录；')
anchor='舒曼仍未全对，较小叠印、任意字体、源图表达排版与自由华彩全正确仍不能保证。';assert s.count(anchor)==1
s=s.replace(anchor,anchor+'舒曼第9小节的原图主音写为二分音符，没有相应2:1；参考XML却将它压缩成一拍并改变了后续声部安排。原始分数保持，但不能把125/479单独解释为纯粹的识别错误率，也不能为了匹配它而加入未印出的连音比例。')
anchor='<a href="round67/upstream-findings.md">上游问题和标准依据</a>';assert s.count(anchor)==1;s=s.replace(anchor,anchor+' · <a href="round67/schumann-ornament-interpretation.md">舒曼倚音分配差异</a>')
p.write_text(s,encoding='utf-8');print('Updated report scope without modifying candidate, reference or inference')
