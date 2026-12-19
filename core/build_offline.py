"""Build the contest ZIP from the two local frontends."""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
NAME = "宝藏大陆离线版"
SAMPLES = {
    "数学": [
        ("异分母分数相加", "计算 1/2 + 1/3。", "2/5", "5/6", "先通分成 3/6 和 2/6，再加分子。"),
        ("小数乘法", "计算 2.4 × 0.5。", "12", "1.2", "乘以 0.5 相当于取一半。"),
        ("长方形周长", "长方形长 8 厘米、宽 5 厘米，求周长。", "40 厘米", "26 厘米", "周长是 (8 + 5) × 2，长乘宽求的是面积。"),
        ("平均数", "三次跳绳分别跳了 72、84、90 下，平均每次多少下？", "84 下", "82 下", "先求和 246，再除以 3。"),
        ("分段运算", "计算 48 ÷ (6 + 2)。", "10", "6", "先算括号里的加法。"),
    ],
    "英语": [
        ("一般现在时", "She ___ (go) to school by bus every day.", "go", "goes", "She 是第三人称单数，go 变为 goes。"),
        ("不规则复数", "There are three ___ (child) in the room.", "childs", "children", "child 的复数是 children。"),
        ("时间介词", "We have English ___ Monday.", "in", "on", "星期几前用 on。"),
        ("冠词", "I have ___ orange.", "a", "an", "orange 以元音音素开头。"),
        ("过去式", "Yesterday, I ___ (see) a rainbow.", "see", "saw", "yesterday 表示过去，see 的过去式是 saw。"),
        ("现在进行时", "Look! They ___ (play) football.", "play", "are playing", "Look! 提示动作正在发生，they 搭配 are。"),
    ],
    "语文": [
        ("多音字辨析", "给「重新」的「重」注音。", "zhòng", "chóng", "这里的「重」表示再一次。"),
        ("量词搭配", "补上量词：一（ ）清泉。", "只", "眼", "泉水的出水口叫泉眼，可以说一眼清泉。"),
        ("修改病句", "修改病句：我估计他一定会来。", "我估计他一定会来。", "我估计他会来。", "「估计」表示推测，删去「一定」即可。"),
    ],
}

def build(notebook, chart_source, esbuild, output):
    """Combine the local notebook with the statistics from the online frontend."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        package = tmp / NAME
        package.mkdir()
        site = package / "作品文件"
        shutil.copytree(ROOT / "public", site, ignore=shutil.ignore_patterns(".*"))
        home = site / "index.html"
        html = home.read_text()
        html = re.sub(r'href="https://[^"]+\.tcloudbase\.com/" target="_blank" rel="noopener noreferrer"',
                      'href="mistake-notebook/index.html"', html)
        for number, subject in enumerate(("数学", "语文", "英语"), 1):
            label = f'<span>1.{number} {subject}</span>'
            html = re.sub(f'({label}<strong>)\\d+', lambda m: m[1] + str(len(SAMPLES[subject])), html)
        home.write_text(html.replace("<title>朱恩言的宝藏大陆</title>", "<title>朱恩言的宝藏大陆 · 离线版</title>"))

        for page in site.rglob("*.html"):
            relative = "../" * (len(page.relative_to(site).parts) - 1)
            html = (page.read_text().replace('="/assets/', '="' + relative + 'assets/')
                    .replace('href="/favicon.svg"', f'href="{relative}favicon.svg"'))
            def folder_link(match):
                url = match[1]
                if ":" not in url and (page.parent / url / "index.html").is_file():
                    return f'href="{url}index.html"'
                return match[0]
            page.write_text(re.sub(r'href="([^"]+/)"', folder_link, html))

        target = site / "mistake-notebook"
        target.mkdir()
        html = (notebook / "index.html").read_text()
        online_html = (chart_source / "index.html").read_text()
        chart_start = online_html.index('<section class="charts"')
        chart_end = online_html.index('</section>', chart_start) + len('</section>')
        html = html.replace('<section class="toolbar">', online_html[chart_start:chart_end] +
                            '\n        <section class="toolbar">', 1)
        html = html.replace('class="brand" href="./"', 'class="brand" href="../index.html"')
        html = html.replace("<main>", '<main><p class="hint"><a href="../index.html">← 返回宝藏大陆</a> · 离线演示 · 预置题目为自编示例</p>', 1)
        html = html.replace("收集与整理版 · 云端识别会发送图片至 DeepSeek · 不推算答案", "离线版 · 支持手动整理、搜索和本地保存")
        html = re.sub(r'<p id="ocrStatus"[^>]*>.*?</p>', '<p id="ocrStatus" class="hint">离线版支持手动录入和图片整理。</p>', html, flags=re.S)
        html = html.replace("可以手动填写，也可以识别图片后修改。", "请手动填写题目。")
        html = html.replace("<span>错因分析会先保存本题，再进入下一步。</span>", "<span>题目保存在当前浏览器。</span>")
        html = re.sub(r'<script type="module" src="app\.mjs[^"]*"></script>', '<script src="app.js" defer></script>', html)
        html = html.replace("</head>", "<style>#ocrBtn,#analyzeBtn{display:none}</style></head>")
        (target / "index.html").write_text(html)
        chart_css = (chart_source / "styles.css").read_text()
        chart_rules = [line for line in chart_css[chart_css.index(".charts {"):].splitlines()
                       if re.search(r"chart|subject-pie|subject-legend|bar-track|bar-count|month-column|month-label", line)]
        (target / "styles.css").write_text((notebook / "styles.css").read_text() +
                                           "\n" + "\n".join(chart_rules) + "\n")

        src = tmp / "src"
        src.mkdir()
        for name in ("app", "core", "db", "analysis", "images", "recognition-fields"):
            shutil.copyfile(notebook / (name + ".mjs"), src / (name + ".mjs"))
        (src / "analysis-ui.mjs").write_text("export function attachAnalysis() {}")
        (src / "cloud-recognition.mjs").write_text('export async function recognizePictures() { throw Error("离线版请手动录入"); }')
        records = []
        for subject, items in SAMPLES.items():
            for title, question, wrong, correct, explanation in items:
                records.append(dict(id=f"demo-{len(records)+1}", title=title, subject=subject,
                                    text=question, myAnswer=wrong, correctAnswer=correct,
                                    tags=[title], notes="离线示例。 " + explanation))
        app = src / "app.mjs"
        code = app.read_text().replace("const store = createStore();", 'const store = createStore(globalThis.indexedDB, "treasure-continent-offline-v1");')
        online_app = (chart_source / "app.mjs").read_text()
        chart_code = online_app[online_app.index("function renderCharts()"):online_app.index("function openEditor(")]
        code = code.replace("function render() {", chart_code + "function render() {\n  renderCharts();", 1)
        marker = "try {\n  await refresh();\n} catch"
        if code.count(marker) != 1:
            raise ValueError("错题本启动代码已改变，请更新离线构建入口")
        seed = """
(async function startOfflineNotebook() {
try {
  const seedKey = "treasure-continent-demo-v1";
  if (localStorage.getItem(seedKey) !== "loaded") {
    const now = new Date();
    await store.merge(DEMO.map((record, index) => {
      const monthOffset = Math.floor(index / 3);
      const createdAt = new Date(now.getFullYear(), now.getMonth() - monthOffset, 1, 12);
      return createRecord({ ...record, createdAt: createdAt.toISOString() });
    }));
    localStorage.setItem(seedKey, "loaded");
  }
  await refresh();
} catch"""
        app.write_text("const DEMO = " + json.dumps(records, ensure_ascii=False) + ";\n" +
                       code.replace(marker, seed) + "\n})();\n")
        subprocess.run([esbuild, str(app), "--bundle", "--format=iife", f"--outfile={target / 'app.js'}"], check=True)

        (package / "index.html").write_text(
            '<!doctype html><html lang="zh-CN"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>宝藏大陆</title>'
            '<meta http-equiv="refresh" content="0; url=作品文件/index.html">'
            '<p><a href="作品文件/index.html">打开宝藏大陆</a></p></html>', encoding="utf-8")
        (package / "readme.txt").write_text(
            """宝藏大陆｜评委体验说明

打开作品
请完整解压 ZIP，双击本文件夹里的 index.html。建议使用 Chrome 或 Edge，无需安装或启动服务。

推荐体验
1. 错题集：点击首页「错题集」，按学科筛选或搜索。内置 14 道自编示例题
   （数学 5 道、英语 6 道、语文 3 道），点开可看题目、原答案、正确答案和备注。
   上方饼图显示学科分布，柱状图显示最近六个月的收集数量。
   可手动新增、上传图片、编辑或删除。记录保存在当前浏览器，也可导出备份。
2. 互动教程：进入 C++ 编程，展开「树」或「深搜和广搜」，打开互动练习，
   逐步观察算法如何运行。
3. 竞赛专题：按比赛打开教程和练习，查看例题、解析和参考答案。
4. 蛋仔：右下角的小蛋仔可以拖动。朝右下角拖住约 1.5 秒再松手，可以让它
   弹飞。连续轻点 10 次看烟花，30 次还有彩蛋。

开发过程
请参阅同目录的「开发过程」文件夹。建议先看 01_设计与制作说明.txt，
再看设计记录和错题本开发记录。体验作品只需打开 index.html。

线上与离线
离线可浏览教程、使用动画和手动管理错题。AI 识图和自动错因分析需要联网，
可在线上版体验：https://kids-pages-1pw.pages.dev/
""", encoding="utf-8-sig")
        process = package / "开发过程"
        process.mkdir()
        (process / "01_设计与制作说明.txt").write_text(
            """宝藏大陆｜设计与制作说明

需求
错题分散、录入费时，于是设计错题集，用 AI 辅助识别题目。
数学和编程里的抽象过程通过动画呈现，竞赛资料集中到对应专题。
加入可拖动和点击互动的小蛋仔，让学习页面更有趣。

实现
首页串联错题集、编程教程与竞赛专题。HTML 和 CSS 负责页面和样式，
JavaScript 实现目录、演示、练习反馈和错题整理。联网识图后可核对原图
再采用结果。离线提交版复用错题本界面，预置 14 道自编示例题。

分工与迭代
朱恩言负责需求设计、试用测试和反馈，使用 Codex、DeepSeek 辅助编程。
AI 根据需求和反馈编写或修改代码。根据试用反馈调整了首页目录、
专题命名、例题组织方式和蛋仔在本地预览中的显示。

随附材料
02 为网站的 Git 开发记录，03 为错题本开发记录节选。
""", encoding="utf-8-sig")
        history = subprocess.check_output(
            ["git", "log", "-30", "--date=short", "--format=%ad  %h  %s"],
            cwd=ROOT, text=True)
        (process / "02_网站开发记录.txt").write_text(history, encoding="utf-8-sig")
        records_dir = process / "03_错题本开发记录"
        records_dir.mkdir()
        for filename in ("2026-11-01-image-editing.md", "2026-11-01-review-interaction.md",
                         "2026-11-02-analysis-interaction.md"):
            source = notebook / "docs" / "changes" / filename
            excerpt = [line for line in source.read_text().splitlines()
                       if "/Users/" not in line and "localhost:" not in line]
            (records_dir / filename).write_text("\n".join(excerpt) + "\n", encoding="utf-8")

        with ZipFile(output, "w", compression=ZIP_DEFLATED) as archive:
            for path in sorted(package.rglob("*")):
                if path.is_file():
                    archive.write(path, path.relative_to(tmp))

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--notebook", type=Path, required=True)
    parser.add_argument("--chart-source", type=Path, default=ROOT.parent / "mistake-notebook-cloudflare")
    parser.add_argument("--esbuild", default="esbuild")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.notebook, args.chart_source, args.esbuild, args.output)
