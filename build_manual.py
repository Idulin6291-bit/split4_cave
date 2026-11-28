# -*- coding: utf-8 -*-
"""生成《说明书暨答辩指南》docx。"""
import re
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

OUT = r"E:\程序设计基础大作业\split4_cave\说明书与答辩指南.docx"

BODY_CN = "宋体"
HEAD_CN = "黑体"
CODE_EN = "Consolas"


def set_cn(run, cn):
    run.font.name = "Times New Roman"
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    rFonts.set(qn("w:eastAsia"), cn)


def shade(paragraph, fill="F2F2F2"):
    pPr = paragraph._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    pPr.append(shd)


def add_page_number(section):
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    f1 = OxmlElement("w:fldChar"); f1.set(qn("w:fldCharType"), "begin")
    it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = "PAGE"
    f2 = OxmlElement("w:fldChar"); f2.set(qn("w:fldCharType"), "end")
    run._r.append(f1); run._r.append(it); run._r.append(f2)
    run.font.size = Pt(9)


doc = Document()
sec = doc.sections[0]
sec.page_width = Cm(21.0)
sec.page_height = Cm(29.7)
sec.left_margin = Cm(2.2)
sec.right_margin = Cm(2.2)
sec.top_margin = Cm(2.2)
sec.bottom_margin = Cm(2.0)

normal = doc.styles["Normal"]
normal.font.name = "Times New Roman"
normal.font.size = Pt(10.5)
normal.element.rPr.rFonts.set(qn("w:eastAsia"), BODY_CN)

for lvl in (1, 2, 3):
    st = doc.styles["Heading %d" % lvl]
    st.font.name = "Times New Roman"
    st.element.rPr.rFonts.set(qn("w:eastAsia"), HEAD_CN)
    st.font.color.rgb = RGBColor(0, 0, 0)
    st.font.size = Pt({1: 16, 2: 13, 3: 11}[lvl])

add_page_number(sec)


INLINE = re.compile(r"(\*\*.+?\*\*|`[^`]+`)")


def _plain(p, text, size, bold):
    if not text:
        return
    r = p.add_run(text)
    r.font.size = Pt(size)
    set_cn(r, BODY_CN)
    if bold:
        r.bold = True


def _code(p, text, size, bold):
    r = p.add_run(text)
    r.font.name = CODE_EN
    r.font.size = Pt(max(size - 1.5, 7.5))
    rPr = r._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts"); rPr.append(rFonts)
    rFonts.set(qn("w:eastAsia"), BODY_CN)
    if bold:
        r.bold = True


def add_runs(p, text, size=10.5, base_bold=False):
    pos = 0
    for m in INLINE.finditer(text):
        _plain(p, text[pos:m.start()], size, base_bold)
        seg = m.group(0)
        if seg.startswith("**"):
            add_runs(p, seg[2:-2], size, True)
        else:
            _code(p, seg[1:-1], size, base_bold)
        pos = m.end()
    _plain(p, text[pos:], size, base_bold)


def disp_len(s):
    n = 0
    for ch in s:
        n += 2 if ord(ch) > 127 else 1
    return n


def add_table(rows):
    ncol = len(rows[0])
    t = doc.add_table(rows=len(rows), cols=ncol)
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER

    need = []
    for j in range(ncol):
        m = max(disp_len(str(r[j]).strip()) for r in rows)
        need.append(min(max(m, 6), 44))
    total = sum(need)
    avail = 16.4
    widths = [max(1.8, avail * n / total) for n in need]
    tot = sum(widths)
    if tot > avail:
        widths = [w * avail / tot for w in widths]

    tblPr = t._tbl.tblPr
    tblW = OxmlElement("w:tblW")
    tblW.set(qn("w:type"), "dxa")
    tblW.set(qn("w:w"), str(int(sum(widths) * 567)))
    tblPr.append(tblW)
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)
    t.autofit = False

    for j, w in enumerate(widths):
        t.columns[j].width = Cm(w)

    for i, row in enumerate(rows):
        trPr = t.rows[i]._tr.get_or_add_trPr()
        cant = OxmlElement("w:cantSplit")
        trPr.append(cant)
        if i == 0:
            hdr = OxmlElement("w:tblHeader")
            hdr.set(qn("w:val"), "true")
            trPr.append(hdr)
        for j, cell in enumerate(row):
            c = t.cell(i, j)
            c.width = Cm(widths[j])
            c.text = ""
            p = c.paragraphs[0]
            p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.space_before = Pt(1)
            add_runs(p, str(cell).strip(), size=8.5, base_bold=(i == 0))
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def build(md):
    lines = md.split("\n")
    i = 0
    buf = []
    while i < len(lines):
        line = lines[i]
        s = line.strip()

        if s.startswith("```"):
            i += 1
            code = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code.append(lines[i])
                i += 1
            i += 1
            for c in code:
                p = doc.add_paragraph()
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.left_indent = Cm(0.4)
                p.paragraph_format.line_spacing = 1.0
                r = p.add_run(c if c else " ")
                r.font.name = CODE_EN
                r.font.size = Pt(8.5)
                rPr = r._element.get_or_add_rPr()
                rFonts = rPr.find(qn("w:rFonts"))
                if rFonts is None:
                    rFonts = OxmlElement("w:rFonts"); rPr.append(rFonts)
                rFonts.set(qn("w:eastAsia"), BODY_CN)
                shade(p)
            doc.add_paragraph().paragraph_format.space_after = Pt(2)
            continue

        if s.startswith("|") and i + 1 < len(lines) and lines[i + 1].strip().startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r"[-\s:]+", c) for c in cells):
                    rows.append(cells)
                i += 1
            add_table(rows)
            continue

        if s.startswith("### "):
            doc.add_heading(s[4:].replace("`", "").replace("**", ""), level=3)
        elif s.startswith("## "):
            doc.add_heading(s[3:].replace("`", "").replace("**", ""), level=2)
        elif s.startswith("# "):
            doc.add_heading(s[2:].replace("`", "").replace("**", ""), level=1)
        elif s.startswith("> "):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.5)
            add_runs(p, s[2:], size=9.5)
            for r in p.runs:
                r.italic = True
        elif s.startswith("- "):
            p = doc.add_paragraph(style="List Bullet")
            add_runs(p, s[2:], size=10.5)
        elif s == "":
            pass
        else:
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.line_spacing = 1.35
            add_runs(p, s, size=10.5)
        i += 1


TITLE = "星露小谷 · 地下洞穴"
SUB = "程序设计基础大作业 —— 说明书暨答辩指南"

p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(120)
r = p.add_run(TITLE); r.bold = True; r.font.size = Pt(28); set_cn(r, HEAD_CN)

p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run(SUB); r.font.size = Pt(14); set_cn(r, HEAD_CN)

p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(24)
r = p.add_run("分包重构（6 个文件）＋ 洞穴扩展（101×101 随机洞穴、4 只鬼、矿脉、跟拍镜头）")
r.font.size = Pt(10.5); set_cn(r, BODY_CN)

doc.add_paragraph()
doc.add_paragraph()
info = doc.add_table(rows=4, cols=2)
info.style = "Table Grid"
info.alignment = WD_TABLE_ALIGNMENT.CENTER
info.autofit = False
for j, w in enumerate([3.2, 6.8]):
    info.columns[j].width = Cm(w)
labels = ["姓名", "学号", "班级", "日期"]
for k, lab in enumerate(labels):
    c0 = info.cell(k, 0); c0.width = Cm(3.2); c0.text = ""
    r0 = c0.paragraphs[0].add_run(lab); r0.font.size = Pt(11); r0.bold = True; set_cn(r0, BODY_CN)
    c1 = info.cell(k, 1); c1.width = Cm(6.8); c1.text = ""
    r1 = c1.paragraphs[0].add_run(" "); r1.font.size = Pt(11)

doc.add_page_break()

CONTENT = r"""
# 目录

- 一、项目速览：三十秒讲清这是什么
- 二、需求分析与设计目标
- 三、编译、运行与提交
- 四、总体结构与模块划分
- 五、数据结构详解
- 六、主循环与输入处理
- 七、子系统详解（移动／工具／种植／背包／任务／商店／存档）
- 八、洞穴扩展详解（生成／相机／视野／鬼／矿）
- 九、关键算法与复杂度
- 十、设计取舍：为什么这样做
- 十一、已知限制与改进方向
- 十二、答辩指南（演示脚本／走读路线／30 问）
- 十三、评分点对照
- 附录 A 完整键位表
- 附录 B 常量与数值一览
- 附录 C 存档文件格式
- 附录 D 术语表

# 一、项目速览：三十秒讲清这是什么

这是一款运行在 Windows 控制台里的「星露谷式」小游戏。原始版本是一个 607 行的单文件 `game.cpp`，所有逻辑（地图、移动、种植、商店、任务、存档）都挤在一个 `main()` 里。本次大作业做两件事：

1. **分包重构**：把单文件按职责拆成 5 个 `.c` + 1 个 `.h`，函数从「一个 600 行的 main」变成 40 多个职责单一的函数，且不改变原有行为。
2. **功能扩展**：在原有「房屋—农田—森林」三张地图之外，新增一张 **101×101 的地下洞穴**，包含随机房间生成、有限视野、跟拍镜头、4 只游荡的鬼、可挖的矿石，并把洞穴状态一起写进存档。

一句话概括技术要点：**用一个全局状态结构体承载所有游戏数据，用「主循环 + 按优先级分发按键」驱动界面，用矩形房间 + 三格宽走廊生成洞穴，用平方距离判断视野，用文本文件存档。**

## 1.1 关键数字

| 项目 | 数值 | 说明 |
| 原始规模 | 607 行 | 单文件 `game.cpp` |
| 重构后 | 6 个文件、约 1490 行 | 5 个 `.c` + 1 个 `.h` |
| 函数数量 | 44 个（含 static 辅助函数） | 平均约 32 行／个 |
| 地图 | 3 张 10×16 + 1 张 101×101 | 房屋、农田、森林、洞穴 |
| 洞穴房间 | 最多 10 个 | 6~11 行 × 8~14 列的随机矩形 |
| 鬼 | 4 只 | 每回合各走 2 步，20% 概率追击 |
| 视野半径 | ≈4.24 格 | 判定条件 `dr*dr+dc*dc > 18` 即视为视野外 |
| 存档 | 3 个槽位，纯文本 | 约 11 KB／档 |
| 编译 | `gcc -std=c99 -Wall -Wextra` | 0 error 0 warning |
| 可执行文件 | 约 160 KB | 静态链接 Windows 控制台程序 |

## 1.2 玩法循环

一天的循环是：起床（体力回满）→ 去农田锄地、播种 → 去森林砍树挖石 → 回屋睡觉（进入下一天，作物生长计时 −1）→ 作物成熟后收获 → 去商店卖钱、买种子 → 在任务牌交任务解锁森林 → 解锁后进洞穴挖矿。洞穴是高风险高回报区：矿能卖钱，但鬼碰到你会把你送回洞口并扣 5 点体力。

# 二、需求分析与设计目标

## 2.1 原版本的问题

单文件版本能跑，但存在四类问题，这也是本次重构要解决的：

| 问题 | 具体表现 | 后果 |
| 函数过长 | `main()` 一个函数 550 行 | 无法局部阅读，改任何一处都要通读全篇 |
| 状态散落 | 18 个局部变量定义在 `main()` 顶部 | 任何函数想用都得传参，无法拆分 |
| 分支嵌套深 | 按键处理用 `if…else if` 连续判断 20 多个键 | 缩进深达 6 层，无法一眼看出优先级 |
| 硬编码 | `10`、`16`、`9`、`15` 散落各处 | 改地图尺寸要全文搜索 |

## 2.2 三个设计目标

**目标一：可维护。** 每个文件只负责一类事，文件之间只通过 `game.h` 里的声明通信。改洞穴的代码不需要动移动或商店的代码。

**目标二：行为不变。** 重构不是重写。原来的数值（初始 80 金币、30 体力、萝卜卖 20、南瓜卖 55、任务要 150 金币）全部保留，玩家体验到的难度曲线一致。

**目标三：可扩展。** 洞穴是扩展出来的，而且扩展过程几乎没改原有文件——这是分包是否成功的试金石。实际改动只有：`move.c` 加一个 `mapId==3` 的分支、`game.c` 的绘制加一个判断、`action.c` 的 `j` 键加一个分支、`game.h` 加几行声明。**其余新增代码 100% 集中在 `extra.c` 一个新文件里。**

## 2.3 验收标准

- 双击 `build_run.bat` 能一次编译通过，无警告
- 三张原地图的传送、种植、商店、任务、存读档全部可用
- 洞穴能进能出，鬼能追人、能抓住人，矿能挖能卖
- 存档能保存洞穴状态，重开游戏读档后洞穴还是原来那个
- 代码里没有注释也能看懂（命名自解释）

# 三、编译、运行与提交

## 3.1 环境

| 项目 | 要求 |
| 编译器 | TDM-GCC 4.9.2（Dev-C++ 自带），或任意支持 C99 的 gcc |
| 语言标准 | C99（用到块内声明、`//` 注释以外的东西很少） |
| 平台 | Windows（依赖 `conio.h` 的 `_getch` 与 `windows.h` 的控制台 API） |
| 头文件 | 标准库 `<stdio.h> <stdlib.h> <string.h> <time.h>` + Windows 专属 `<conio.h> <windows.h>` |

## 3.2 三种运行方式

**方式一：双击 `build_run.bat`。** 脚本会先编译再直接运行，编译失败会停住让你看错误。

**方式二：Dev-C++ 打开 `StardewLite_Cave.dev`，按 F11。** 工程文件已经把 5 个 `.c` 登记在案，编译参数是 `-std=c99`。

**方式三：命令行。**

```bat
gcc -std=c99 -Wall -Wextra -o game.exe main.c game.c move.c action.c extra.c
game.exe
```

## 3.3 提交清单

| 文件 | 必需 | 作用 |
| `main.c` | 是 | 程序入口，只有 5 行 |
| `game.c` | 是 | 全局状态、地图数据、初始化、主循环、绘制、清屏 |
| `move.c` | 是 | 移动与地图传送 |
| `action.c` | 是 | 工具、背包、交互、任务牌、商店 |
| `extra.c` | 是 | 洞穴扩展的全部实现 |
| `game.h` | **是** | 结构体、枚举、常量、键码、函数声明 |
| `build_run.bat` / `run.bat` | 建议 | 一键编译／一键运行 |
| `StardewLite_Cave.dev` | 建议 | Dev-C++ 工程 |
| `README.txt` | 建议 | 分包说明 |

> 注意：只提交 5 个 `.c` 是编译不过的。实测缺 `game.h` 会直接报 `fatal error: game.h: No such file or directory`，因为五个 `.c` 第一行都是 `#include "game.h"`。

## 3.4 编码问题

源码是 **GBK（GB18030）** 编码，不是 UTF-8。原因：Dev-C++ 默认按系统 ANSI 代码页保存，控制台也按代码页显示，UTF-8 的中文 `printf` 出来会是乱码。**用记事本或 VS Code 另存时务必选 ANSI/GBK**，否则老师那边看到的是「锟斤拷」。

# 四、总体结构与模块划分

## 4.1 文件职责

| 文件 | 职责 | 对外函数 |
| `main.c` | 入口：调 `game_init()` 和 `game_run()` | `main` |
| `game.h` | 契约：类型、常量、键码、声明 | 无（纯声明） |
| `game.c` | 状态与基础设施：全局 `game`、三张地图、`growTimer`、初始化、主循环、绘制、清屏、读键、过夜 | `game_init` `game_run` `game_render` `game_next_day` `console_clear` `read_key` |
| `move.c` | 移动：WASD／方向键、撞墙、传送、进洞 | `move_handle` |
| `action.c` | 交互：工具使用、种植收获、背包、任务牌、商店 | `action_handle` |
| `extra.c` | 洞穴：生成、绘制、移动、鬼、矿、洞穴存读档 | `extra_init` `extra_handle` `extra_enter_cave` 等 |

## 4.2 依赖关系

调用关系是**单向**的，没有循环依赖：

```
main.c
  └─ game.c ──┬─ move.c ──┐
              ├─ action.c ┼──> extra.c
              └───────────┘
```

- 下层（`move.c`、`action.c`）可以调用上层（`extra.c`）暴露的接口，例如 `move.c` 里 `if(game.mapId==3) extra_move_cave(dr,dc);`
- 上层反过来**不**调用下层，避免环
- `extra.c` 需要用到的共享状态（`game`、`farm`、`forest`、`growTimer`、`MAP_ROWS`）全部通过 `game.h` 的 `extern` 声明获得

## 4.3 按什么标准拆

拆分标准有三条，按优先级排列：

1. **按「数据归属」拆**：谁拥有数据谁负责维护。洞穴的 101×101 地图只有 `extra.c` 需要，所以它用 `static` 藏在文件内部，连 `game.h` 都不暴露。
2. **按「变化频率」拆**：地图数据几乎不变，放 `game.c`；交互规则经常调（价格、体力消耗），放 `action.c`；洞穴是最新扩展、还会迭代，独立成 `extra.c`。
3. **按「入口」拆**：每个模块对外只暴露一个 `xxx_handle(key)`，主循环只认这三个函数，不关心内部有多少 if。

## 4.4 为什么不再拆细

比如把「商店」和「任务牌」拆成 `shop.c` 和 `task.c`。不这么做的理由：两者各只有约 50 行，都要访问 `game` 和 `console_clear`，拆开后会多两个文件、多两组 `#include`，换来的内聚收益很小。**拆分的收益要大于「跨文件跳转」的成本**，这是取舍点。

# 五、数据结构详解

## 5.1 全局状态 Game

```c
typedef struct {
    int mapId;          /* 0 房屋 1 农田 2 森林 3 洞穴 */
    int row, col;       /* 玩家所在格 */
    int day;            /* 第几天 */
    int energy, maxEnergy;
    int coins;
    int seed, pumpkinSeed;      /* 种子数量 */
    int radish, pumpkin;        /* 收获物数量 */
    int wood, stone;
    int forestUnlocked;         /* 森林是否解锁 */
    int task2Done;              /* 任务二是否完成 */
    enum tool held;             /* 手持工具 */
    int bagOpen;                /* 背包是否打开 */
    int running;                /* 主循环开关 */
} Game;
extern Game game;
```

| 字段 | 初值 | 合法范围 | 谁改它 |
| `mapId` | 0 | 0~3 | `move.c`、`extra.c` |
| `row`/`col` | 8/7 | 地图范围内 | `move.c`、`extra.c` |
| `day` | 1 | ≥1 | `game_next_day` |
| `energy` | 30 | 0~`maxEnergy` | `action.c`、`extra.c` |
| `maxEnergy` | 30 | 固定 | 只在初始化 |
| `coins` | 80 | ≥0 | `action.c` |
| `seed`/`pumpkinSeed` | 4/4 | ≥0 | 种植、商店 |
| `radish`/`pumpkin` | 0/0 | ≥0 | 收获、吃、商店 |
| `wood`/`stone` | 0/0 | ≥0 | 砍树、挖矿、任务、商店 |
| `forestUnlocked` | 0 | 0/1 | 任务牌 |
| `task2Done` | 0 | 0/1 | 任务牌 |
| `held` | `hoe` | 5 个枚举值 | 背包、数字键 |
| `bagOpen` | 0 | 0/1 | `b` 键 |
| `running` | 1 | 0/1 | `q` 键 |

## 5.2 枚举与工具

```c
enum tool { hoe, axe, pickaxe, radish_seed, pumpkin_seed };
```

五个值分别对应锄头、斧头、镐子、萝卜种子、南瓜种子。用枚举而不是 `int` 的好处：`game.held == hoe` 比 `game.held == 0` 可读，而且 `(enum tool)heldValue` 在存档时能直接强转。

## 5.3 地图数组

```c
extern char house[MAP_ROWS][MAP_COLS + 1];   /* [10][17] */
```

**为什么是 17 而不是 16？** 因为每一行是 C 字符串，需要 1 个字节放结尾的 `'\0'`。16 个可见格 + 1 个结束符 = 17。

**为什么用 `char` 二维数组而不是枚举或结构体？** 因为地图在源码里就是一幅画：

```c
char house[MAP_ROWS][MAP_COLS + 1] = {
    "################",
    "#..............#",
    "#..B...........#",
    ...
};
```

改地图就是改字符画，肉眼可见，不需要任何工具。代价是「地砖含义」要靠约定，所以有一张对照表：

| 字符 | 含义 | 出现地图 |
| `#` | 墙 | 全部 |
| `.` | 空地 | 全部 |
| `@` | 玩家（绘制时叠加，不在地图数据里） | 全部 |
| `B` | 床（睡到第二天） | 房屋 |
| `S` | 商店 | 房屋 |
| `U` | 任务牌 | 房屋 |
| `D` | 洞穴入口 | 房屋 |
| `F` | 通往农田的门 | 房屋、森林 |
| `H` | 通往房屋的门／洞穴出口 | 农田、洞穴 |
| `W` | 通往森林的门 | 农田 |
| `x` | 未开垦的土地 | 农田 |
| `~` | 已开垦的地 | 农田 |
| `g`/`p` | 生长中的萝卜／南瓜 | 农田 |
| `G`/`P` | 成熟的萝卜／南瓜 | 农田 |
| `T` | 树 | 森林 |
| `R` | 石块 | 森林、洞穴 |
| `O` | 矿石 | 洞穴 |

## 5.4 growTimer

```c
extern int growTimer[MAP_ROWS][MAP_COLS];
```

和地图同形的整型数组，记录每一格作物的剩余生长夜数。种下时置 2，每过一夜 −1，减到 0 时把 `g` 变 `G`、`p` 变 `P`。**为什么单独开一个数组而不是把天数编码进字符？** 因为字符只有 256 种，编码天数会限制生长周期，而且不直观；用并行数组，加一种生长周期不同的作物也不用改地图字符。

## 5.5 洞穴的数据结构

```c
#define CAVE_ROWS 101
#define CAVE_COLS 101
#define ROOM_MAX 10
#define GHOST_COUNT 4

typedef struct { int r1, c1, r2, c2; } Room;   /* 左上、右下角 */

static char cave[CAVE_ROWS][CAVE_COLS + 1];    /* 101×102 字节 ≈ 10KB */
static int ghostRow[GHOST_COUNT];
static int ghostCol[GHOST_COUNT];
static int ghostStartRow[GHOST_COUNT];         /* 出生点，用于重生 */
static int ghostStartCol[GHOST_COUNT];
static int oreCount;                           /* 已挖到的矿石数 */
static int caveReady;                          /* 洞穴是否已生成 */
static int camRow, camCol;                     /* 相机左上角 */
```

**为什么这些全部是 `static`？** 因为它们是洞穴的内部实现细节，其他文件不需要、也不应该直接访问。`extra.c` 对外只暴露 `extra_*` 开头的函数。这就是「信息隐藏」：以后想换一种洞穴表示（比如 `unsigned char` 压缩），只要不改函数签名，别的文件一行都不用动。

# 六、主循环与输入处理

## 6.1 启动流程

```c
int main(void)
{
    game_init();
    game_run();
    return 0;
}
```

`game_init()` 做三件事：给 `game` 的 18 个字段填初值、把 `growTimer` 全清零、调 `extra_init()` 生成洞穴（里面调 `srand(time(NULL))` 播种随机数）。

## 6.2 一帧的完整流程

```c
while(game.running){
    int key;

    game_render();       /* 1 清屏 → 2 画地图 → 3 画状态 → 4 画提示 → 5 画背包 */
    key = read_key();    /* 6 阻塞等一个键 */

    if(extra_handle(key)){ continue; }          /* 7 存档键优先 */
    if(game.bagOpen==1){ action_handle(key); continue; }  /* 8 背包是模态 */
    if(action_handle(key)){ continue; }         /* 9 使用／交互 */
    if(move_handle(key)){ continue; }           /* 10 移动 */
}
```

这是典型的「**输入—更新状态—重绘**」循环，只是本作是回合制，按键才更新，没有定时刷新。

## 6.3 分发优先级的设计理由

顺序不是随便写的，四条规则：

1. **存档永远可用**：`extra_handle` 放最前，所以在背包界面、商店界面、任务牌界面里按 F5 都能存档。
2. **模态优先**：背包打开时（`bagOpen==1`），所有按键交给 `bag_key`，人物不能走动。这是「模态对话框」的思路。
3. **交互先于移动**：`j`（使用）、`k`（互动）在移动之前判断，避免按 `k` 时还要考虑会不会被当成移动。
4. **移动兜底**：前面都没处理才走 `move_handle`，它最后 `return 0` 表示「这个键我不认识」，主循环就继续下一帧。

## 6.4 键码设计

方向键在 Windows 控制台里是**两个字节**：前缀 `0` 或 `224`，第二个字节是扫描码（上 72、下 80、左 75、右 77，F5 是 63、F9 是 67）。

```c
int read_key(void)
{
    int k = _getch();

    if(k==0||k==224){
        k = _getch();
        return 1000 + k;
    }
    return k;
}
```

**为什么要 +1000？** 因为扫描码 72 和字符 `'H'`（ASCII 72）会冲突，无法区分「按了上箭头」还是「按了 H」。加上 1000 之后，方向键落在 1063~1080 区间，普通字符在 0~255，两不相干。这也解释了 `game.h` 里那些看起来奇怪的常量：

```c
#define KEY_UP    1072   /* 1000 + 72 */
#define KEY_DOWN  1080   /* 1000 + 80 */
#define KEY_LEFT  1075   /* 1000 + 75 */
#define KEY_RIGHT 1077   /* 1000 + 77 */
#define KEY_F5    1063   /* 1000 + 63 */
#define KEY_F9    1067   /* 1000 + 67 */
```

## 6.5 为什么不用 system("cls")

原版用 `system("cls")`，每次清屏都要启动一个 `cmd.exe` 子进程，代价是几十毫秒，表现出来就是**画面闪烁**，而且在高频重绘时尤为明显。现在的做法是直接调控制台 API：

```c
GetConsoleScreenBufferInfo(h, &csbi);          /* 拿到缓冲区和窗口尺寸 */
SetConsoleWindowInfo(h, TRUE, &win);           /* 把视口钉到(0,0) */
cells = csbi.dwSize.X * csbi.dwSize.Y;         /* 整个缓冲区的格子数 */
FillConsoleOutputCharacterA(h, ' ', cells, home, &written);  /* 填空格 */
FillConsoleOutputAttribute(h, csbi.wAttributes, cells, home, &written);
SetConsoleCursorPosition(h, home);             /* 光标回左上 */
```

几个容易踩的坑都处理了：

- 只清「窗口」不够：默认缓冲区有 9001 行，如果之前滚动过，窗口外还有旧内容，所以清的是 `dwSize`（整个缓冲区）。
- 光标要放回**视口**左上角而不是缓冲区 (0,0)：如果视口被滚到了下方，写 (0,0) 相当于写到屏幕外，画面上就是一片空白。所以先 `SetConsoleWindowInfo` 把视口拉回顶部，再取一次 `srWindow` 定位。
- 光标形状设成 1 像素高且隐藏（`dwSize=1, bVisible=FALSE`），避免闪烁的光标压在地图上。

## 6.6 为什么用 _getch 而不是 scanf

游戏要「按一下立刻响应」。`scanf` 要等回车、会回显、会把输入留在缓冲区里，按一下 `w` 再按回车才能动，体验完全不对。`_getch()` 直接从控制台读一个字符，不回显、不缓冲。

# 七、子系统详解

## 7.1 移动与传送（move.c）

移动的核心是 `try_move(dr, dc)`：先算目标格，再判断目标格是什么地砖，最后决定「能不能过去」。

```
try_move(dr, dc)
  ├─ 在洞穴？ → extra_move_cave(dr, dc) 并返回
  ├─ 越界？ → 返回（不动）
  ├─ 取目标格 tile（按 mapId 选 house/farm/forest）
  ├─ tile == 'D' → 进洞穴（extra_enter_cave）
  ├─ tile == 'F' → 房屋→农田，或 森林→农田
  ├─ tile == 'H' → 回房屋
  ├─ tile == 'W' → 森林已解锁？进森林 : 提示「先去做任务」
  ├─ tile 是 '#' / 'T' / 'R' → 挡住
  └─ 否则 → 更新 row/col
```

| 地砖 | 从哪张图 | 去哪里 | 落点 |
| `F` | 房屋 | 农田 | (8,7) |
| `F` | 森林 | 农田 | (8,10) |
| `H` | 农田 | 房屋 | (8,7) |
| `W` | 农田 | 森林（需解锁） | (8,7) |
| `D` | 房屋 | 洞穴 | (97,49) |
| `H` | 洞穴 | 房屋 | (5,11) |

**注意 `F` 在不同地图语义不同**：在房屋里它是「出去到农田」，在森林里它是「回到农田」。这是刻意的——两侧都是农田，所以同一个字符可以复用，玩家感受到的是「走到农田」。

## 7.2 工具与体力（action.c）

`use_tool()` 按手持工具分三种行为，体力消耗统一 −2：

| 工具 | 条件 | 效果 |
| 锄头 | 在农田，脚边 4 格有 `x` | 把 `x` 变 `~`（开垦），−2 体力 |
| 萝卜／南瓜种子 | 在农田，脚边 4 格有 `~`，且种子数 >0 | 种下 `g`/`p`，`growTimer=2`，种子 −1（**不耗体力**） |
| 斧头 | 在森林，脚边 4 格有 `T` | 树变 `.`，木材 +2，−2 体力 |
| 镐子 | 在森林，脚边 4 格有 `R` | 石块变 `.`，石头 +2，−2 体力 |

「脚边 4 格」的判定顺序固定为**上、下、左、右**，找到第一个符合条件的就返回，不会一次翻四格。这是「就近交互」的最简实现。

## 7.3 种植循环（状态机）

农田格子的完整生命周期：

```
x（未开垦）
  │ 锄头 + J
  ▼
~（已开垦）
  │ 种子 + J
  ▼
g / p（幼苗，growTimer=2）
  │ 睡一觉 → timer 2→1
  │ 再睡一觉 → timer 1→0
  ▼
G / P（成熟）
  │ K 收获
  ▼
~（回到已开垦，可直接再种）
```

值得强调的是：**收获后回到 `~` 而不是 `x`**，所以第二轮种植不用重新锄地。这个细节决定了游戏节奏——前期锄地很累，后期有了熟地就轻松。

## 7.4 背包（两套键位并存）

背包同时支持两种操作方式，这是为了照顾不同习惯：

- **数字直选**：`1`~`5` 直接切换手持
- **上下循环**：`↑` 上一个、`↓` 下一个，到头循环（`hoe → axe → pickaxe → radish_seed → pumpkin_seed → hoe`）
- **吃**：`e` 吃萝卜（体力 +10，不超过上限），`r` 吃南瓜（+8）
- **关闭**：`b`

吃食物有前置条件 `game.radish > 0 && game.energy < game.maxEnergy`，意思是没存货或体力已满就吃不了，避免浪费。

## 7.5 任务牌

两个任务，都是「达到条件后按键提交」：

| 任务 | 条件 | 奖励 |
| 一 | 金币 ≥150 | 解锁森林（`forestUnlocked=1`） |
| 二 | 木材 ≥5 且 石块 ≥3 | 扣 5 木 3 石，金币 +100 |

任务牌是个**模态小循环**（`while(1){ 清屏 → 画 → 读键 → 判断 }`），按 `q` 才 `break` 回主循环。商店用的是同一套结构。

## 7.6 商店

| 键 | 交易 | 价格 | 前置条件 |
| `1` | 卖萝卜 | +20 | 有萝卜 |
| `2` | 买萝卜种子 | −8 | 金币 ≥8 |
| `3` | 卖木材 | +5 | 有木材 |
| `4` | 卖石块 | +2 | 有石块 |
| `5` | 买南瓜种子 | −20 | 金币 ≥20 |
| `6` | 卖南瓜 | +55 | 有南瓜 |
| `7` | 卖矿石 | +6 | 有矿石（洞穴产物） |
| `8`/`q` | 离开 | — | — |

经济平衡的直觉：萝卜种子 8 金币、卖 20，一次赚 12；南瓜种子 20、卖 55，一次赚 35，但生长两天、种子贵。矿 6 金币一个偏低，但挖矿零成本（只花体力），所以它是「体力换钱」的补充渠道。

## 7.7 过夜结算

```c
void game_next_day(void)
{
    game.day++;
    game.energy = game.maxEnergy;     /* 体力回满 */

    for(r...){ for(c...){
        if(farm[r][c]=='g'||farm[r][c]=='p'){
            growTimer[r][c] = growTimer[r][c] - 1;
            if(growTimer[r][c] <= 0){
                farm[r][c] = (farm[r][c]=='g') ? 'G' : 'P';
            }
        }
    }}
}
```

只有「幼苗」会倒计时，成熟作物不会继续减（否则会减成负数）。

## 7.8 存读档

**格式**：纯文本，三个槽位 `save1.txt` / `save2.txt` / `save3.txt`，写在 exe 同目录。

**为什么用文本而不是二进制？** 三点：出问题时能用记事本打开看；不用考虑结构体对齐和字节序；字段少（15 个数字 + 20 行地图 + 160 个计时器），体积可接受。

**内容分层**：

```
第 1 行：15 个整数（天数 体力 金币 种子 南瓜种子 萝卜 南瓜 木材 石块 森林解锁 任务二 地图 row col 手持）
接下来 10 行：农田地图（每行 16 字符）
接下来 10 行：森林地图
接下来 160 个数：growTimer（10×16，空格分隔）
接下来：洞穴段（见第八章）
```

**房屋地图为什么不存？** 因为房屋的墙和家具永远不变，存了纯属浪费。只有农田和森林会因玩家行为改变。

**读档时的健壮性处理**：读地图行用 `%16s`、读洞穴行用 `%101s`，这是**限宽**读取——万一存档被手工改坏，长度超了也只读到缓冲区大小，不会写穿栈。这是唯一保留的「防御」，因为代价为零。

# 八、洞穴扩展详解

## 8.1 设计目标

不是「迷宫」，是「洞穴」。两者的区别：

| 迷宫 | 本作洞穴 |
| 单格宽走廊，处处死路 | 3 格宽走廊，房间是开阔的矩形 |
| 靠试错找路 | 靠视野探索，方向感明确 |
| 一张图走完 | 大地图 + 跟拍镜头，有「走不到头」的感觉 |

所以核心是两个决定：**房间 + 宽走廊**的地形，以及**有限视野 + 相机跟随**的呈现。

## 8.2 生成算法

`cave_generate()` 分七步：

1. **铺墙**：整个 101×101 填 `#`，每行末尾补 `'\0'`。
2. **固定入口大厅**：`rooms[0]` 直接写死为 (88,44)~(99,56)，保证每次进洞出口都在同一个位置、且足够宽敞。
3. **随机房间**：循环 9 次（`ROOM_MAX-1`），每次最多试 120 回：
   - 高度 `h = 6 + rand()%6` → 6~11
   - 宽度 `w = 8 + rand()%7` → 8~14
   - 左上角 `r1 = 2 + rand()%(CAVE_ROWS-4-h)`，`c1` 同理
   - 与已存在的每个房间做重叠检测，重叠就重试
   - 成功就把 `Room` 存进 `rooms[]`，`roomCount++`
4. **挖房间**：把每个 `Room` 范围内的格子改成 `.`。
5. **连通**：先按顺序把相邻两个房间用 L 形走廊连起来，再随机加环路（`rand()%2` 决定要不要多连一条）。
6. **放入口**：`cave[99][49] = 'H'`。
7. **放鬼与矿石**（见 8.4、8.6）。

**为什么房间数量不固定？** 因为 120 次尝试可能失败（房间太密挤不下），`roomCount` 实际落在 3~10 之间。这带来地图的多样性：有时候是几个大房间稀疏分布，有时候是十个小房间挤在一起。

## 8.3 重叠判定与走廊

```c
static int rooms_overlap(Room a, Room b)
{
    return !(a.r2 + 2 < b.r1 || b.r2 + 2 < a.r1 ||
             a.c2 + 2 < b.c1 || b.c2 + 2 < a.c1);
}
```

这是「矩形不相交」判定的取反，但每个边界都 **+2**，含义是要求两个房间之间至少留 2 格墙。**为什么要留 2 格？** 因为走廊是 3 格宽的，如果房间贴在一起，走廊会把两个房间「糊」成一个，失去房间感；留 2 格刚好让走廊能从中间穿过而不把墙削光。

走廊生成分水平和垂直两段：

```c
static void carve_h(int r, int c1, int c2)   /* 水平走廊，r 固定 */
{
    ...
    for(c=c1;c<=c2;c++){
        for(dr=-1;dr<=1;dr++){                /* 上下各扩 1 格 → 3 格宽 */
            int rr = r + dr;
            if(rr>0 && rr<CAVE_ROWS-1 && c>0 && c<CAVE_COLS-1){
                cave[rr][c] = '.';
            }
        }
    }
}
```

参数 `c1 > c2` 时先交换，所以调用方不需要关心方向。连接两个房间时取各自中心点：先在 A 的中心高度水平挖到 B 的列，再在 B 的列垂直挖到 B 的中心高度，形成一个「L」。

## 8.4 相机跟随与钳制

```c
static void camera_update(void)
{
    camRow = game.row - MAP_ROWS / 2;      /* 人物居中 */
    camCol = game.col - MAP_COLS / 2;

    if(camRow<0) camRow = 0;               /* 左／上边界 */
    if(camRow>CAVE_ROWS - MAP_ROWS) camRow = CAVE_ROWS - MAP_ROWS;
    if(camCol<0) camCol = 0;               /* 右／下边界 */
    if(camCol>CAVE_COLS - MAP_COLS) camCol = CAVE_COLS - MAP_COLS;
}
```

**为什么先算再钳？** 直接以人物为中心，走到地图边缘时会看到地图外的内存（或空白）。钳制让镜头在地图边上「停住」，人物继续走向屏幕边缘——这是 2D 游戏的通用做法（clamp camera）。

有个细节：进入洞穴时人物在 (97,49)，而相机上限是 91，所以人物实际显示在屏幕第 6 行而不是正中间。这是钳制生效的正常表现。

## 8.5 有限视野

```c
int dr = wr - game.row;
int dc = wc - game.col;
int dist = dr*dr + dc*dc;      /* 平方距离，避免开根号 */

if(dist > 18){
    tile = ' ';
}
```

- **为什么用平方距离？** 开根号是浮点运算，慢且没必要——比较 `dr²+dc²` 和 `18` 等价于比较距离和 `√18≈4.24`。
- **为什么是 18？** 18 对应半径约 4.24 格，在 16×10 的视窗里是一个直径约 9 格的圆形区域，既不像手电筒那么窄，又保留了「看不见的地方有东西」的紧张感。
- **效果**：屏幕上是一个圆形视野，圆外全黑。鬼只有在视野内才会被画出来（`dist<=18`），但**它在视野外也能移动、也能抓你**——这就是「看不见的威胁」。

## 8.6 鬼

**数量与出生**：4 只，每只随机挑一个**离洞口（97,49）曼哈顿距离 ≥12** 的不同房间，落在房间中心。出生点另外存一份到 `ghostStartRow/Col`，用于被抓后复位。

> 选 ≥12 的理由：如果鬼生在入口附近，玩家一进洞就被抓，体验极差。12 格大约是屏幕视野的 3 倍，保证「进洞安全，深入才危险」。

**每回合的行为**（`ghost_turn` → 对每只鬼调两次 `ghost_step`）：

```c
static int ghost_step(int g)
{
    ...
    if(rand() % 100 < 20){          /* 20% 概率追击 */
        /* 四个方向里选一个能走的、离玩家最近的 */
    }
    if(choice < 0){                 /* 否则随机游荡 */
        int start = rand() % 4;
        /* 从随机方向开始，找第一个能走的 */
    }
    ...
    return ghostRow[g]==game.row && ghostCol[g]==game.col;
}
```

三个设计点：

1. **20% 追击 + 80% 游荡**：纯追击会让鬼像磁铁一样贴死你，纯随机又毫无威胁。20% 是调过的手感值——它有威胁但可以被甩开。
2. **每回合走 2 步**：玩家一步、鬼两步，制造压迫感；又因为鬼只在 20% 的时候朝你走，实际追击速度约 0.4 步/回合，跑得掉。
3. **走到能走的地方**：`cave_walkable` 只允许 `.` 和 `H`，所以鬼不会穿墙，也不会卡在石头里。

**碰撞与惩罚**：玩家移动到鬼所在的格，或鬼移动到玩家所在的格，都判定为被抓：

```c
static void cave_respawn(void)
{
    game.row = 97;  game.col = 49;          /* 回洞口 */
    for(i=0;i<GHOST_COUNT;i++){             /* 所有鬼回出生点 */
        ghostRow[i] = ghostStartRow[i];
        ghostCol[i] = ghostStartCol[i];
    }
    game.energy -= 5;                        /* 体力 -5（最低 0） */
    printf("\a你被鬼抓住了！回到洞口，体力 -5。\n");
    _getch();
}
```

> `\a` 是响铃字符，控制台会「叮」一声，给玩家一个听觉反馈。

## 8.7 矿石与挖掘

- **放置**：120 次尝试，每隔一个放 `O`（矿），其余放 `R`（石），且必须满足：格子是 `.`、离洞口 ≥8、离任意一只鬼 ≥4。
- **挖掘**：`j` 键，要求手持镐子、体力 ≥2，检查脚边 4 格有没有 `O` 或 `R`：
  - `O` → 矿石计数 +1，−2 体力
  - `R` → 石头 +2，−2 体力
- **变现**：商店按 `7` 卖矿石，每个 +6 金币。

矿石没有进 `Game` 结构体，而是 `extra.c` 内部的 `oreCount`，对外只提供 `extra_ore_count()` 和 `extra_sell_ore()`。背包界面和商店通过这两个函数读写，**不知道**它存在哪。这是模块封装的直接体现。

## 8.8 洞穴的存读档

洞穴状态用独立的一段追加在存档末尾：

```
cave2 <caveReady> <oreCount> <GHOST_COUNT>
<鬼0行> <鬼0列> <鬼1行> <鬼1列> ... （4 对）
<cave 的 101 行，每行 101 字符>
```

**为什么标记叫 `cave2` 而不是 `cave`？** 版本号。第一版只有 1 只鬼，格式是 `cave ready ghostRow ghostCol ore`；改成 4 只后字段变了，如果还叫 `cave`，旧存档会被按新格式误读成乱码。改个名字，旧档读到 `cave` 时 `strcmp` 不匹配，直接跳过洞穴段——人物、农田、金币照常读，只是洞穴重新生成。**这是最小代价的格式演进。**

# 九、关键算法与复杂度

| 操作 | 时间复杂度 | 说明 |
| 一帧渲染 | O(R×C) = O(160) | 固定 10×16，常数 |
| 清屏 | O(缓冲区大小) | 约 120×9001 个格子，API 内部批量处理 |
| 洞穴生成 | O(房间数² × 尝试数 + 走廊长度) | 一次性，进游戏时执行 |
| 鬼移动 | O(鬼数 × 每只步数 × 4) = O(32) | 每回合，常数 |
| 视野判定 | O(视窗格数) = O(160) | 每格一次整数平方比较 |
| 存档 | O(地图大小) = O(10k) | 写 101×101 字符 |
| 读档 | 同上 | |

所有热点都是常数级，实际瓶颈在控制台输出（`printf` 逐字符写）。如果要做大地图优化，方向是「把整帧拼成一个字符串，一次 `fwrite`」，而不是继续调算法。

# 十、设计取舍：为什么这样做

## 10.1 全局单例 vs 参数传递

**选择：全局 `Game game` + `extern`。**

18 个字段几乎每个函数都要用，如果传参，要么传 18 个实参（`use_tool()` 会变成 `use_tool(int *row, int *col, int *energy, ...)`），要么传结构体指针。而课程要求不用 `->`，传指针就得 `(*p).row`，比 `game.row` 难看得多。

代价是**耦合**：任何函数都能改任何字段，编译器不拦。缓解办法是**纪律 + 命名**：只改自己负责的字段（`action.c` 不动 `camRow`，`extra.c` 不动 `bagOpen`）。

## 10.2 文本存档 vs 二进制

**选择：文本。**

优点：可读、可调试、可手改、跨平台无对齐问题。缺点：体积大（11 KB vs 约 2 KB）、解析要处理格式。

在这个体量下，可调试性的价值远大于 9 KB 的空间。

## 10.3 矩形房间 vs 迷宫算法

**选择：矩形房间 + L 形走廊。**

标准迷宫算法（DFS 回溯）生成的是「单格宽、处处死路」的结构，在 10×16 的小视窗里看起来像一团乱线，而且玩家容易迷路、体验差。矩形房间的方案实现更短（约 80 行）、结果更像「洞穴」。

## 10.4 固定 10×16 视窗 vs 跟随分辨率

**选择：视窗固定 10×16，靠相机移动表现大世界。**

好处：地图数据永远是 10×16，渲染代码不用管分辨率；洞穴只需要「换一个数据源」。代价：窗口大小变化时视野大小不变（换个更大的窗口也是看到 10×16）。

## 10.5 去掉防御性检查

这是一次有意识的取舍：为了代码简洁，删掉了 `GetConsoleScreenBufferInfo`、`fscanf` 等的返回值检查。但**保留了两类检查**：

- **边界检查**：`cave_walkable`、`extra_move_cave` 的坐标范围、`%16s` 的宽度。删了会越界读／写穿栈，是真实崩溃风险，不是「形式主义」。
- **空指针检查**：`fopen` 失败时提示并返回。删了会 `fprintf(NULL)`。

判断标准很简单：**删掉它会不会导致未定义行为？会就留，不会就删。**

> 这里有个踩过的坑值得记一笔：删 `if(!GetConsoleScreenBufferInfo(...))` 时，把里面那句**调用**一起删了，导致 `csbi` 从未被赋值，清屏用了栈上的垃圾值——表现为画面叠影、光标乱跳。教训是「删判断，别删调用」。

## 10.6 为什么洞穴入口在房屋里

`D` 放在房屋 (5,12)，而不是农田或森林。理由是叙事：洞穴是「从家里地板下去」的地窖，符合星露谷的设定（矿洞在山上，但小屋地下室也说得通）。功能上，房屋是玩家每天必经之地，放在这里保证「随时能去，不用先解锁森林」。

# 十一、已知限制与改进方向

| 限制 | 现状 | 改进方向 |
| 窗口尺寸未固定 | 窗口小于 17 行时画面会滚动 | 启动时 `SetConsoleScreenBufferSize` 固定为 60×30 |
| 体力为 0 无惩罚 | 只是不能干活，不会晕倒 | 加「体力归零强制回屋、次日体力减半」 |
| 鬼的 AI 简单 | 20% 贪心 + 80% 随机，不会绕路 | 加 BFS 寻路，或让鬼只在「同房间」内追击 |
| 无音效 | 只有 `\a` 响铃 | 用 `Beep(freq, duration)` 做简单音效 |
| 存档无版本号字段 | 靠 `cave2` 标记区分 | 在文件头加 `v1` 之类的版本行 |
| 地图硬编码 | `row<9`、`col<15` 写死在 `action.c` | 改成 `MAP_ROWS-1`、`MAP_COLS-1` |
| 无存档缩略信息 | 读档要先记住哪个槽存了什么 | 存档时多写一行天数／金币，读档界面展示 |

# 十二、答辩指南

## 12.1 三分钟演示脚本

按这个顺序演，每步都有明确目的：

| 时间 | 动作 | 要讲的话 |
| 0:00 | 双击 `build_run.bat` | 「一条命令编译并运行，gcc 4.9.2，-Wall -Wextra 零警告」 |
| 0:10 | 开局站定不动 | 「这是房屋，10×16 的地图，`@` 是玩家，右下角是状态栏」 |
| 0:20 | 走到 `F` 下农田 | 「地砖驱动传送，`F` 在房屋是出口，在森林是回农田」 |
| 0:35 | 锄地、播种、按键 | 「锄头把 `x` 变 `~`，种子种下 `g`，两天成熟」 |
| 0:50 | 回屋睡一觉 | 「`K` 在床边睡觉，作物计时 −1，体力回满」 |
| 1:10 | 去商店卖东西、买种子 | 「价目表在这，萝卜 20、南瓜 55」 |
| 1:25 | 任务牌交 150 金币 | 「解锁森林，这是全局状态 `forestUnlocked`」 |
| 1:40 | 进森林砍树 | 「斧头砍树 +2 木材」 |
| 1:55 | 回屋走 `D` 进洞 | 「重点来了：101×101 的随机洞穴」 |
| 2:05 | 洞里走几步 | 「相机跟随，边缘会停住；视野只有半径 4 格」 |
| 2:25 | 被鬼抓一次 | 「4 只鬼，每回合走 2 步，20% 概率追我；抓到回洞口扣 5 体力」 |
| 2:45 | 挖矿、回商店卖 | 「矿在商店按 7 卖，6 金币一个」 |
| 2:55 | F5 存档 → F9 读档 | 「洞穴状态也进存档，读回来还是这个洞穴」 |

## 12.2 代码走读路线

老师翻代码时，按这个顺序讲，**每个文件只说一件事**：

1. `game.h` —— 「这是契约，结构体和函数声明都在这，六个文件只通过它通信」。
2. `main.c` —— 「五行，入口只调两个函数」。
3. `game.c` 的 `game_run` —— 「主循环，按优先级分发按键」。
4. `move.c` 的 `try_move` —— 「地砖驱动的移动」。
5. `action.c` 的 `use_tool` —— 「按手持工具分派」。
6. `extra.c` 的 `cave_generate` —— 「洞穴生成，重点讲 3 步：铺墙、放房间、连通」。
7. `extra.c` 的 `ghost_step` —— 「鬼的 AI，20% 贪心 + 80% 随机」。

## 12.3 高频问答（30 问）

### A 组：架构与分包

**Q1 为什么用全局 `struct Game` 而不是传参？**
状态有 18 个字段，几乎每个函数都要用；传参要么 18 个实参，要么指针（课程不让用 `->`）。全局单例让签名保持干净，代价是耦合，靠「各文件只改自己字段」的纪律约束。

**Q2 `static` 函数有什么用？**
限制可见性。`try_move`、`carve_h`、`ghost_step` 这些只在本文件用，加 `static` 后不进入全局符号表，不会和其他文件重名，也让读者一眼知道「这个函数外面不用管」。

**Q3 一个 `.c` 里为什么要 `#include` 一堆头文件？**
每个文件只包含自己真正用到的。`move.c` 只用到 `stdio`（提示信息）和 `conio`（暂停），不需要 `windows.h`。这样依赖关系一目了然。

**Q4 为什么 `game.h` 里的数组要 `extern`？**
定义（分配内存）放在 `game.c`，头文件只声明「有这么个东西」。如果头文件里直接写 `char house[10][17];`，五个 `.c` 各包含一次就会重复定义，链接报 `multiple definition`。

**Q5 改一张地图的布局要动几个文件？**
只动 `game.c`（地图字面量）。如果改尺寸，还要动 `game.h` 的 `MAP_ROWS/MAP_COLS`，以及 `action.c` 里写死的 `9`、`15`。

**Q6 加第五张地图要做什么？**
四步：`game.h` 加数组声明和 `mapId` 取值；`game.c` 加地图字面量并在 `draw_map` 里加分支；`move.c` 加传送字符；`try_move` 的取 `tile` 分支再加一层。

### B 组：洞穴算法

**Q7 房间怎么保证不重叠？**
`rooms_overlap` 用「区间不相交」判定，边界各加 2 格间距；生成时每个房间最多试 120 次，超了就少一个房间。

**Q8 为什么走廊 3 格宽？**
1 格宽在小视窗里像迷宫，3 格宽让房间之间是「通道」而不是「缝」；同时给鬼留出横向闪避的空间。

**Q9 房间数为什么不是固定的 10 个？**
尝试有失败概率（太挤就放不下），`roomCount` 实际在 3~10 之间，这带来地图多样性。

**Q10 相机为什么先算中心再钳制？**
不钳制的话，走到地图边缘会看到地图外的数据。钳制让镜头停在地图边界，人物继续走向屏幕边缘。

**Q11 视野为什么用 `dist > 18` 而不是距离 4？**
整数平方比较，不用开根号；18 对应半径约 4.24 格。

**Q12 鬼为什么不穿墙？**
`cave_walkable` 只允许 `.` 和 `H`，且限制在 1~99 的范围内。

**Q13 鬼每回合走 2 步不会太快吗？**
它有 80% 概率随机游荡，实际追击速度约 0.4 步/回合，玩家跑得掉。这是调过的手感。

**Q14 为什么被抓后所有鬼都回出生点？**
惩罚统一、可预期；否则玩家可以利用「鬼卡在某个角落」反复进出。

### C 组：C 语言细节

**Q15 `KEY_UP` 为什么是 1072？**
方向键是双字节（前缀 0/224 + 扫描码），`read_key` 把扫描码 +1000 返回避免和 ASCII 冲突；上箭头扫描码 72，所以 1000+72=1072。

**Q16 `%16s` 是什么意思？**
限宽读取，最多读 16 个字符，配合 `char[17]` 缓冲区，不会溢出。

**Q17 为什么要 `fflush(stdout)`？**
清屏是直接操作控制台缓冲区，而 `printf` 有用户态缓冲。不先 flush，可能「刚打印的内容还没真正写到屏幕，就被清屏盖掉」。

**Q18 `memset(growTimer, 0, sizeof(growTimer))` 为什么能清零整个二维数组？**
二维数组在内存里是连续的，`sizeof` 得到整个数组的字节数，`memset` 按字节填 0。

**Q19 `(enum tool)heldValue` 安全吗？**
枚举本质是 `int`，强转只要值在 0~4 之间就安全。存档是自家写的，值可控。

**Q20 `sprintf(filename, "save%d.txt", slot)` 会不会溢出？**
`filename` 是 `char[32]`，`"save1.txt"` 只有 9 字节，安全。

**Q21 为什么 `cave` 的第二维是 102 而不是 101？**
每行是 C 字符串，需要 `'\0'`。101 个可见格 + 1 个结束符 = 102。

**Q22 编译要加 `-std=c99` 吗？**
要。代码里用了块内声明（如 `int wr = viewRow + r;` 在循环体内），C89 不允许。

**Q23 为什么 `console_clear` 要先 `SetConsoleWindowInfo`？**
默认缓冲区有 9001 行，如果视口被滚到下方，把光标放到缓冲区 (0,0) 等于写到屏幕外。先把视口钉回顶部，再取一次窗口坐标定位。

**Q24 `_getch()` 和 `getchar()` 区别？**
`_getch` 不回显、不需要回车，直接从控制台读一个字符；`getchar` 走 stdin，要回车，会回显。

### D 组：游戏设计

**Q25 经济系统怎么平衡的？**
萝卜 8 买 20 卖（赚 12，一天一熟），南瓜 20 买 55 卖（赚 35，两天一熟）；矿 6 一个但挖矿只花体力，是「体力换钱」的渠道。

**Q26 体力耗尽的后果？**
目前只是不能干活，不会死。这是已知限制，改进方向是「强制回屋，次日体力减半」。

**Q27 为什么房屋地图不存档？**
房屋永不改变，存了浪费；只有农田、森林和洞穴会变。

**Q28 洞穴为什么放在房屋里？**
房屋是每天必经之地，保证「随时能去」；叙事上也说得通（地窖）。

### E 组：临场

**Q29 如果让你现场加一种作物（比如玉米），改哪里？**
四步：`game.h` 的 `enum tool` 加 `corn_seed`、`Game` 加 `cornSeed`/`corn` 字段；`game.c` 的 `game_init` 加初值、`draw_bag` 加一行；`action.c` 的 `set_held`/`bag_key`/`use_tool` 加分支；`game_next_day` 的生长判定把 `'c'` 加进去（如果要不同成熟时间，`growTimer` 初值改成 3）。约 30 行。

**Q30 如果地图改成 20×30，风险在哪？**
最大的风险不是改 `MAP_ROWS/MAP_COLS`，而是 `action.c` 里写死的 `game.row<9`、`game.col<15`——这些「魔法数字」不会随宏变化，会导致边界交互失效。正确做法是全部换成 `MAP_ROWS-1`。

## 12.4 八道必答题

这八个问题最可能被追问，答不上来会很扣分：

1. **「你这六个文件之间是怎么通信的？」** —— 只通过 `game.h`：类型、常量、`extern` 变量、函数声明。没有跨文件的 `static` 访问。
2. **「洞穴为什么要 101×101？」** —— 视窗才 10×16，地图必须远大于视窗才有「探索」的感觉；101 是奇数，中心点唯一，也避免了房间对齐的规律感。
3. **「视野那个 18 是怎么来的？」** —— 18 是平方距离阈值，对应半径约 4.24 格，在 16×10 的视窗里是直径约 9 格的圆。
4. **「鬼会不会卡在墙里？」** —— 不会，`cave_walkable` 只允许 `.` 和 `H`。
5. **「存档怎么保证读回来是对的？」** —— 格式固定、字段顺序固定；地图行限宽读取；洞穴段带 `cave2` 标记做版本区分。
6. **「为什么不用 `system("cls")`？」** —— 每次 fork 一个子进程，几十毫秒，闪烁明显；改成了控制台 API 批量填充。
7. **「主循环里那几个 `if` 的顺序为什么是这样？」** —— 存档最优先（任何界面都能存）→ 背包模态 → 交互 → 移动兜底。
8. **「如果两个人同时改这个项目，会冲突吗？」** —— 冲突面很小：一个人改 `extra.c` 一个人改 `action.c`，只有 `game.h` 是共享的，加字段时注意别同时改同一行。

## 12.5 现场加需求的回答模板

如果老师现场提需求（「加个下雨天」「让鬼会掉血」），按这个结构答，别急着写代码：

1. **先定位影响面**：「这个需求影响的是状态、规则还是表现？」
2. **说出要改的文件和字段**：「加天气要动 `Game` 加 `weather`，`game_next_day` 里随机，`draw_status` 里显示。」
3. **说清副作用**：「下雨会影响作物生长，得改 `growTimer` 的递减规则；存档格式要加一个字段。」
4. **给出最小可行版**：「第一版可以只做显示，不做玩法影响。」

## 12.6 答不上来怎么办

- 不要编。说「这块我当时是按 X 思路做的，具体数值我需要回去看一下代码」比胡诌强。
- 把问题拉回你熟的领域：「这个和洞穴生成是同一套思路，那边我是这么处理的……」
- 主动承认取舍：「这里确实是个简化，当时优先保证能跑通。」

# 十三、评分点对照

> 下表是通用评分维度的对照，具体分值以课程要求为准，请按实际情况调整。

| 维度 | 本作的证据 | 可能的扣分点 |
| 功能完整性 | 三张原地图 + 洞穴，全部可玩 | 若某项功能演示失败 |
| 代码结构 | 6 文件分包、44 个函数、单向依赖 | 若讲不清为什么这样拆 |
| 算法质量 | 房间生成、重叠判定、相机钳制、平方距离视野 | 若说不出复杂度 |
| 健壮性 | 边界检查、限宽读取、存档版本标记 | 窗口过小会滚动 |
| 代码规范 | 0 warning、命名自解释、无魔法数（大部分） | `action.c` 里仍有 `9`/`15` 硬编码 |
| 文档 | 本说明书 + README | — |
| 答辩表现 | 12.1 的演示脚本 + 12.3 的问答 | 答不上必答题 |

## 13.1 最容易丢分的地方

1. **演示时崩溃**。对策：提前编译好 `game.exe`，演示前先跑一遍完整流程，确认存档文件存在。
2. **说不清洞穴生成**。这是全项目技术含量最高的部分，必须能白板画出「铺墙 → 放房间 → 连通」。
3. **答不出为什么这样拆**。分包不是「文件多就分高」，要能说出标准（数据归属／变化频率／入口）。
4. **被问到硬编码**。主动承认 `action.c` 里的 `9`/`15` 是遗留问题，并说出改法。

# 附录 A 完整键位表

| 键 | 功能 | 生效场景 |
| `W` `A` `S` `D` / 方向键 | 移动 | 非背包状态 |
| `Q` | 退出游戏 | 非背包状态 |
| `B` | 打开／关闭背包 | 全局 |
| `1`~`5` | 直接切换手持 | 全局 |
| `↑` `↓` | 背包内循环切换手持 | 背包打开时 |
| `J` | 使用当前工具／在洞穴挖矿 | 全局 |
| `K` | 互动（睡觉／商店／任务牌／收获） | 全局 |
| `E` | 吃萝卜（+10 体力） | 背包打开时 |
| `R` | 吃南瓜（+8 体力） | 背包打开时 |
| `F5` | 存档（选 1/2/3） | 全局 |
| `F9` | 读档（选 1/2/3） | 全局 |

# 附录 B 常量与数值一览

| 常量 | 值 | 位置 | 含义 |
| `MAP_ROWS` | 10 | `game.h` | 三张地图的行数 |
| `MAP_COLS` | 16 | `game.h` | 三张地图的列数 |
| `CAVE_ROWS` | 101 | `extra.c` | 洞穴行数 |
| `CAVE_COLS` | 101 | `extra.c` | 洞穴列数 |
| `ROOM_MAX` | 10 | `extra.c` | 房间数量上限 |
| `GHOST_COUNT` | 4 | `extra.c` | 鬼的数量 |
| 初始金币 | 80 | `game_init` | — |
| 初始体力 | 30/30 | `game_init` | — |
| 初始种子 | 4 + 4 | `game_init` | 萝卜 + 南瓜 |
| 视野阈值 | 18 | `extra_draw_cave` | 平方距离 |
| 鬼追击概率 | 20% | `ghost_step` | 每步 |
| 鬼每回合步数 | 2 | `ghost_turn` | — |
| 被抓扣体力 | 5 | `cave_respawn` | — |
| 房间离洞口 | ≥12 | `cave_generate` | 曼哈顿距离 |
| 矿石放置尝试 | 120 | `cave_generate` | — |

# 附录 C 存档文件格式

以 `save1.txt` 为例（`<...>` 为占位）：

```
<day> <energy> <coins> <seed> <pumpkinSeed> <radish> <pumpkin> <wood> <stone> <forestUnlocked> <task2Done> <mapId> <row> <col> <heldValue>
<farm 第 0 行，16 字符>
...（共 10 行）
<forest 第 0 行，16 字符>
...（共 10 行）
<growTimer[0][0]> <growTimer[0][1]> ...（共 160 个数，最后一个后面有个空格）
cave2 <caveReady> <oreCount> 4
<鬼0行> <鬼0列> <鬼1行> <鬼1列> <鬼2行> <鬼2列> <鬼3行> <鬼3列>
<cave 第 0 行，101 字符>
...（共 101 行）
```

读取顺序必须与写入严格一致，否则会读到错位的数据。

# 附录 D 术语表

| 术语 | 含义 |
| 地砖 | 地图数组里的一个字符，代表该格的类型 |
| 模态 | 打开后独占输入，必须先关闭才能做别的事（背包、商店、任务牌） |
| 相机／镜头 | 决定「地图的哪一块显示在屏幕上」的偏移量 |
| 钳制 | 把数值限制在合法区间内（`clamp`） |
| 视窗 | 屏幕上显示地图的那一块固定区域，10×16 |
| 帧 | 一次「清屏 → 绘制 → 等按键 → 处理」的完整循环 |
| 分包 | 把单文件程序按职责拆成多个源文件 |
| 单向依赖 | A 调用 B，B 不调用 A，避免循环 |
"""

build(CONTENT)
doc.save(OUT)
print("saved", OUT)
