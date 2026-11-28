from pathlib import Path
p=Path(__file__).resolve().parent/'finalize.py';s=p.read_text();s=s.replace('新补音没有让整曲MIDI匹配数增加，因为其他错误仍影响播放时间线。','新补音没有让整曲MIDI匹配数增加，整曲仍有其他播放错误。');p.write_text(s)
