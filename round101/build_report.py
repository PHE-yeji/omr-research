import html
import json
import shutil
import zipfile
from collections import defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent
load=lambda p:json.loads(Path(p).read_text(encoding='utf8'))
esc=lambda s:html.escape(str(s))

def main():
    cohort=load(BASE/'cohort38-v2/results.json')
    verified=load(BASE/'verification-v1/results.json')
    fresh=load(BASE/'fresh-verification-v1.json')
    assert cohort['success_count']==38 and verified['removed_dynamics']==197
    totals=defaultdict(lambda:[0,0])
    for page in cohort['pages']:
        totals[page['work']][0]+=1;totals[page['work']][1]+=len(page['removed_dynamics'])
    out=BASE/'deliverables38-v1';out.mkdir(exist_ok=False)
    for page in cohort['pages']:
        folder=out/page['work'];folder.mkdir(exist_ok=True)
        shutil.copy2(page['candidate'],folder/f'page-{page["page"]:02}.musicxml')
    readme='''通用 OCR 歌词字形与力度符号冲突修复（Round101）

38 个输入上删除 197 个有原图字形证据的假力度记号，其余 MusicXML 内容原样保留。
满江红 C 六页的 35 个假力度全部移除，真实钢琴 fp 保留。
第 13、27、31 小节三连音漏音与时值问题仍存在；换谱号、歌词完整语义、原有谱面错误仍需继续处理。
这些文件是修复候选，不是已验收的完美谱。

新图入口（在现有研究项目中运行，依赖已有模型和前序模块）：
F:/workspace/omr-research/.venv-comparison/Scripts/python.exe -X utf8 round101/recognize_page.py --image INPUT.png --out NEW_DIRECTORY

只在真实原图字形、同字双 OCR 视图、已经绑定的歌词源身份都确认且动态框占用同一汉字时移除。
原始预测、分数、符号坐标和图片从未改写。无曲名、页码或人工答案判定。
缺少或冲突证据则保留；本修复不会删除整行的音乐记号。
'''
    (out/'请先阅读.txt').write_text(readme,encoding='utf8')
    shutil.copy2(BASE/'verification-v1/results.json',out/'verification.json')
    shutil.copy2(BASE/'fresh-verification-v1.json',out/'fresh-verification.json')
    archive=BASE/'通用歌词力度冲突修复-38输入-仍有未修错误.zip';assert not archive.exists()
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(out.rglob('*')):
            if p.is_file():z.write(p,p.relative_to(out))
    table=''.join(f'<tr><td>{esc(work)}</td><td>{n}</td><td>{changed}</td></tr>' for work,(n,changed) in totals.items())
    contacts=''.join(f'<figure><figcaption>原图中的被误判字形，第 {i} 组</figcaption><img loading="lazy" src="source-conflicts-contact-{i:02}.png" alt="原始汉字与误判类别"></figure>' for i in range(1,6))
    report=f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>通用歌词与力度冲突修复 · Round101</title>
<style>body{{font:16px/1.7 "Microsoft YaHei",sans-serif;color:#20242b;background:#f3f4f6;margin:0}}main{{max-width:1360px;margin:auto;padding:28px}}section{{background:white;margin:22px 0;padding:24px;border:1px solid #ddd;border-radius:8px}}h1{{font-size:29px}}h2{{font-size:23px}}a{{color:#145ca8}}table{{border-collapse:collapse;width:100%}}th,td{{border-bottom:1px solid #ddd;text-align:left;padding:9px}}.compare{{display:grid;grid-template-columns:1fr 1fr;gap:15px}}figure{{margin:0 0 22px;min-width:0}}figcaption{{padding:8px;background:#edf0f4}}img{{width:100%;height:auto}}.open{{color:#a02222}}code{{overflow-wrap:anywhere}}@media(max-width:800px){{main{{padding:12px}}.compare{{grid-template-columns:1fr}}}}</style>
<main><h1>通用修复：歌词汉字不再重复导出为力度记号</h1>
<section><p><strong>38 个输入回归，共删除 197 个有原图证据的假力度符号，33 页发生变化。每个被删除项都有真实字形、两个 OCR 视图、已绑定歌词身份、原始动态符号和完整导出来源。</strong></p>
<p>所有既有音符与歌词，以及其他 XML 内容完全保持。9454 个 pitch 节点、1264 个歌词节点只是保留量，不是准确率。45 项当前与前序依赖测试通过，38 份重复应用、XSD、实际导入谱号与完整 XML 差异检查通过。</p>
<p>《满江红 C》的 35 个假力度全部移除，93 字歌词保留。第 2 页从原图完整重跑，重新生成检测、几何、OCR，移除同样 10 个假记号，保留真实钢琴 fp；输出与复用首轮数据的结果逐字节一致。</p>
<p class="open">总目标仍未完成。第 13、27、31 小节三连音漏音、节奏与连线错误还在；中途换谱号、钢琴完整音符与节奏、歌词延长线和一字多音、跨页合并，以及肖邦自由华彩 51/51，仍需继续验收。</p>
<p><a href="通用歌词力度冲突修复-38输入-仍有未修错误.zip">下载 38 份修复候选与核验数据</a> · <a href="verification-v1/results.json">完整核验结果</a> · <a href="fresh-verification-v1.json">原图新识别核验</a> · <a href="../round100/report.html">满江红 C 首轮完整对照</a></p></section>
<section><h2>各输入修复数量</h2><table><thead><tr><th>输入组</th><th>页／图</th><th>删除的假力度</th></tr></thead><tbody>{table}</tbody></table><p>三张新图和右页裁剪上的修复数为 0；这表示本规则没有改动它们，并不表示这些输入的所有识别内容都已正确。</p></section>
<section><h2>原图与代码如何支持这次修复</h2><p>原始 owning writer 会把高于阈值的 dynam_* 检测直接写入 MusicXML。汉字“壮、莫、年、胡、虏”等被同一检测器当作 ff、p、fff 等，原有歌词绑定流程随后又正确输出汉字，造成重复解释。</p>
<p>修复重放同一原始 writer，将发出的每个力度方向追到原始物理符号。仅当动态框中心在同一个完整原图汉字中，动态面积覆盖不少于 0.75、字形面积覆盖不少于 0.5，且至少 0.9 的动态框内墨迹属于该汉字，同时具有同字双视图及现有歌词源 ID 时才移除。OCR 分数门槛保持 0.4／0.9，既有字符分数至少 0.85。相关模型和源图并不统计独立，分数不冒充校准概率。</p>
<p>两个裁剪相差一像素时，只按更完整的真实原图字形归一对齐；原始框和模型分数不改写。证据不全、文字未绑定、来源错配或音乐符号位于汉字之外时，保留原音乐内容。重复执行必须完全一致；真实钢琴 fp 被删、源图哈希不同均被拒绝。</p>
<p>当前页入口：<code>round101/recognize_page.py --image INPUT.png --out NEW_DIRECTORY</code>。源码为 <a href="source_text_dynamics.py">source_text_dynamics.py</a>；回归为 <a href="test_source_text_dynamics.py">test_source_text_dynamics.py</a>。依赖已有研究项目，不是独立安装包。</p></section>
<section><h2>满江红 C 第 2 页：移除误检，真实 fp 保留</h2><div class="compare"><figure><figcaption>首轮结果（含假力度）</figcaption><img src="../round100/rendered-v1/page-02/layout-01.png" alt="首轮谱面"></figure><figure><figcaption>修复后（仍有三连音漏音）</figcaption><img src="newpdf-p2-after.png" alt="移除假力度后的谱面"></figure></div></section>
<section><h2>全部 197 个实际源字形</h2><p>下列是原始输入像素裁剪，标注被模型误判的动态类别。已逐组查看，裁剪显示的是汉字而非实际力度记号。</p>{contacts}</section>
<section><h2>旧谱回归：低音谱号及声部保留</h2><img loading="lazy" src="chishui-p4-after.png" alt="四渡赤水第四页修复后，男声低音谱号保留"><p>保留谱号只证明本次没有退化；本谱旧有音符、歌词与节奏问题仍需整体核对。</p></section></main></html>'''
    (BASE/'report.html').write_text(report,encoding='utf8')
    print(json.dumps(dict(inputs=38,removed=197,zip=str(archive),report=str(BASE/'report.html')),ensure_ascii=False))

if __name__=='__main__':main()
