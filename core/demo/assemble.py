"""Embed the captured images into the HTML, then package the independent player."""
import argparse
import base64
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

DEMO_NAME = "讲解演示.html"
TEMPLATE = Path(__file__).with_name(DEMO_NAME)

def make_html(images, output):
    data = {
        path.stem: "data:image/jpeg;base64," + base64.b64encode(path.read_bytes()).decode()
        for path in sorted(images.glob("*.jpg"))
    }
    template = TEMPLATE.read_text()
    output.write_text(template.replace("/* IMAGE_DATA */ {}", json.dumps(data)), encoding="utf-8")

def package_demo(archive, html):
    temporary = archive.with_suffix(".tmp")
    with ZipFile(archive) as source, ZipFile(temporary, "w", ZIP_DEFLATED) as target:
        roots = {item.filename.split("/", 1)[0] for item in source.infolist()}
        if len(roots) != 1:
            raise ValueError("提交 ZIP 应只有一个顶层文件夹")
        root = roots.pop()
        for item in source.infolist():
            if item.filename == f"{root}/{DEMO_NAME}":
                continue
            content = source.read(item)
            if item.filename == f"{root}/readme.txt":
                readme = content.decode("utf-8-sig")
                marker = "讲解演示.html"
                if marker not in readme:
                    readme = readme.replace("推荐体验", "操作导览\n可双击同目录的讲解演示.html，按章节观看或自动播放。\n\n推荐体验", 1)
                content = readme.encode("utf-8-sig")
            target.writestr(item, content)
        target.write(html, f"{root}/{DEMO_NAME}")
    temporary.replace(archive)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("images", type=Path)
    parser.add_argument("html", type=Path)
    parser.add_argument("--package", type=Path)
    args = parser.parse_args()
    make_html(args.images, args.html)
    if args.package:
        package_demo(args.package, args.html)
        html = args.html.read_text()
        args.html.write_text(html.replace('href="index.html"',
            'href="宝藏大陆离线版/index.html"', 1))
