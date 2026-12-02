# journal-figure-style

这是按期刊切换的 matplotlib 科研绘图模板：换一个期刊名，就切换到对应期刊的栏宽、字体、字号、刻度和导出格式。图按最终尺寸直接画，并自带字号和线宽检查。

A matplotlib template that switches figure width, fonts, tick style and export settings by journal name, and checks the result against the journal's minimum font size and line width.

![Elsevier 示例](Examples/elsevier_demo_preview.png)

> 示例图使用合成数据，仅作演示。

## 预设

| key（别名） | 期刊 | 单栏 / 双栏 (mm) | 字体 | 线条图导出 | 已核实 |
|---|---|---|---|---|---|
| `elsevier`（`jecs`、`ceramint`、`actamat`） | JECS、Ceram. Int.、Acta Mater. 等 | 90 / 190 | Arial 7 pt | PDF + 1000 dpi TIFF | ✓ |
| `nature`（`natcomm`） | Nature 系列 | 89 / 183 | Arial 7 pt，子图标号用粗体 **a** | PDF + 600 dpi | ✓ |
| `aps`（`prl`、`prb`） | Physical Review 系列 | 85 / 178 | Times New Roman 9 pt | PDF + 600 dpi | ✓ |
| `rsc` | RSC 期刊 | 83 / 171 | Arial 7 pt | PDF + 600 dpi | ✓ |
| `acers`（`jacers`、`wiley`） | J. Am. Ceram. Soc. 等 | 80 / 170 | Arial 8 pt | PDF + 600 dpi | ✗ |
| `acs` | ACS 期刊 | 82.5 / 178 | Arial 7 pt | PDF + 1200 dpi | ✗ |
| `jcsj` | J. Ceram. Soc. Jpn. | 80 / 170 | Arial 8 pt | PDF + 600 dpi | ✗ |

标“✗”的预设没能在官方页面核实，使用时会弹出警告。投稿前请对照 `JOURNALS[...]["source"]` 里的链接再确认。

## 用法

```python
from journal_style import journal_figure, save_figure, panel_labels, check_figure

with journal_figure("elsevier", width="single", height_mm=65) as (fig, ax):
    ax.plot(x, y, label="Sample A")
    ax.set_xlabel(r"2$\theta$ (°)")
    panel_labels(fig, [ax])        # (a) 或粗体 a，按期刊惯例
    check_figure(fig)              # 打印低于期刊下限的字号、线宽、标记
    save_figure(fig, "fig1", kind="line")
```

- `width`：取 `"single"`、`"onehalf"` 或 `"double"`，也可以直接给 mm 数值。
- `kind`：`"line"` 是曲线图（导出 PDF + TIFF），`"combo"` 是曲线加照片，`"photo"` 是 SEM 或光学照片（只导出 TIFF）。
- 样式只在 `with` 块内生效，不改全局 rcParams，保存也要放在块内。
- 导出时不裁边，保证物理尺寸准确；PDF 嵌入 TrueType 字体，文字可以直接编辑。
- 默认用 Okabe–Ito 色盲友好配色，刻度朝内，图例无边框。

运行示例脚本，可以重新生成全部示例图：

```bash
python demo_journal_figures.py
```

依赖：Python ≥ 3.9、matplotlib ≥ 3.8、numpy。

## 参考

- [Elsevier artwork sizing](https://www.elsevier.com/authors/policies-and-guidelines/artwork-and-media-instructions/artwork-sizing)
- [Nature research figure guide](https://research-figure-guide.nature.com/figures/preparing-figures-our-specifications)
- [APS style basics](https://journals.aps.org/authors/style-basics)
- [RSC figures guidelines](https://www.rsc.org/journals-books-databases/author-and-reviewer-hub/authors-information/prepare-and-format/figures-graphics-images)
- 设计思路借鉴了 [tysun1209/prl-style](https://github.com/tysun1209/prl-style) 和 [SciencePlots](https://github.com/garrettj403/SciencePlots)

## License

[MIT](LICENSE)
