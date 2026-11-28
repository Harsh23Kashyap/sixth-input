"""Standalone figures from saved statistics, with no new experiment or fitting."""

import hashlib
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
source = ROOT / "results/study.json"
result = json.loads(source.read_text())
out = ROOT / "website/figures"
out.mkdir(parents=True, exist_ok=True)
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 11,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.edgecolor": "#9da3a2",
        "svg.hashsalt": "sixth-input-v1",
        "savefig.facecolor": "#f5f4ee",
        "axes.facecolor": "#f5f4ee",
        "figure.facecolor": "#f5f4ee",
    }
)
methods = ["original", "uniform", "boundary", "exhaustive", "random", "cvc5"]
names = [
    "Five supplied inputs",
    "Three uniform inputs",
    "Literal / boundaries",
    "Model-aware enumeration",
    "Model-aware random",
    "cvc5 search",
]
values = [result["methods"][key]["stress_family_mean"] * 100 for key in methods]
fig, axes = plt.subplots(
    1,
    2,
    figsize=(11, 4.8),
    gridspec_kw={"width_ratios": [1.6, 1]},
    layout="constrained",
)
axes[0].barh(
    names[::-1], values[::-1], color=["#97393d"] + ["#8b9191"] * 5, height=0.48
)
for y, value in enumerate(values[::-1]):
    axes[0].text(value + 1.5, y, f"{value:.2f}%", va="center", fontsize=10)
axes[0].set_xlim(0, 116)
axes[0].set_xlabel("Equal-family stress catch rate (%)")
axes[0].tick_params(axis="y", length=0)
gain = result["primary"]["gain"] * 100
low, high = [v * 100 for v in result["primary"]["interval95"]]
axes[1].errorbar(
    [gain], [0], xerr=[[gain - low], [high - gain]], fmt="o", capsize=6, color="#97393d"
)
axes[1].axvline(0, color="#272a2c", linewidth=1)
axes[1].axvline(10, color="#777e7e", linestyle="--", linewidth=1)
axes[1].set_xlim(-1, 22)
axes[1].set_ylim(-1, 1)
axes[1].set_yticks([])
axes[1].set_xlabel("Difference vs strongest primary control (pp)")
axes[1].text(gain, 0.28, f"+{gain:.2f} pp", ha="center", color="#97393d", fontsize=14)
axes[1].text(10, -0.45, "Frozen target: +10 pp", ha="center", fontsize=10)
fig.suptitle(
    "Authored rare-input changes · 17 scalar programs / 12 grouped families",
    fontsize=14,
)
fig.supxlabel(
    "68 stress cases deliberately avoid the original five inputs. Paired family-bootstrap interval; not real-world LLM error rates.",
    fontsize=9,
)
for extension in ("svg", "png"):
    fig.savefig(
        out / f"primary-comparison.{extension}",
        dpi=170,
        metadata=(
            {"Creator": "Harsh Kashyap / saved study export", "Date": None}
            if extension == "svg"
            else {"Software": "Matplotlib saved-result export"}
        ),
    )
plt.close(fig)

matrix = (
    np.array([result["methods"][key]["stress_family_rates"] for key in methods]).T * 100
)
fig, ax = plt.subplots(figsize=(10, 6), layout="constrained")
ax.imshow(matrix, cmap="Greys", vmin=0, vmax=100, aspect="auto")
ax.set_xticks(
    range(6),
    ["Five inputs", "Uniform", "Boundaries", "Enumeration", "Random", "cvc5"],
    rotation=25,
    ha="right",
)
ax.set_yticks(range(12), result["family_order"])
ax.tick_params(length=0)
for (y, x), value in np.ndenumerate(matrix):
    ax.text(
        x,
        y,
        f"{value:.0f}%",
        ha="center",
        va="center",
        color="white" if value > 60 else "#272a2c",
        fontsize=10,
    )
ax.set_title("Stress catch rate by semantic family", pad=20)
fig.supxlabel(
    "Family weights stay equal; swap and triple variants do not become independent families.",
    fontsize=9,
)
fig.savefig(
    out / "family-rates.svg",
    metadata={"Creator": "Harsh Kashyap / saved study export", "Date": None},
)
plt.close(fig)
(out / "source.json").write_text(
    json.dumps(
        {
            "source": "results/study.json",
            "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
            "scientific_commit": "6ca82fc09467abca8aa7a6fccfe0334086787c3b",
            "matplotlib": matplotlib.__version__,
            "scope": "Saved-result figures; no new native execution or statistical refitting",
        },
        indent=2,
    )
    + "\n"
)
print("Exported primary SVG/PNG and family SVG from the saved study.")
