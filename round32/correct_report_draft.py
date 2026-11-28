from pathlib import Path
p=Path(__file__).with_name('finalize.py');s=p.read_text(encoding='utf-8')
for a,b in [('==22','==21'),('/22','/21'),('22个','21个'),('22小节','21小节'),('64–85','64–84'),('参考展开序号','参考文件序号'),('原谱与展开参考映射','原谱与候选空结构映射')]:s=s.replace(a,b)
s=s.replace('独立导入实响为{independent}，其分母受连音线合并影响，和原谱单独书写的音符总数不同。','保留反复标记的逐小节独立导入匹配{independent}，但实际生成443次事件，参考为387次；仅18/21小节完全相同。去反复评价对照为387/387、21/21，这不是原始播放通过。')
s=s.replace('参考MusicXML展开了反复段。本轮按原始LilyPond和实际PDF逐段确认21个书写小节的映射，反复副本不增加原谱样本数。','参考MusicXML保留反复结构，包含编号0的弱起。本轮按原始LilyPond和实际PDF确认21个书写小节，标签64–84。候选多出4个没有音符的小节，其中3个仅有反复线、1个仅有换行与调号；评价对齐这些空结构后为387/387，未经对齐的原始小节序号仅112/387。原文件未改写，结构仍判失败。')
s=s.replace('原始LilyPond与PDF确认展开反复的映射','原始LilyPond与PDF确认21个书写小节映射；候选多4个空结构小节')
s=s.replace("'native_first_result':native,","'native_first_result':native,'native_no_repeat_control':ev['native_no_repeat_evaluation_only_totals']['candidate'],")
p.write_text(s,encoding='utf-8')
