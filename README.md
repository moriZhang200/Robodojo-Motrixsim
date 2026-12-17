# RoboDojo × MotrixSim

**用键盘操控双臂 ARX X5，在 Mac 上练习 RoboDojo 仿真题。**

用末端执行器（EEF）模式控制夹爪的位置和姿态。头部相机看全局，两路腕部相机看落点。窗口实时显示题目进度、夹爪开度和本地得分。

[快速开始](#快速开始) · [54 个题目版本](TASKS.md) · [完整键位与抓取教程](docs/USAGE.md) · [验证记录](#验证与差异)

![自由叠块演示，右臂抓起两块积木依次叠放，归位后获得 100 分](docs/images/stack-blocks.gif)

*自由叠块 · 布局 1*　用[键盘测试](test_controls.py)的按键序列驱动仿真，约 2 倍速播放。叠好两层得 15 分，三层放稳、双臂归位后得 100 分。[查看最终画面](docs/images/stacked.png)

## 快速开始

已在 **Apple Silicon Mac、Python 3.11、MotrixSim 1.0.0** 上验证。仓库包含运行所需的模型、贴图和布局，检出文件约 1.1 GiB。首次安装需要联网，之后可在本机练习，无需连接实体机械臂。

```bash
git clone https://github.com/moriZhang200/Robodojo-Motrixsim.git
cd Robodojo-Motrixsim
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python play.py --menu
```

安装好后，也可以在 Finder 双击 `RoboDojo X5.app` 或 `启动 RoboDojo.command`。启动器使用仓库内的 `.venv` 和 `assets`，请将它们保留在一起。

**第一次抓取**可以从“自由叠块”的第一个布局开始。按 `T` 让右臂转到垂直预备位，点右腕画面放大。用 `W A S D` 对准方块，用 `Q` 降到距桌面约 17–18 mm，再按空格夹紧、`E` 提起。这个高度适用于当前布局的 35 mm 方块。

## 题库

覆盖 **42 道基础题和 12 个随机变体**。每个版本选取 3 个公开布局，共 162 个场景。用方向键选题，`A` / `D` 翻页，`[` / `]` 换布局，回车开始。

| [基础题 · 方块与分类](docs/images/menu1.png) | [交互题 · 传送带与麻将](docs/images/menu3.png) | [随机场景 · 灯光与干扰物](docs/images/menu6.png) |
| :---: | :---: | :---: |
| [![基础题预览](docs/images/menu1.png)](docs/images/menu1.png) | [![交互题预览](docs/images/menu3.png)](docs/images/menu3.png) | [![随机场景预览](docs/images/menu6.png)](docs/images/menu6.png) |

默认练习不限步数。`--timed` 启用原题步数上限，`--fast` 关闭阴影。命令行的布局编号从 0 开始。所有题目 ID、规则文件和三组布局预览都在[题目索引](TASKS.md)中。

```bash
# 按数字按键，使用原题步数上限
.venv/bin/python play.py --task press_by_number --layout 0 --timed

# 看图分拣，直接进入第二个布局
.venv/bin/python play.py --task pick_from_conveyor_by_image --layout 1 --fast
```

## 键盘速查

| 操作 | 按键 |
| --- | --- |
| 选择左臂、右臂或切换 | `1`、`2`、`Tab` |
| 垂直预备位、双臂归位 | `T`、`H` |
| 前后、左右、下降和上升 | `W / S`、`A / D`、`Q / E` |
| 绕工具中心点沿世界 X、Y、Z 轴旋转 | `I / K`、`U / O`、`J / L` |
| 开合夹爪、逐步收紧和张开 | `空格`、`F / G` |
| 精调、切换主相机、显示辅助线 | 按住 `Shift`、`V`、`C` |
| 切换画质和流畅模式、暂停、重置 | `Z`、`P`、`R` |
| 题库、题意、保存本地判题 | `M`、`B`、`Enter` |

按 `B` 可对照原文和中文提示。`Enter` 把成绩及窗口截图写入本机 `results/attempts/`，不会提交到官方评测或排行榜。

<details>
<summary>查看数字按键题的三路相机和计数器</summary>

![左侧头部视角能看到两张数字牌和三个按钮，右侧同时显示两路腕部画面](docs/images/press-by-number.png)

先按左边数字的次数压下并释放左侧红键，按蓝键确认。再完成右侧红键和第二次确认，最后按 `H` 归位。多按一次也会触发原题失败条件。

</details>

## 验证与差异

| 检查 | 覆盖范围 |
| --- | --- |
| [场景与相机](docs/validation/audit.jsonl) | 162 个布局完成加载、初始判题和三路相机检查，共 486 路画面 |
| [上游规则核对](docs/validation/rules.json) | 54 个版本的通关函数与原版源码一致，34 个版本另有分步计分 |
| [自动测试](docs/validation/tests.txt) | 21 项测试通过，包含五道题首个布局的完整按键操作，以及插入接触、按钮计数、对手落子、布料和液体测试 |

本项目是非官方本地移植。上游规则读取 MotrixSim 的物体位姿、关节状态及夹爪开度。接触、布料、流体和部分材质使用近似模型，麻将对手的接近轨迹做过适配。仿真结果可能与 Isaac Sim 不同。已检查全部所选场景，尚未用键盘逐一通关 162 个布局。

```bash
.venv/bin/python -m unittest -v test_controls test_scenes
.venv/bin/python play.py --check
.venv/bin/python audit.py --all --render
```

[操作与验证指南](docs/USAGE.md) 还介绍了采样频率、可选的源码比对、轨迹回放与离线资产转换。

## 来源

- [RoboDojo](https://github.com/RoboDojo-Benchmark/RoboDojo) 提供任务和判题代码，保留[上游 MIT 许可](dojo_rules/LICENSE)。
- [RoboDojo 数据集](https://huggingface.co/datasets/RoboDojo-Benchmark/RoboDojo) 提供机器人、场景和轨迹。见[固定版本及转换说明](assets/NOTICE.md)和[数据集 Apache 2.0 许可](assets/LICENSE-APACHE-2.0.txt)。
- [MotrixSim](https://motrixsim.readthedocs.io/) 负责本地刚体仿真和相机渲染。
