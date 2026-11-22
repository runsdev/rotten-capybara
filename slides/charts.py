"""Charts for the slide deck. Every number is typed from the executed notebook
(caravan/notebooks/indonesia_flood_whatif_id_executed.ipynb); see caravan/FAQ.md for the same figures.
Run from slides/:  ../caravan/.venv/Scripts/python.exe charts.py   -> assets/*.png
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams.update({"font.family": "Calibri", "font.size": 15, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#737B80", "xtick.color": "#101417", "ytick.color": "#101417", "savefig.dpi": 200})
MODEL, SUM, CAL, LIGHT, INK, MUTED = "#2A78D6", "#8A63D2", "#898781", "#9EC5F4", "#101417", "#737B80"
num = lambda v: f"{v:.3f}".replace(".", ",")
TESTS = ["Satelit\n2002–2016", "Berita\n2002–2016", "Berita\n2017–2026"]


def bars(name, groups, series, title_axis="ROC AUC dalam unit (0,5 = tebakan acak)", width=6.8):
    fig, ax = plt.subplots(figsize=(width, 4.3))
    n = len(series)
    w = 0.8 / n
    for k, (label, color, values) in enumerate(series):
        x = [g + (k - (n - 1) / 2) * w for g in range(len(groups))]
        ax.bar(x, [v - 0.5 for v in values], w * 0.92, bottom=0.5, color=color, label=label)
        for xi, v in zip(x, values):
            ax.text(xi, v + 0.006, num(v), ha="center", va="bottom", fontsize=13.5, color=INK)
    ax.set_xticks(range(len(groups)), groups)
    ax.set_ylim(0.5, 0.88)
    ax.set_yticks([0.5, 0.6, 0.7, 0.8], ["0,5", "0,6", "0,7", "0,8"])
    ax.set_ylabel(title_axis, color=MUTED, fontsize=13.5)
    ax.tick_params(length=0)
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, 1.16), ncol=n, fontsize=14, handlelength=1.2, columnspacing=1.6)
    fig.tight_layout()
    fig.savefig(f"assets/{name}.png")
    plt.close(fig)


# Uji 1: six scores with their 95% intervals (the notebook's Section 5 table)
rows = [("model", 0.787, 0.739, 0.831, MODEL), ("jumlah tiga sinyal", 0.784, 0.736, 0.830, SUM), ("hanya hujan 30 hari", 0.767, 0.717, 0.815, MUTED),
        ("hanya kelembapan tanah", 0.764, 0.712, 0.814, MUTED), ("hanya hujan 7 hari", 0.759, 0.712, 0.807, MUTED), ("hanya kalender", 0.757, 0.702, 0.809, CAL)]
fig, ax = plt.subplots(figsize=(6.8, 4.3))
for y, (label, v, lo, hi, color) in enumerate(reversed(rows)):
    ax.plot([lo, hi], [y, y], color=color, lw=3, solid_capstyle="round")
    ax.plot(v, y, "o", color=color, ms=11)
    ax.text(hi + 0.008, y, num(v), va="center", fontsize=14, color=INK)
ax.set_yticks(range(len(rows)), [r[0] for r in reversed(rows)])
ax.set_xlim(0.5, 0.9)
ax.set_xticks([0.5, 0.6, 0.7, 0.8], ["0,5\ntebakan acak", "0,6", "0,7", "0,8"])
ax.set_xlabel("ROC AUC dalam unit, dengan selang kepercayaan 95%", color=MUTED, fontsize=13.5)
ax.tick_params(length=0)
ax.spines["left"].set_visible(False)
fig.tight_layout()
fig.savefig("assets/uji-satelit.png")
plt.close(fig)

bars("model-vs-kalender", TESTS, [("hanya kalender", CAL, [0.757, 0.656, 0.663]), ("model", MODEL, [0.787, 0.781, 0.765])])
bars("musim", TESTS, [("model, semua hari", MODEL, [0.787, 0.781, 0.765]), ("model, dalam bulan kalender yang sama", LIGHT, [0.669, 0.731, 0.708])])
bars("model-vs-jumlah", ["Dunia\n(validasi silang)", "Indonesia\nsatelit", "Indonesia\nberita\n2002–2016", "Indonesia\nberita\n2017–2026"],
     [("jumlah tiga sinyal, tanpa pelatihan", SUM, [0.747, 0.784, 0.780, 0.765]), ("model terlatih", MODEL, [0.815, 0.787, 0.781, 0.765])],
     title_axis="ROC AUC (0,5 = tebakan acak)", width=7.4)
print("charts written")
