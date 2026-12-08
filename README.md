# knowledge-card · 教辅知识卡排版

把教材知识点排成 **A4 可打印知识卡**，导出 **300dpi 高清 PNG**。

面向教师、家长、自学者：一张卡讲清一个知识点，打印出来就能发给学生。

## 为什么不直接用 AI 生图

教材内容含大量汉字与公式，**生图模型会写错字、漏符号，而且改一个字就得整张重抽**。

本 skill 走另一条路：HTML/CSS 排版 → 手写 SVG 画几何图形 → Chrome 无头浏览器渲染成 A4 300dpi PNG。文字永远准确，改一个字只改一行。

## 特点

| 能力 | 说明 |
|---|---|
| 九种版式 | 概念卡、对比表、流程图、公式卡、易错清单等，见 `assets/snippets.html` |
| 溢出自动检测 | 底部 10px 有像素即告警，避免内容被裁 |
| 页脚缺失检测 | 防止漏页 |
| 批量导出 | `scripts/export_cards.py` 一次跑完整个目录 |
| 自动探测浏览器 | Chrome / Edge，Windows / macOS / Linux |

## 尺寸规范

```
794 × 1123 CSS px  = A4 @ 96dpi
× 3.125            = 2481 × 3509 px ≈ A4 @ 300dpi
```

`--window-size=794,1123` 与 `--force-device-scale-factor=3.125` 必须同时给，缺一个得到的就不是 A4@300dpi。

## 安装

```bash
git clone https://github.com/summer87-cz/knowledge-card.git ~/skills/knowledge-card
pip install pillow
```

## 用法

> 把青岛版九年级上册 4.2「圆心角与圆周角」做成知识卡

生成 HTML 后导出：

```bash
python scripts/export_cards.py <目录> --dpi 300
```

## 目录结构

```
SKILL.md                    工作流与规范
assets/card.css             样式源（所有卡片共用）
assets/template.html        干净起手页
assets/snippets.html        九种版式可视化预览
scripts/export_cards.py     批量导出 + 自检
references/layout-spec.md   尺寸 / 字号 / 容量预算 / SVG 规范
references/pitfalls.md      十条实战坑
```

---

## 维护者

本项目由 **AI-Brain** 独立开发与维护（ima 知识号同名）。
GitHub 账号：[@summer87-cz](https://github.com/summer87-cz)

## 许可

MIT
