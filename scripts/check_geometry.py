# -*- coding: utf-8 -*-
"""
check_geometry.py —— 知识卡几何图坐标自检

用途
----
手绘 SVG 里的"点是否真在圆上""多边形是否共圆""直线与圆位置关系是否与图注一致"
靠眼睛看不出来，必须算。本脚本扫描 HTML 里的 SVG，按数学校验坐标。

用法
----
    python check_geometry.py <目录或html文件> [...]

输出
----
逐条列出可疑点，并给出距离与半径的实际值。**报告是线索不是判决**——
圆心标记、圆外一点（如切线长的 P）、内切圆里的三角形顶点，都会正常报出来，
需结合图意人工判断。真正的错误特征是：标为"交点"却不在圆上、标为"外接圆"顶点却不共圆。

已内置的检查
------------
1. 半径 < 15 的小圆（标记点）到主体圆（半径最大的圆）圆心的距离是否等于半径
2. <polygon> 的每个顶点是否落在主体圆上
3. 同一条水平直线到圆心的距离 d，与圆的半径 r 的关系（辅助判断相交/相切/相离）

注意
----
- 一张 svg 里有多个圆时（如正多边形画外接圆 + 内切圆），脚本只取半径最大的那个作参照，
  内切圆上的点会被报为"不在圆上"，属正常。
- 容差 1.5px，坐标保留一位小数时够用。
"""

import sys
import io
import os
import re
import math
import glob

TOL = 1.5


def collect(paths):
    files = []
    for p in paths:
        if os.path.isdir(p):
            files += sorted(glob.glob(os.path.join(p, '**', '*.html'), recursive=True))
        elif os.path.isfile(p):
            files.append(p)
    return files


def check_file(path):
    try:
        s = io.open(path, encoding='utf-8').read()
    except Exception:
        return []

    out = []
    for si, svg in enumerate(re.findall(r'<svg.*?</svg>', s, re.S), 1):
        circles = [(float(a), float(b), float(c)) for a, b, c in
                   re.findall(r'<circle cx="([\d.-]+)" cy="([\d.-]+)" r="([\d.-]+)"', svg)]
        if not circles:
            continue

        cx0, cy0, r0 = max(circles, key=lambda t: t[2])
        if r0 < 15:
            continue
        tag = f"{os.path.basename(path)} 第{si}个图 (圆心 {cx0},{cy0} r={r0})"

        # 1) 标记点是否在圆上
        for sx, sy, sr in circles:
            if sr >= 15:
                continue
            d = math.hypot(sx - cx0, sy - cy0)
            if d < 1:
                continue  # 圆心标记，跳过
            if abs(d - r0) > TOL:
                out.append(f"[标记点不在圆上] {tag}  点({sx},{sy}) 距圆心={d:.2f} 半径={r0}")

        # 2) 多边形顶点是否共圆
        for poly in re.findall(r'<polygon points="([^"]+)"', svg):
            pts = [tuple(map(float, p.split(','))) for p in poly.split() if ',' in p]
            bad = [(x, y, math.hypot(x - cx0, y - cy0)) for x, y in pts
                   if abs(math.hypot(x - cx0, y - cy0) - r0) > TOL]
            if bad:
                detail = ', '.join(f'({x},{y}) 距{d:.1f}' for x, y, d in bad)
                out.append(f"[顶点不共圆] {tag}  {detail}")

        # 3) 水平直线与圆：报告 d 与 r 的关系，供人工对图注
        seen = set()
        for ya, yb in re.findall(r'<line[^>]*y1="([\d.-]+)"[^>]*y2="([\d.-]+)"', svg):
            ya, yb = float(ya), float(yb)
            if abs(ya - yb) > 0.6:
                continue
            if ya in seen:
                continue
            seen.add(ya)
            d = abs(ya - cy0)
            if d < 2 or abs(d - r0) < TOL:
                continue
            if ya > cy0 + r0 * 0.3:  # 只关心画在圆下方的直线
                rel = 'd<r 应为相交' if d < r0 else 'd>r 应为相离'
                out.append(f"[水平线位置] {tag}  直线 y={ya} → d={d:.1f}，{rel}")
    return out


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    files = collect(sys.argv[1:])
    if not files:
        sys.exit("没有找到 .html 文件")

    total = 0
    for f in files:
        res = check_file(f)
        if res:
            print('\n'.join(res))
            total += len(res)

    print(f"\n{'=' * 60}\n共 {len(files)} 个文件，输出 {total} 条待人工确认的记录。")
    if total:
        print("提示：圆心标记、圆外点、内切圆顶点属正常误报；")
        print("      真正要修的是『标为交点却不在圆上』和『标为外接圆顶点却不共圆』。")


if __name__ == '__main__':
    main()
