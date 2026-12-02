"""用合成数据（仅作演示，不是实验结果）把同一张双面板图按各期刊样式各画一遍。

运行：
    ~/miniforge3/envs/ceramics/bin/python demo_journal_figures.py
输出：Examples/<journal>_demo.{pdf,tiff} 和 _preview.png
"""
import warnings
from pathlib import Path

import numpy as np
from matplotlib.ticker import MultipleLocator

from journal_style import (JOURNALS, journal_figure, save_figure, panel_labels,
                           check_figure, list_journals, MARKERS)

OUT = Path(__file__).resolve().parent / "Examples"
rng = np.random.default_rng(0)

# 合成 XRD：三条堆叠谱
tt = np.linspace(20, 45, 2500)
def peaks(centers, amps, w=0.12):
    return sum(a * np.exp(-((tt - c) / w) ** 2) for c, a in zip(centers, amps))
patterns = {
    "Raw powder": peaks([20.6, 22.9, 26.5, 31.0, 34.6, 35.3], [.5, .3, .4, 1, .9, .6]),
    "CSP 300 °C": peaks([20.6, 23.4, 27.0, 31.0, 33.6, 36.0], [.3, .4, .7, .8, 1, .7]),
    "CSP + 1700 °C": peaks([23.4, 27.0, 33.6, 36.0], [.5, 1, .9, .8]),
}
# 合成致密化数据
T = np.array([200, 250, 300, 350, 400])
dens = {"10 wt% additive": (np.array([62, 68, 75, 80, 83]), np.array([1.5, 1.2, 1.4, 1.0, 1.1])),
        "20 wt% additive": (np.array([65, 72, 80, 86, 89]), np.array([1.3, 1.5, 1.1, 0.9, 1.0]))}


def draw(journal):
    with journal_figure(journal, width="double", height_mm=60, ncols=2) as (fig, (ax1, ax2)):
        for i, (lab, y) in enumerate(patterns.items()):
            y = y + 0.01 * rng.standard_normal(tt.size)
            line, = ax1.plot(tt, y + 1.2 * i, lw=0.8)
            # 堆叠谱用直接标注代替图例，避免压住衍射峰
            ax1.text(44.6, 1.2 * i + 0.12, lab, ha="right", va="bottom", color=line.get_color())
        ax1.set_xlabel(r"2$\theta$ (°)")
        ax1.set_ylabel("Intensity (a.u.)")
        ax1.set_yticks([])
        ax1.set_xlim(20, 45)
        ax1.set_ylim(-0.1, 3.6)
        ax1.xaxis.set_major_locator(MultipleLocator(5))

        for i, (lab, (m, e)) in enumerate(dens.items()):
            ax2.errorbar(T, m, yerr=e, marker=MARKERS[i], mfc="white", label=lab)
        ax2.set_xlabel("Sintering temperature (°C)")
        ax2.set_ylabel("Relative density (%)")
        ax2.legend(loc="lower right")

        panel_labels(fig, (ax1, ax2))
        check_figure(fig)
        return save_figure(fig, OUT / f"{journal}_demo", kind="line")


if __name__ == "__main__":
    list_journals()
    warnings.simplefilter("ignore", UserWarning)  # 演示时不重复提示“未核实”
    for j in JOURNALS:
        files = draw(j)
        print("   ->", ", ".join(p.name for p in files))
