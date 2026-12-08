# -*- coding: utf-8 -*-
"""
export_cards.py —— 把知识卡 HTML 批量导出为 A4 / 300dpi PNG

用法
----
    python export_cards.py <html目录或单个html> [-o 输出目录] [--scale 3.125] [--dpi 300]

    python export_cards.py ./_src -o ./
    python export_cards.py ./_src/4.1-1.html

命名规则
--------
优先取 HTML 里的 <title> 作为输出文件名，没有则用 HTML 文件名。
示例：<title>青岛版九上4.1-圆的轴对称性-知识卡-P1</title> → 青岛版九上4.1-圆的轴对称性-知识卡-P1.png

自动检查（关键）
----------------
1. 溢出检测：body 有 26px 底部内边距，正常成图最底部必为空白。
   若最后 10px 出现非白像素，说明内容超出 A4 高度被裁切 → 告警。
2. 页脚检测：页脚行（y≈1080）无内容，说明页脚被顶出页面 → 告警。

依赖：Pillow（pip install pillow）
"""

import argparse
import os
import re
import shutil
import subprocess
import sys

try:
    from PIL import Image
except ImportError:
    sys.exit("缺少依赖：pip install pillow")

# ---------- 浏览器探测 ----------
CHROME_CANDIDATES = [
    r"C:/Program Files/Google/Chrome/Application/chrome.exe",
    r"C:/Program Files (x86)/Google/Chrome/Application/chrome.exe",
    r"C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
    r"C:/Program Files/Microsoft/Edge/Application/msedge.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
]

A4_W, A4_H = 794, 1123  # A4 @96dpi 的 CSS 像素尺寸


def find_browser():
    for p in CHROME_CANDIDATES:
        if os.path.exists(p):
            return p
    found = shutil.which("google-chrome") or shutil.which("chrome") or shutil.which("msedge")
    if found:
        return found
    sys.exit("找不到 Chrome / Edge，请手动指定（改 CHROME_CANDIDATES 列表）")


def get_title(html_path):
    """从 HTML 的 <title> 取输出名。先剥离注释，避免模板注释里的同名标签干扰。"""
    try:
        with open(html_path, encoding="utf-8") as f:
            head = f.read(6000)
    except Exception:
        return None
    head = re.sub(r"<!--.*?-->", "", head, flags=re.S)   # 去掉 HTML 注释
    m = re.search(r"<title>(.*?)</title>", head, re.I | re.S)
    if not m:
        return None
    name = m.group(1).strip()
    # 过滤 Windows 文件名非法字符
    for ch in '<>:"/\\|?*':
        name = name.replace(ch, "-")
    return name.strip() or None


def shoot(browser, html_path, png_path, scale):
    """调用浏览器无头模式截图（输出路径必须绝对路径）"""
    html_uri = "file:///" + os.path.abspath(html_path).replace("\\", "/")
    cmd = [
        browser,
        "--headless=new",
        "--disable-gpu",
        "--hide-scrollbars",
        f"--force-device-scale-factor={scale}",
        f"--window-size={A4_W},{A4_H}",
        f"--screenshot={os.path.abspath(png_path)}",
        html_uri,
    ]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
    return os.path.exists(png_path)


def check_layout(png_path, scale, dpi):
    """
    返回 (是否溢出, 页脚是否存在, 尺寸)
    溢出判据：最后 10px 出现非白像素（正常页底部有 26px 内边距，必为白）
    页脚判据：页脚文字行有深色像素
    """
    im = Image.open(png_path).convert("L")
    w, h = im.size
    px = im.load()

    # 底部 10px
    bottom_dark = 0
    for y in range(h - int(10 * scale / 3.125) - 1, h):
        for x in range(0, w, 3):
            if px[x, y] < 235:
                bottom_dark += 1

    # 页脚行：body padding-bottom 26px，字号 10px
    y0 = int((A4_H - 46) * (h / A4_H))
    y1 = int((A4_H - 20) * (h / A4_H))
    foot_dark = 0
    for y in range(y0, y1, 2):
        for x in range(0, w, 3):
            if px[x, y] < 200:
                foot_dark += 1

    overflow = bottom_dark > 5
    has_footer = foot_dark > 30
    return overflow, has_footer, im.size


def main():
    ap = argparse.ArgumentParser(description="知识卡 HTML 批量导出 A4/300dpi PNG")
    ap.add_argument("source", help="HTML 文件或所在目录")
    ap.add_argument("-o", "--out", default=None, help="输出目录，默认与源目录同级")
    ap.add_argument("--scale", type=float, default=3.125, help="缩放倍数，A4@300dpi 用 3.125")
    ap.add_argument("--dpi", type=int, default=300, help="写入图片的 dpi 元数据")
    args = ap.parse_args()

    src = os.path.abspath(args.source)
    if os.path.isdir(src):
        htmls = sorted(
            os.path.join(src, f) for f in os.listdir(src) if f.lower().endswith(".html")
        )
        out_dir = args.out or src
    else:
        htmls = [src]
        out_dir = args.out or os.path.dirname(src)

    if not htmls:
        sys.exit("没有找到 .html 文件")

    os.makedirs(out_dir, exist_ok=True)
    browser = find_browser()
    print(f"浏览器: {browser}\n源目录: {src}\n输出:   {os.path.abspath(out_dir)}\n")

    problems = []
    for html in htmls:
        base = get_title(html) or os.path.splitext(os.path.basename(html))[0]
        base = base.replace("/", "-").replace("\\", "-")
        raw = os.path.join(out_dir, f"_raw_{base}.png")
        final = os.path.join(out_dir, f"{base}.png")

        if not shoot(browser, html, raw, args.scale):
            problems.append((base, "截图失败"))
            print(f"✗ {base}  截图失败")
            continue

        overflow, has_footer, size = check_layout(raw, args.scale, args.dpi)

        im = Image.open(raw).convert("RGB")
        im.save(final, "PNG", dpi=(args.dpi, args.dpi), optimize=True)
        os.remove(raw)

        kb = os.path.getsize(final) // 1024
        flag = ""
        if overflow:
            flag += "  ⚠内容溢出（底部被裁）"
            problems.append((base, "内容溢出"))
        if not has_footer:
            flag += "  ⚠页脚缺失"
            problems.append((base, "页脚缺失"))
        if not flag:
            flag = "  ✓"

        print(f"✓ {base}  {size[0]}x{size[1]}  {kb}KB{flag}")

    print("\n" + "=" * 60)
    if problems:
        print("需要修正的页面：")
        for name, why in problems:
            print(f"  - {name}：{why}")
        print("\n修正方向：精简卡片内容 / 减小 .cards gap / 减小 .card padding")
        sys.exit(1)
    print(f"全部 {len(htmls)} 页导出成功，已写入 {args.dpi}dpi 元数据，可直接按 A4 实际大小打印。")


if __name__ == "__main__":
    main()
