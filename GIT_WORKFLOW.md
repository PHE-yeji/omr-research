# Git 管理与测试

远端：`PHE-yeji/omr-research`。研究目录本身作为本地工作副本，历史数据继续保留在原位。

## 分支与提交

`main` 保存已测试基线。后续改进使用 `codex/<主题>` 分支，提交源码、针对问题的测试和结果记录，并推送到本仓库。实验入口和稳定入口分别说明；合并前保留失败证据并检查旧样例回归。

每个提交说明实际问题、改动、验证命令和仍未验证的范围。原始识别结果与人工参照分开；参照只用于评估。

## 可移植检查

在仓库根目录，Python 3.12：

```sh
python tools/check_repository.py
python -m unittest discover -s round98 -p test_fresh_stages.py -v
python -m unittest discover -s round102 -p 'test_*.py' -v
python -m unittest discover -s round103 -p test_missing_heads.py -v
python -m unittest discover -s round104 -p test_tie_context.py -v
python -m unittest discover -s round104 -p test_tree_contract.py -v
python -m unittest discover -s round105 -p test_clef_state.py -v
python -m unittest discover -s round105 -p test_clef_contract.py -v
python -m unittest discover -s round106 -p test_scale_fusion.py -v
python -m unittest discover -s round107 -p test_timeline.py -v
python -m unittest discover -s round107 -p test_existing_readings.py -v
```

GitHub Actions 在 Linux 和 Windows 运行上述检查。它们验证源码边界和工作流组装，不代表图片识别准确率。

## 本地数据回归

已有完整环境中，分别运行，避免历史模块的同名导入相互污染：

```sh
python -X utf8 -m unittest discover -s round98 -p 'test_*.py' -v
python -X utf8 -m unittest discover -s round99 -p 'test_*.py' -v
python -X utf8 -m unittest discover -s round101 -p 'test_*.py' -v
python -X utf8 -m unittest discover -s round102 -p 'test_*.py' -v
```

这些测试依赖本机历史检测、歌词、几何和原图，不随仓库上传。全新 clone 无法直接完成这些回归；缺数据时应报告未运行，不跳过后宣称通过。

## 识别入口

```sh
python -X utf8 round101/recognize_page.py --image INPUT.png --out NEW_DIRECTORY
python -X utf8 round102/recognize_page.py --image INPUT.png --factor 1.476923076923077 --out NEW_EXPERIMENT_DIRECTORY
python -X utf8 round103/recognize_page.py --image INPUT.png --factor 1.476923076923077 --out NEW_LOCAL_RECOVERY_DIRECTORY
python -X utf8 round104/recognize_page.py --image INPUT.png --factor 1.476923076923077 --out NEW_TIE_CONTEXT_DIRECTORY
python tools/fetch_clef_fonts.py
python -X utf8 round105/recognize_page.py --image INPUT.png --factor 1.476923076923077 --out NEW_CLEF_CONTEXT_DIRECTORY
python -X utf8 round106/recognize_page.py --image INPUT.png --factor 1.476923076923077 --out NEW_PAIRED_SCALE_DIRECTORY
python -X utf8 round107/recognize_page.py --image INPUT.png --factor 1.476923076923077 --out NEW_CHORD_TRIPLET_DIRECTORY
```

输出目录必须全新。第二条是分辨率实验，不能按音符更多自动选胜者。它恢复部分漏音，也可能破坏原本正确的还原号。第三条保留原生读数，只追加有原图与独立几何支持的漏音，仍是实验入口；已有两组假延音线未修。

第四条在新的有来源证明的读谱副本中修订跨过中间同声部音符的假 tie；已恢复两处被吞掉的起音。它仍是实验入口，全局伴奏时序尚未验收。

Round105 进一步验证开头谱号和同物理谱表内承接；字体须先按固定清单下载并校验，许可一并获取。不同原生尺寸按同倍率计算后不一定得到3072，不得把不同尺寸的结果混作一次复现。

Round106 按固定倍率计算主尺寸，再使用小32像素的相邻尺寸。只追加原生没有、且由原图墨迹、独立几何和严格模型字段支持的符头；不按人工答案或数量选择整页。原生字段保留，新增音符的完整节奏仍需另行核对。模型未定比例的连音原标签保留，不转换为固定比例。

本地完整回归可运行 `python -X utf8 round106/run_tests.py --out NEW_TEST_DIRECTORY`；该命令包含依赖本地私有数据的测试。GitHub Actions 只执行其中的可移植测试。

Round107 在完整导出后依据原图印刷3、共同符干和双符梁作局部时序事务，保留音高、声部、来源和全部非目标事件。完整本地测试用 `python -X utf8 round107/run_tests.py --out NEW_TEST_DIRECTORY`。选中组的实际MIDI评估用 `python -X utf8 round107/evaluate_midi_groups.py --candidate CANDIDATE.musicxml --reference EVALUATION_ONLY.json --out NEW_RESULT.json --collect-failures`；参照必须覆盖该页所有选中组，诊断会保存全部结果并在任一未通过时退出1。没有此选项时保持严格失败模式。参照绝不能传入识别入口；未标固定比例的华彩不受本步骤处理。

## 数据与依赖

先执行 `git submodule update --init --recursive` 获取固定版本 Copisteria。权重按该子模块 `models/README.md` 获取，不提交到 Git。

HOMR、OCR、渲染和本地 Python 环境见 `THIRD_PARTY.md` 与 `project-records/dependencies.json`。当前历史脚本仍含机器相关路径，仓库基线不等于已经完成跨机器打包。

`.gitignore` 使用源码白名单。新增 fixture 或记录时显式审阅其授权、内容与大小，再更新白名单；不要用 `git add -f .` 上传整个研究目录。
