"""Record measured whole-note recovery and preserve unresolved full scope."""
import html
import json
from pathlib import Path
from urllib.parse import unquote
from html.parser import HTMLParser
from native_music import ROOT,sha

R=ROOT/'round99'
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
save=lambda p,x:Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8')

def main():
    verification=load(R/'verification-v2/results.json')
    assert verification['all32_replay_idempotence_schema_imported_clefs_pass']
    tests=[]
    for name,count in [('all-controls-final-v2.log',18),('round96-dependency-regression-v1.log',13)]:
        log=(R/name).read_text(encoding='utf-8')
        assert f'Ran {count} tests' in log and log.rstrip().endswith('OK')
        tests.append(dict(log=name,tests=count,passed=True))
    old=[]
    for version in list(range(82,91))+list(range(93,99)):
        manifest=load(ROOT/f'round{version}/checkpoint-files-v1.json')
        assert all(sha(i['path'])==i['sha256']for i in manifest)
        old.append(dict(round=version,files=len(manifest),unchanged=True))
    evaluation=load(R/'source-row-evaluation-v1.json')
    assert evaluation['all9_full_rows_equal']==7
    marks=load(R/'native-span-mark-delta-review-v1.json')
    assert len(marks)==2
    cohort=load(R/'current-exports32-v1/results.json')
    candidates=[]
    for page in cohort['pages']:
        if not page['new_notes']:continue
        relative=Path(page['candidate']).relative_to(ROOT).as_posix()
        candidates.append(f'<li>《借我》第{page["page"]}页：{len(page["new_notes"])}个音符 · <a href="{relative}">MusicXML</a></li>')
    text='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>相邻全音符漏音修复</title><style>body{max-width:1100px;margin:30px auto;padding:0 20px;font:17px/1.8 system-ui,"Microsoft YaHei",sans-serif;color:#252a29}img{max-width:100%;height:auto}a{color:#1e5b88}figure{margin:22px 0}pre{white-space:pre-wrap}table{border-collapse:collapse;width:100%}td,th{padding:9px;border-bottom:1px solid #ccc;text-align:left}</style>
    <h1>相邻全音符漏音：恢复3个真实源音符</h1>
    <p>2026-11-28。四份PDF的28页、三张图片和照片右页裁剪共32份输入完成同规则回放。仅《借我》第5、7页的3个小节变化，新增3个有原图证据的全音符，其余30份XML字节不变。所有已有音符节点与歌词节点保持原样。</p>
    <p>当前共7546个有音高节点、1171个歌词节点。这些是节点数，不是准确率。新原图流程在第5页复现2个恢复音符、第7页复现1个恢复音符；未输入谱名、预期音符数或参考文字。</p>
    <h2>为什么会漏</h2><p>同声部同拍的两个全音符都被模型判为独立起奏。原生节奏解码把第二个排到小节末，随后时长裁切将其丢弃。此前的修复只扩展了已经判成和弦成员的音符的水平搜索半径，无法处理“两枚都判成根音”的情况。</p>
    <p>原图还揭示了一个模板采样问题：下加线上的全音符在四档字体尺寸中，最佳预期覆盖率为0.79195，略低于0.8门槛。现在在原尺寸范围内遍历所有整数像素字号，空心、二分和实心竞争模板一视同仁，最佳覆盖率达0.85496；IOU、竞争差距和覆盖率门槛均未降低。</p>
    <p>恢复要求两个真实闭合白腔、无附属符干、原图尺线确认的相邻音级、同拍同声部读数、源谱号与调号证据，以及独立检测得到的组区域。只给原生写出器一个有证据的和弦决定；原始分数和坐标不改写。该组区域是整体佐证，不冒充每个符头都被单独检测。</p>
    <figure><img src="round99/new-whole-source-contact-v1.png" alt="3处相邻全音符的原谱上下文"><figcaption>3处实际原谱，复核后恢复的是右侧丢失成员。</figcaption></figure>
    <h2>候选与实际重排</h2><ul>'''+''.join(candidates)+'''</ul>
    <figure><img src="round99/verification-v2/jiewo-p5-after.png" alt="第5页恢复后的实际重排"></figure>
    <figure><img src="round99/verification-v2/jiewo-p5-layout-02.png" alt="第5页换页后的第二处恢复和弦"></figure>
    <figure><img src="round99/verification-v2/jiewo-p7-after.png" alt="第7页恢复后的实际重排"></figure>
    <h2>通过的检查</h2><p>32份候选全部通过代码重放、重复应用、MusicXML结构及实际导入谱号检查。3个新音符均在实际导入中作为全音符和弦成员存在；旧音符和旧歌词节点保持，恢复前后源身份可追踪。18项本轮测试、13项相关依赖回归通过。</p>
    <p>三个完整的单声部小节分别抽取为书面时值控制，实际导入均为两个同起点全音符。MIDI音高分别为59/61、59/61、71/73，起点均为0。导出MIDI的note-off在书面结束前一个tick，实际值如验证JSON记录。抽取时移除了跨小节的延音线、连线与歌词，因而这只证明所选小节的书面音值与起奏，不能证明原页的完整演奏节奏。</p>
    <p>重复执行的两个失败都已保留并修正：初次比较使用了会新增延音线的原生树，误拒绝已有候选；现按源身份重建“保留旧标记”的基线。另一个反例修改新恢复成员的音高后，旧校验仍接受；现已单独核对新成员的源音高与临时变音，禁止这种篡改。首版MIDI结束时间验证误假定结束点等于书面时长，也保留了失败日志并修正报告口径。</p>
    <h2>仍未通过的完整目标</h2><p>第5页两枚旧根音的延音线标记仍需原图曲线核对。当前转换完整保留了旧音符节点，而新原生解码会为这两枚根音增加start/stop；这项差异单独列为待验收，未以“恢复漏音”掩盖。</p>
    <p>本轮尚未把新和弦身份接回缺失歌词“喻”的绑定；“不言而喻啊”仍输出“不而啊”。9条完整行开发控制仍为7/9，标点与一字多音也未完整验收。四份谱的全部音符、节奏、声部、中文歌词、多段、一字多音及跨页合并，三张图片完整正确性，肖邦自由华彩51/51与正确记谱，均保持未完成。</p>
    <p>新图链仍未整合全部历史休止、音高和节奏修复，更强的历史候选保留在round86。现有实际重排还可见其他旧识别问题；本轮不能据此宣称整谱正确。</p>
    <p><a href="round99/verification-v2/results.json">最终验证与实际MIDI时间</a> · <a href="round99/native-span-mark-delta-review-v1.json">延音线待核对项</a> · <a href="round99/source-row-evaluation-v1.json">完整歌词行检查</a> · <a href="report-round98.html">上一轮歌词定位修复</a></p>
    <p>新图入口：<a href="round99/recognize_page.py">recognize_page.py</a>，参数 --image INPUT.png --out NEW_DIRECTORY。所有原图、首轮预测、旧候选及失败记录继续保留。</p></html>'''
    report=ROOT/'report-round99.html';report.write_text(text,encoding='utf-8')
    class Links(HTMLParser):
        def __init__(self):super().__init__();self.paths=[]
        def handle_starttag(self,tag,attrs):self.paths.extend(v for k,v in attrs if k in ['href','src'])
    parser=Links();parser.feed(text)
    assert all((ROOT/unquote(s)).is_file()for s in parser.paths)
    save(R/'checkpoint-verification-v1.json',dict(**verification,tests=tests,
        previous_sealed_files=old,source_groups_visually_inspected=True,
        complete_lyric_rows_equal=7,complete_lyric_rows_assessed=9,
        report_local_links_exist=len(parser.paths),browser_preview_performed=False,
        no_live_jobs=True))
    print(report)

if __name__=='__main__':main()
