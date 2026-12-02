"""按期刊切换的 matplotlib 绘图模板。

用法
----
    import sys; sys.path.append("../Plot_Style")      # 按实际相对路径调整
    from journal_style import journal_figure, save_figure, panel_labels, check_figure

    with journal_figure("elsevier", width="single", height_mm=65, ncols=2) as (fig, axes):
        axes[0].plot(x, y, label="CSP 300 °C")
        axes[0].set_xlabel(r"2$\\theta$ (°)")
        panel_labels(fig, axes)
        check_figure(fig)                       # 打印低于期刊下限的字号/线宽
        save_figure(fig, "Figures/fig1", kind="line")

要点
----
* 画布按期刊最终栏宽直接设定（mm），不要用 bbox_inches="tight"，否则尺寸会变。
* 所有 rcParams 只在 with 块内生效，不污染全局；保存也请放在 with 块内。
* kind 决定位图分辨率：line（曲线/线条图）、combo（曲线+照片）、photo（SEM/光学照片）。
  曲线图默认同时导出矢量 PDF（可编辑文字）和 TIFF。
* verified=False 的预设没能在官方页面核实数值，投稿前请对照 source 链接再确认。
"""
from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
import warnings

import matplotlib as mpl
import matplotlib.pyplot as plt
from cycler import cycler
import numpy as np

MM = 1 / 25.4  # mm -> inch
PT_PER_MM = 72 / 25.4

# Okabe–Ito 色盲友好配色（类别数据）；连续场推荐 viridis / cividis
OKABE_ITO = ["#000000", "#0072B2", "#D55E00", "#009E73",
             "#CC79A7", "#E69F00", "#56B4E9", "#F0E442"]
MARKERS = ["o", "s", "^", "D", "v", "<", ">", "p"]

# ---------------------------------------------------------------------------
# 期刊预设
#   widths: 单栏 / 1.5 栏 / 双栏 宽度 (mm)；max_height: 最大高度 (mm)
#   font_size: 推荐正文字号 (pt, 最终尺寸)；min_font: 下限
#   min_line: 线宽下限 (pt)；dpi: 各类图的位图分辨率
# ---------------------------------------------------------------------------
JOURNALS: dict[str, dict] = {
    "elsevier": dict(  # JECS, Ceramics International, Acta Materialia, Scripta ...
        name="Elsevier",
        widths=dict(single=90, onehalf=140, double=190), max_height=240,
        font="Arial", font_size=7, min_font=6, min_line=0.25,
        label_style="paren", label_size=8,
        dpi=dict(line=1000, combo=500, photo=300),
        verified=True,
        source="https://www.elsevier.com/authors/policies-and-guidelines/artwork-and-media-instructions/artwork-sizing",
    ),
    "nature": dict(  # Nature, Nature Materials, Nature Communications ...
        name="Nature portfolio",
        widths=dict(single=89, onehalf=136, double=183), max_height=170,
        font="Arial", font_size=7, min_font=5, min_line=0.25,
        label_style="lower_bold", label_size=8,
        dpi=dict(line=600, combo=450, photo=300),
        verified=True,
        source="https://research-figure-guide.nature.com/figures/preparing-figures-our-specifications",
    ),
    "aps": dict(  # PRL, PRB, PRMaterials ...  (字高 >= 2 mm => Times 约 8.5 pt 以上)
        name="APS (Physical Review)",
        widths=dict(single=85, onehalf=130, double=178), max_height=230,
        font="Times New Roman", font_size=9, min_font=8.5, min_line=0.5,
        label_style="paren", label_size=9,
        dpi=dict(line=600, combo=600, photo=300),
        verified=True,
        source="https://journals.aps.org/authors/style-basics",
    ),
    "acers": dict(  # J. Am. Ceram. Soc., Int. J. Appl. Ceram. Technol. (Wiley)
        name="ACerS / Wiley",
        widths=dict(single=80, onehalf=125, double=170), max_height=230,
        font="Arial", font_size=8, min_font=6, min_line=0.5,
        label_style="paren", label_size=9,
        dpi=dict(line=600, combo=600, photo=300),
        verified=False,
        source="https://ceramics.org/news-publications/journals/journal-author-instructions/",
    ),
    "rsc": dict(  # J. Mater. Chem. A/C, Nanoscale ...
        name="RSC",
        widths=dict(single=83, onehalf=120, double=171), max_height=233,
        font="Arial", font_size=7, min_font=6, min_line=0.5,
        label_style="paren", label_size=8,
        dpi=dict(line=600, combo=600, photo=600),
        verified=True,
        source="https://www.rsc.org/journals-books-databases/author-and-reviewer-hub/authors-information/prepare-and-format/figures-graphics-images",
    ),
    "acs": dict(  # ACS AMI, Chem. Mater., Inorg. Chem. ...
        name="ACS",
        widths=dict(single=82.5, onehalf=120, double=178), max_height=235,
        font="Arial", font_size=7, min_font=4.5, min_line=0.5,
        label_style="paren", label_size=8,
        dpi=dict(line=1200, combo=600, photo=300),
        verified=False,
        source="https://axial.acs.org/publishing/graphics-and-tables",
    ),
    "jcsj": dict(  # Journal of the Ceramic Society of Japan
        name="J. Ceram. Soc. Jpn.",
        widths=dict(single=80, onehalf=120, double=170), max_height=230,
        font="Arial", font_size=8, min_font=6, min_line=0.5,
        label_style="paren", label_size=9,
        dpi=dict(line=600, combo=600, photo=300),
        verified=False,
        source="https://www.jstage.jst.go.jp/browse/jcersj/_pubinfo/-char/en",
    ),
}
ALIASES = {"jecs": "elsevier", "ceramint": "elsevier", "actamat": "elsevier",
           "natcomm": "nature", "prl": "aps", "prb": "aps", "jacers": "acers",
           "wiley": "acers"}


def get_spec(journal: str) -> dict:
    key = ALIASES.get(journal.lower(), journal.lower())
    if key not in JOURNALS:
        raise KeyError(f"未知期刊 {journal!r}；可选: {sorted(JOURNALS) + sorted(ALIASES)}")
    spec = dict(JOURNALS[key], key=key)
    if not spec["verified"]:
        warnings.warn(f"{spec['name']} 预设未在官方页面核实，投稿前请对照 {spec['source']}",
                      stacklevel=3)
    return spec


def rc_params(spec: dict) -> dict:
    fs = spec["font_size"]
    lw = max(spec["min_line"], 0.6)
    serif = spec["font"] == "Times New Roman"
    return {
        "font.family": "serif" if serif else "sans-serif",
        "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
        "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
        "mathtext.fontset": "custom",
        "mathtext.rm": spec["font"], "mathtext.it": f"{spec['font']}:italic",
        "mathtext.bf": f"{spec['font']}:bold", "mathtext.sf": spec["font"],
        "mathtext.cal": f"{spec['font']}:italic", "mathtext.fallback": "stix",
        "font.size": fs, "axes.labelsize": fs, "axes.titlesize": fs,
        "xtick.labelsize": fs, "ytick.labelsize": fs, "legend.fontsize": fs - 0.5,
        "axes.linewidth": lw, "lines.linewidth": 1.0, "lines.markersize": 4,
        "lines.markeredgewidth": lw, "errorbar.capsize": 2,
        "xtick.direction": "in", "ytick.direction": "in",
        "xtick.major.width": lw, "ytick.major.width": lw,
        "xtick.minor.width": lw * 0.8, "ytick.minor.width": lw * 0.8,
        "xtick.major.size": 3, "ytick.major.size": 3,
        "xtick.minor.size": 1.6, "ytick.minor.size": 1.6,
        "xtick.minor.visible": True, "ytick.minor.visible": True,
        "xtick.top": False, "ytick.right": False,
        "legend.frameon": False, "legend.handlelength": 1.6,
        "axes.prop_cycle": cycler(color=OKABE_ITO),
        "image.cmap": "viridis",
        "pdf.fonttype": 42, "ps.fonttype": 42, "svg.fonttype": "none",
        "savefig.bbox": None, "savefig.pad_inches": 0,
        "figure.constrained_layout.use": True,
        "figure.constrained_layout.h_pad": 1 / 72, "figure.constrained_layout.w_pad": 1 / 72,
    }


@contextmanager
def journal_figure(journal: str = "elsevier", width: str | float = "single",
                   height_mm: float | None = None, nrows: int = 1, ncols: int = 1,
                   **subplot_kw):
    """在期刊样式下创建固定物理尺寸的 figure。

    width: "single" | "onehalf" | "double" 或直接给 mm 数值。
    height_mm: 默认取宽度 * 0.75（单行）并随行数增加，不超过期刊最大高度。
    """
    spec = get_spec(journal)
    w = spec["widths"][width] if isinstance(width, str) else float(width)
    if height_mm is None:
        height_mm = min(w * (0.75 if ncols == 1 else 0.75 / ncols * 1.15) * nrows,
                        spec["max_height"])
    if height_mm > spec["max_height"]:
        warnings.warn(f"高度 {height_mm} mm 超过 {spec['name']} 最大 {spec['max_height']} mm")
    with mpl.rc_context(rc_params(spec)):
        fig, axes = plt.subplots(nrows, ncols, figsize=(w * MM, height_mm * MM), **subplot_kw)
        fig.journal_spec = spec
        yield fig, axes


def panel_labels(fig, axes, start: str = "a", x: float = -0.02, y: float = 1.0):
    """按期刊惯例加子图标号：(a) 或 粗体 a。坐标为轴坐标系，放在左上角外侧。"""
    spec = fig.journal_spec
    for i, ax in enumerate(np.ravel(axes)):
        ch = chr(ord(start) + i)
        if spec["label_style"] == "lower_bold":
            txt, weight = ch, "bold"
        else:
            txt, weight = f"({ch})", "normal"
        ax.text(x, y, txt, transform=ax.transAxes, ha="right", va="bottom",
                fontsize=spec["label_size"], fontweight=weight)


def check_figure(fig, verbose: bool = True) -> list[str]:
    """检查字号、线宽、标记尺寸是否低于期刊下限，返回问题列表。"""
    spec = fig.journal_spec
    issues = []
    fig.canvas.draw()
    for t in fig.findobj(mpl.text.Text):
        if t.get_text().strip() and t.get_visible() and t.get_fontsize() < spec["min_font"] - 1e-6:
            issues.append(f"字号 {t.get_fontsize():.1f} pt < {spec['min_font']} pt: {t.get_text()[:30]!r}")
    data_lines = [ln for ax in fig.axes for ln in ax.get_lines()]  # 不含刻度线
    for ln in data_lines:
        if not ln.get_visible() or not len(ln.get_xdata()):
            continue
        if ln.get_linestyle() not in ("None", "", " ") and ln.get_linewidth() < spec["min_line"]:
            issues.append(f"线宽 {ln.get_linewidth():.2f} pt < {spec['min_line']} pt: {ln.get_label()!r}")
        if ln.get_marker() not in (None, "None", "", " ") and ln.get_markersize() < 0.8 * PT_PER_MM:
            issues.append(f"标记 {ln.get_markersize():.1f} pt 偏小（建议 >= {PT_PER_MM:.1f} pt ≈ 1 mm）")
    w, h = fig.get_size_inches() / MM
    if h > spec["max_height"] + 0.5:
        issues.append(f"高度 {h:.0f} mm 超过最大 {spec['max_height']} mm")
    if verbose:
        head = f"[{spec['name']}] {w:.0f} × {h:.0f} mm"
        print(head + ("：未发现问题" if not issues else "：" + str(len(issues)) + " 项问题"))
        for s in dict.fromkeys(issues):
            print("  -", s)
    return list(dict.fromkeys(issues))


def save_figure(fig, path: str | Path, kind: str = "line",
                formats: tuple[str, ...] | None = None, dpi: int | None = None,
                preview: bool = True) -> list[Path]:
    """按期刊要求导出。

    kind="line"  -> PDF(矢量) + TIFF(line dpi)
    kind="combo" -> PDF + TIFF(combo dpi)
    kind="photo" -> TIFF(photo dpi)
    preview=True 额外存一张 300 dpi PNG 方便快速查看。
    """
    spec = fig.journal_spec
    if kind not in spec["dpi"]:
        raise ValueError("kind 只能是 'line' / 'combo' / 'photo'")
    if formats is None:
        formats = ("tiff",) if kind == "photo" else ("pdf", "tiff")
    dpi = dpi or spec["dpi"][kind]
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    out = []
    for fmt in formats:
        p = path.with_suffix("." + fmt)
        kw = {}
        if fmt in ("tiff", "tif"):
            kw["pil_kwargs"] = {"compression": "tiff_lzw"}
        fig.savefig(p, dpi=dpi, format=fmt, bbox_inches=None, **kw)
        out.append(p)
    if preview and "png" not in formats:
        p = path.with_name(path.name + "_preview.png")
        fig.savefig(p, dpi=300, bbox_inches=None)
        out.append(p)
    return out


def list_journals() -> None:
    for k, s in JOURNALS.items():
        flag = "" if s["verified"] else "  (未核实)"
        wd = s["widths"]
        print(f"{k:9s} {s['name']:24s} {wd['single']:>5} / {wd['double']:>5} mm  "
              f"{s['font']}, {s['font_size']} pt{flag}")
