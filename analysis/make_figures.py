"""
Tahap 4 — grafik analisis dari mart SQLite.

Jalankan dari root:
    python -I analysis/make_figures.py

Output: docs/visuals/*.png
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch, Patch
from matplotlib.ticker import FuncFormatter

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "warehouse.db"
OUT = ROOT / "docs" / "visuals"
OUT.mkdir(parents=True, exist_ok=True)

# Palet tervalidasi (light surface) + chrome
BLUE = "#257de0"
ORANGE = "#f47230"
AQUA = "#00b894"
YELLOW = "#f2a600"
INK = "#191919"
MUTED = "#666666"
GRID = "#e7e7e7"
AXIS = "#c2c2c2"
SURFACE = "#ffffff"
GRAY = "#9c9c9c"
STATUS_RED = "#dc3c3d"
STATUS_GREEN = "#0aac23"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9,
    "axes.titlesize": 13,
    "axes.labelsize": 9,
    "axes.edgecolor": AXIS,
    "axes.labelcolor": INK,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "text.color": INK,
    "figure.facecolor": SURFACE,
    "axes.facecolor": SURFACE,
    "savefig.facecolor": SURFACE,
    "text.parse_math": False,
})

MONTH_ID = {"01": "Jan", "02": "Feb", "03": "Mar", "04": "Apr", "05": "Mei",
            "06": "Jun", "07": "Jul", "08": "Agt", "09": "Sep", "10": "Okt",
            "11": "Nov", "12": "Des"}
CAT_NAME = {
    "health_beauty": "Health & Beauty", "watches_gifts": "Watches & Gifts",
    "bed_bath_table": "Bed, Bath & Table", "sports_leisure": "Sports & Leisure",
    "computers_accessories": "Computers Accessories",
    "furniture_decor": "Furniture & Decor", "housewares": "Housewares",
    "cool_stuff": "Cool Stuff", "auto": "Auto", "garden_tools": "Garden Tools",
    "computers": "Computers", "baby": "Baby",
}


def idn(value: float, digits: int = 1) -> str:
    """Format angka gaya Indonesia: 1.234,5."""
    s = f"{value:,.{digits}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def rupiah(value: float) -> str:
    if abs(value) >= 1_000_000:
        return f"R${idn(value / 1_000_000, 1)} jt"
    if abs(value) >= 1_000:
        return f"R${idn(value / 1_000, 0)} rb"
    return f"R${idn(value, 0)}"


def pct(value: float, digits: int = 1) -> str:
    return f"{idn(value, digits)}%"


def header(fig, title: str, subtitle: str) -> None:
    fig.text(0.015, 0.985, title, ha="left", va="top", fontsize=15,
             fontweight="bold", color=INK)
    fig.text(0.015, 0.94, subtitle, ha="left", va="top", fontsize=9,
             color=MUTED)


def footer(fig, text: str) -> None:
    fig.text(0.015, 0.012, text, ha="left", va="bottom", fontsize=7, color=MUTED)


def finish(fig, name: str) -> None:
    fig.tight_layout(rect=(0, 0.035, 1, 0.90))
    fig.savefig(OUT / name, dpi=220, bbox_inches="tight", facecolor=SURFACE)
    plt.close(fig)


def style(ax, grid_axis: str = "y") -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(AXIS)
    ax.spines["bottom"].set_color(AXIS)
    ax.grid(axis=grid_axis, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0, labelsize=8)


def save_bar_labels(ax, values, labels, horizontal=True, pad=0.01, fontsize=8):
    vmax = max(values.max(), 1)
    for i, (v, lab) in enumerate(zip(values, labels)):
        if horizontal:
            ax.text(v + vmax * pad, i, lab, va="center", ha="left",
                    fontsize=fontsize, color=INK)
        else:
            ax.text(i, v + vmax * pad, lab, va="bottom", ha="center",
                    fontsize=fontsize, color=INK)


def load() -> dict:
    with sqlite3.connect(DB) as conn:
        q = lambda s: pd.read_sql_query(s, conn)
        return {
            "bulanan": q("SELECT * FROM mart_penjualan_bulanan ORDER BY tahun_bulan"),
            "kategori": q("SELECT * FROM mart_kategori_bulanan"),
            "wilayah": q("SELECT * FROM mart_wilayah ORDER BY pendapatan DESC"),
            "wilayah_kategori": q("SELECT * FROM mart_wilayah_kategori"),
            "produk": q("SELECT * FROM mart_produk ORDER BY pendapatan DESC"),
            "rfm": q("SELECT * FROM mart_rfm"),
            "kohort": q("SELECT * FROM mart_kohort"),
            "delay": q("SELECT * FROM mart_delay_review"),
            "seller": q("SELECT * FROM mart_seller ORDER BY pendapatan DESC"),
            "metode": q("SELECT * FROM mart_metode_bayar ORDER BY nilai DESC"),
            "cicilan": q("SELECT * FROM mart_cicilan"),
            "sla": q("SELECT * FROM mart_sla_wilayah"),
            "pesanan": q("""SELECT order_id, pelanggan_key, waktu_pesan_key
                            FROM fact_pesanan
                            WHERE status_key=1 AND waktu_pesan_key BETWEEN 20170101 AND 20180831"""),
            "pendapatan_order": q("""SELECT f.order_id, SUM(f.harga) AS rev
                                     FROM fact_penjualan f
                                     JOIN dim_status s ON f.status_key=s.status_key
                                     WHERE s.is_delivered=1
                                       AND f.waktu_key BETWEEN 20170101 AND 20180831
                                     GROUP BY f.order_id"""),
        }


# ---------- 1. tren bulanan ----------
def fig_tren(d: dict) -> None:
    b = d["bulanan"]
    x = np.arange(len(b))
    labels = [f"{MONTH_ID[m.split('-')[1]]} '{m[2:4]}" for m in b.tahun_bulan]
    fig, axes = plt.subplots(2, 1, figsize=(10, 6.6), sharex=True,
                             gridspec_kw={"height_ratios": [1.45, 1]})
    rev = b.pendapatan.values / 1000
    orders = b.pesanan.values
    for ax, y, color, label in [
        (axes[0], rev, BLUE, "Pendapatan (R$ ribu)"),
        (axes[1], orders, ORANGE, "Jumlah pesanan"),
    ]:
        ax.plot(x, y, color=color, linewidth=2, marker="o", markersize=4,
                markerfacecolor=SURFACE, markeredgewidth=2)
        ax.fill_between(x, y, color=color, alpha=0.10)
        ax.set_ylabel(label)
        style(ax, "y")
    peak = int(np.argmax(rev))
    axes[0].annotate(f"Nov 2017\n{rupiah(rev[peak] * 1000)}", (peak, rev[peak]),
                     xytext=(-10, 18), textcoords="offset points", fontsize=8,
                     color=INK, ha="center")
    axes[0].annotate(f"Agt 2018\n{rupiah(rev[-1] * 1000)}", (x[-1], rev[-1]),
                     xytext=(-8, 14), textcoords="offset points", fontsize=8,
                     color=MUTED, ha="right")
    op = int(np.argmax(orders))
    axes[1].annotate(f"{idn(orders[op], 0)} pesanan", (op, orders[op]),
                     xytext=(0, 10), textcoords="offset points", fontsize=8,
                     color=INK, ha="center")
    axes[1].set_xticks(x[::2])
    axes[1].set_xticklabels(labels[::2])
    axes[1].set_xlabel("Bulan pembelian")
    header(fig, "Pendapatan dan pesanan tumbuh kuat, lalu melambat pada Jun–Agt 2018",
           "Dua panel dengan skala masing-masing; puncak musiman Nov 2017 (Black Friday).")
    footer(fig, "Sumber: mart_penjualan_bulanan | Basis: pesanan delivered, bulan pembelian.")
    finish(fig, "01_tren_bulanan.png")


# ---------- 2. kategori ----------
def fig_kategori(d: dict) -> None:
    g = (d["kategori"].groupby("kategori_en", as_index=False)
         .agg(pendapatan=("pendapatan", "sum"))
         .sort_values("pendapatan", ascending=False).head(10))
    total = d["kategori"].pendapatan.sum()
    labels = [CAT_NAME.get(k, k.replace("_", " ").title()) for k in g.kategori_en]
    vals = g.pendapatan.values
    fig, ax = plt.subplots(figsize=(9.5, 6))
    bars = ax.barh(np.arange(len(g)), vals, color=BLUE, height=0.64)
    ax.set_yticks(np.arange(len(g)))
    ax.set_yticklabels(labels)
    ax.invert_yaxis()
    ax.set_xlabel("Pendapatan (R$ juta)")
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: idn(v / 1e6, 1)))
    style(ax, "x")
    ax.set_xlim(0, vals.max() * 1.30)
    for i, v in enumerate(vals):
        ax.text(v + vals.max() * 0.012, i, f"{rupiah(v)}  ({pct(v / total * 100)})",
                va="center", fontsize=8, color=INK)
    header(fig, "Lima kategori menyumbang 40% pendapatan; Health & Beauty teratas",
           "10 kategori teratas = 62,5% pendapatan; sisanya tail panjang 62 kategori.")
    footer(fig, "Sumber: mart_kategori_bulanan | Basis: delivered, Jan 2017–Agt 2018.")
    finish(fig, "02_kategori.png")


# ---------- 3. wilayah ----------
def fig_wilayah(d: dict) -> None:
    g = d["wilayah"].head(10)
    labels = [f"{r.negara_bagian_pelanggan} ({r.region_pelanggan})"
              for r in g.itertuples()]
    vals = g.pendapatan.values
    fig, ax = plt.subplots(figsize=(9.5, 6))
    ax.barh(np.arange(len(g)), vals, color=BLUE, height=0.64)
    ax.set_yticks(np.arange(len(g)))
    ax.set_yticklabels(labels)
    ax.invert_yaxis()
    ax.set_xlabel("Pendapatan (R$ juta)")
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: idn(v / 1e6, 1)))
    style(ax, "x")
    ax.set_xlim(0, vals.max() * 1.30)
    for i, (v, s) in enumerate(zip(vals, g.pangsa_pct.values)):
        ax.text(v + vals.max() * 0.012, i, f"{rupiah(v)}  ({pct(s)})",
                va="center", fontsize=8, color=INK)
    header(fig, "SP, RJ, dan MG menyumbang 63% pendapatan",
           "SP 38,4% dengan AOV R$125 — lebih rendah dari RJ R$142 dan MG R$137.")
    footer(fig, "Sumber: mart_wilayah | 10 negara bagian teratas; delivered.")
    finish(fig, "03_wilayah.png")


# ---------- 4. RFM ----------
def fig_rfm(d: dict) -> None:
    seg = (d["rfm"].groupby("segmen", as_index=False)
           .agg(n=("pelanggan_key", "size"), rev=("monetary", "sum")))
    seg["share_n"] = seg.n / seg.n.sum() * 100
    seg["share_rev"] = seg.rev / seg.rev.sum() * 100
    seg = seg.sort_values("n", ascending=True)
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 5.4), sharey=True)
    y = np.arange(len(seg))
    axes[0].barh(y, seg.share_n, color=BLUE, height=0.64)
    axes[0].set_xlabel("Pangsa pelanggan (%)")
    axes[1].barh(y, seg.share_rev, color=ORANGE, height=0.64)
    axes[1].set_xlabel("Pangsa pendapatan (%)")
    for ax in axes:
        style(ax, "x")
        ax.set_yticks(y)
        ax.set_yticklabels(seg.segmen)
        ax.set_xlim(0, max(seg.share_n.max(), seg.share_rev.max()) * 1.30)
    for i, v in enumerate(seg.share_n):
        axes[0].text(v + 0.7, i, pct(v), va="center", fontsize=8, color=INK)
    for i, v in enumerate(seg.share_rev):
        axes[1].text(v + 0.7, i, pct(v), va="center", fontsize=8, color=INK)
    header(fig, "Segmen bernilai tinggi sangat kecil; 62% pelanggan one-time/hibernating",
           "Champions + Loyal = 1,9% pelanggan dan 3,6% pendapatan; Hibernating justru 34% pendapatan.")
    footer(fig, "Sumber: mart_rfm | Snapshot 31 Agt 2018; F = jumlah pesanan; R = hari sejak pembelian terakhir.")
    finish(fig, "04_rfm.png")


# ---------- 5. kohort ----------
def fig_kohort(d: dict) -> None:
    k = d["kohort"]
    k = k[k.bulan_kohort.str.startswith("2017") & k.bulan_ke.between(1, 12)]
    p = k.pivot(index="bulan_kohort", columns="bulan_ke", values="retensi_pct")
    cmap = LinearSegmentedColormap.from_list(
        "blue_seq", ["#cce3fd", "#84b9f3", "#338ced", "#1757ac", "#0e3d7e"])
    vmax = max(1.5, float(p.values.max()))
    fig, ax = plt.subplots(figsize=(10.5, 6.2))
    im = ax.imshow(p.values, aspect="auto", cmap=cmap, vmin=0, vmax=vmax)
    ax.set_xticks(np.arange(len(p.columns)))
    ax.set_xticklabels([f"M+{int(c)}" for c in p.columns])
    ax.set_yticks(np.arange(len(p.index)))
    ax.set_yticklabels([f"{MONTH_ID[m.split('-')[1]]} {m[:4]}" for m in p.index])
    ax.set_xlabel("Bulan setelah pembelian pertama")
    ax.set_ylabel("Kohort pembelian pertama")
    for i in range(p.shape[0]):
        for j in range(p.shape[1]):
            val = p.values[i, j]
            ax.text(j, i, idn(val, 1), ha="center", va="center", fontsize=7,
                    color="white" if val > vmax * 0.55 else INK)
    cb = fig.colorbar(im, ax=ax, shrink=0.82, pad=0.02)
    cb.set_label("Retensi (%)")
    cb.ax.tick_params(labelsize=7)
    header(fig, "Retensi kohort nyaris nol setelah bulan pertama (<1%)",
           "M+0 = 100% tidak ditampilkan; kohort 2017, observasi s.d. Agt 2018.")
    footer(fig, "Sumber: mart_kohort | Pelanggan dihitung jika ada pesanan delivered pada bulan tersebut.")
    finish(fig, "05_kohort.png")


# ---------- 6. keterlambatan vs ulasan ----------
def fig_delay(d: dict) -> None:
    g = d["delay"].copy()
    colors = [GRAY, GRAY, ORANGE, ORANGE, ORANGE, ORANGE]
    x = np.arange(len(g))
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.9))
    axes[0].bar(x, g.rata_skor, color=colors, width=0.62)
    axes[0].set_ylim(1, 5)
    axes[0].set_ylabel("Rata-rata skor ulasan")
    axes[0].set_yticks([1, 2, 3, 4, 5])
    axes[0].set_xticks(x)
    axes[0].set_xticklabels([f"{b}\nn={idn(n, 0)}" for b, n in
                             zip(g.bucket_keterlambatan, g.pesanan)], fontsize=7.3)
    axes[1].bar(x, g.pct_ulasan_rendah, color=colors, width=0.62)
    axes[1].set_ylim(0, 100)
    axes[1].set_ylabel("Ulasan rendah ≤2 (%)")
    axes[1].set_xticks(x)
    axes[1].set_xticklabels([f"{b}\nn={idn(n, 0)}" for b, n in
                             zip(g.bucket_keterlambatan, g.pesanan)], fontsize=7.3)
    for ax in axes:
        style(ax, "y")
    for i, v in enumerate(g.rata_skor):
        axes[0].text(i, v + 0.10, idn(v, 2), ha="center", va="bottom", fontsize=8, color=INK)
    for i, v in enumerate(g.pct_ulasan_rendah):
        axes[1].text(i, v + 2.5, pct(v), ha="center", va="bottom", fontsize=8, color=INK)
    legend = [Patch(fc=GRAY, ec=GRAY, label="Tepat waktu / lebih cepat"),
              Patch(fc=ORANGE, ec=ORANGE, label="Terlambat")]
    axes[0].legend(handles=legend, frameon=False, loc="upper right", fontsize=8)
    header(fig, "Keterlambatan 4–7 hari menurunkan skor ulasan dari 4,3 ke 2,1",
           "Semakin lama terlambat, semakin banyak ulasan ≤2; sampel tiap bucket ditampilkan.")
    footer(fig, "Sumber: mart_delay_review | Hanya pesanan dengan tanggal tiba dan skor ulasan.")
    finish(fig, "06_keterlambatan_ulasan.png")


# ---------- 7. seller ----------
def fig_seller(d: dict) -> None:
    g = d["seller"].head(10).copy()
    g["label"] = g.seller_id.str[:8]
    colors = [ORANGE if f == 1 else BLUE for f in g.flag_pembinaan]
    fig, ax = plt.subplots(figsize=(10, 5.8))
    y = np.arange(len(g))
    ax.barh(y, g.pendapatan, color=colors, height=0.64)
    ax.set_yticks(y)
    ax.set_yticklabels([f"Seller #{s}" for s in g.label])
    ax.invert_yaxis()
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: idn(v / 1e3, 0)))
    ax.set_xlabel("Pendapatan (R$ ribu)")
    style(ax, "x")
    ax.set_xlim(0, g.pendapatan.max() * 1.25)
    for i, r in enumerate(g.itertuples()):
        ax.text(r.pendapatan + g.pendapatan.max() * 0.012, i,
                f"{rupiah(r.pendapatan)} · OT {pct(r.on_time_pct)} · ★{idn(r.rata_skor_ulasan, 2)}",
                va="center", fontsize=7.6, color=INK)
    legend = [Patch(fc=BLUE, ec=BLUE, label="Sehat"),
              Patch(fc=ORANGE, ec=ORANGE, label="Perlu pembinaan")]
    ax.legend(handles=legend, frameon=False, loc="lower right", fontsize=8)
    header(fig, "10 seller teratas menyumbang 13,3% pendapatan; tiga di antaranya perlu pembinaan",
           "233 dari 2.945 seller (7,9%) berflag: ≥30 pesanan dan on-time <90%, ulasan <4,0, atau pembatalan >2%.")
    footer(fig, "Sumber: mart_seller | ID seller dipendekkan 8 karakter; delivered, Jan 2017–Agt 2018.")
    finish(fig, "07_seller.png")


# ---------- 8. pembayaran ----------
def fig_pembayaran(d: dict) -> None:
    m = d["metode"]
    c = d["cicilan"]
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.8))
    y1 = np.arange(len(m))
    axes[0].barh(y1, m.pangsa_pct, color=BLUE, height=0.60)
    axes[0].set_yticks(y1)
    axes[0].set_yticklabels(m.payment_type.str.replace("_", " ").str.title())
    axes[0].invert_yaxis()
    axes[0].set_xlabel("Pangsa nilai bayar (%)")
    axes[0].set_xlim(0, 100)
    for i, v in enumerate(m.pangsa_pct):
        axes[0].text(v + 1.5, i, pct(v), va="center", fontsize=8, color=INK)
    y2 = np.arange(len(c))
    axes[1].barh(y2, c.pangsa_pesanan_pct, color=BLUE, height=0.60)
    axes[1].set_yticks(y2)
    axes[1].set_yticklabels(c.installment_bucket)
    axes[1].invert_yaxis()
    axes[1].set_xlabel("Pangsa pesanan (%)")
    axes[1].set_xlim(0, 100)
    for i, r in enumerate(c.itertuples()):
        axes[1].text(r.pangsa_pesanan_pct + 1.5, i,
                     f"{pct(r.pangsa_pesanan_pct)} · AOV {rupiah(r.aov)}",
                     va="center", fontsize=7.6, color=INK)
    for ax in axes:
        style(ax, "x")
    header(fig, "Credit card mendominasi 78% nilai; separuh pesanan memakai cicilan",
           "Cicilan 7–12x punya AOV R$333 — 2,8x AOV transaksi 1x (R$120).")
    footer(fig, "Sumber: mart_metode_bayar, mart_cicilan | Pesanan delivered, Jan 2017–Agt 2018.")
    finish(fig, "08_pembayaran.png")


# ---------- 9. target ----------
def fig_target(d: dict) -> None:
    g = d["bulanan"][d["bulanan"].tahun_bulan >= "2018-01"].copy()
    y = np.arange(len(g))
    colors = [ORANGE if a < 100 else BLUE for a in g.pencapaian_pct]
    fig, ax = plt.subplots(figsize=(10, 5.2))
    ax.barh(y, g.pendapatan, color=colors, height=0.55)
    for i, r in enumerate(g.itertuples()):
        ax.plot([r.target, r.target], [i - 0.34, i + 0.34], color=INK, linewidth=1.8,
                solid_capstyle="butt")
        ax.text(max(r.pendapatan, r.target) + g.target.max() * 0.02, i,
                pct(r.pencapaian_pct), va="center", fontsize=8.5, color=INK)
    ax.set_yticks(y)
    ax.set_yticklabels([f"{MONTH_ID[m.split('-')[1]]} {m[:4]}" for m in g.tahun_bulan])
    ax.invert_yaxis()
    ax.set_xlabel("Pendapatan (R$ juta)")
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: idn(v / 1e6, 1)))
    style(ax, "x")
    ax.set_xlim(0, max(g.pendapatan.max(), g.target.max()) * 1.18)
    legend = [Patch(fc=BLUE, ec=BLUE, label="≥ target"),
              Patch(fc=ORANGE, ec=ORANGE, label="< target"),
              Line2D([0], [0], color=INK, lw=1.8, label="target")]
    ax.legend(handles=legend, frameon=False, loc="lower right", fontsize=8)
    header(fig, "5 dari 8 bulan 2018 di bawah target; rata-rata pencapaian 97%",
           "Target simulasi = 1,05 × rata-rata realisasi 3 bulan sebelumnya; label = pencapaian.")
    footer(fig, "Sumber: mart_penjualan_bulanan + target_penjualan | Target bersifat simulasi akademik.")
    finish(fig, "09_target.png")


# ---------- 10. produk ----------
def fig_produk(d: dict) -> None:
    g = d["produk"].head(10).copy()
    g["label"] = g.product_id.str[:8]
    vals = g.pendapatan.values
    fig, ax = plt.subplots(figsize=(9.8, 5.6))
    y = np.arange(len(g))
    ax.barh(y, vals, color=BLUE, height=0.62)
    ax.set_yticks(y)
    ax.set_yticklabels([f"#{s} · {CAT_NAME.get(c, c)}" for s, c in
                        zip(g.label, g.kategori_en)], fontsize=7.8)
    ax.invert_yaxis()
    ax.set_xlabel("Pendapatan (R$ ribu)")
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: idn(v / 1e3, 0)))
    style(ax, "x")
    ax.set_xlim(0, vals.max() * 1.28)
    for i, v in enumerate(vals):
        ax.text(v + vals.max() * 0.012, i, rupiah(v), va="center", fontsize=8, color=INK)
    header(fig, "10 produk teratas hanya 3,4% pendapatan — penjualan sangat long tail",
           "32.081 produk terjual; keputusan kurasi sebaiknya di level kategori, bukan per produk.")
    footer(fig, "Sumber: mart_produk | Nama produk tidak tersedia di dataset; ID dipendekkan.")
    finish(fig, "10_produk.png")


# ---------- 11. wilayah x kategori ----------
def fig_wilayah_kategori(d: dict) -> None:
    top_states = d["wilayah"].head(8).negara_bagian_pelanggan.tolist()
    top_cats = (d["kategori"].groupby("kategori_en").pendapatan.sum()
                .sort_values(ascending=False).head(8).index.tolist())
    p = d["wilayah_kategori"].pivot_table(
        index="negara_bagian_pelanggan", columns="kategori_en",
        values="pendapatan", aggfunc="sum", fill_value=0)
    p = p.reindex(index=top_states, columns=top_cats).fillna(0)
    share = p.div(p.sum(axis=1), axis=0) * 100
    cmap = LinearSegmentedColormap.from_list(
        "blue_seq2", ["#cce3fd", "#84b9f3", "#338ced", "#1757ac", "#0e3d7e"])
    fig, ax = plt.subplots(figsize=(11.5, 5.8))
    im = ax.imshow(share.values, aspect="auto", cmap=cmap, vmin=0,
                   vmax=max(20, float(share.values.max())))
    ax.set_xticks(np.arange(len(top_cats)))
    ax.set_xticklabels([CAT_NAME.get(c, c) for c in top_cats], rotation=28,
                       ha="right", fontsize=7.8)
    ax.set_yticks(np.arange(len(top_states)))
    ax.set_yticklabels(top_states)
    for i in range(share.shape[0]):
        for j in range(share.shape[1]):
            v = share.values[i, j]
            ax.text(j, i, pct(v, 0) if v >= 0.5 else "", ha="center",
                    va="center", fontsize=7.2,
                    color="white" if v > 10 else INK)
    cb = fig.colorbar(im, ax=ax, shrink=0.82, pad=0.02)
    cb.set_label("Pangsa kategori dalam pendapatan state (%)")
    cb.ax.tick_params(labelsize=7)
    header(fig, "Bauran kategori berbeda antarwilayah",
           "SP kuat di Bed, Bath & Table; RJ di Watches & Gifts; MG di Health & Beauty.")
    footer(fig, "Sumber: mart_wilayah_kategori | 8 state dan 8 kategori teratas; baris = 100%.")
    finish(fig, "11_wilayah_kategori.png")


# ---------- 12. SLA wilayah ----------
def fig_sla(d: dict) -> None:
    g = d["sla"][d["sla"].pesanan >= 300].sort_values("on_time_pct").head(12)
    colors = [ORANGE if v < 90 else BLUE for v in g.on_time_pct]
    fig, ax = plt.subplots(figsize=(9.8, 6.4))
    y = np.arange(len(g))
    ax.barh(y, g.on_time_pct, color=colors, height=0.62)
    ax.set_yticks(y)
    ax.set_yticklabels([f"{r.negara_bagian_pelanggan} (n={idn(r.pesanan, 0)})"
                        for r in g.itertuples()], fontsize=8)
    ax.invert_yaxis()
    ax.set_xlabel("On-time rate (%)")
    ax.set_xlim(0, 112)
    style(ax, "x")
    ax.axvline(95, color=INK, linewidth=1)
    ax.text(95.5, 0.15, "target 95%", fontsize=7.5, color=INK, va="top")
    for i, r in enumerate(g.itertuples()):
        color = "white" if r.on_time_pct >= 90 else INK
        ax.text(r.on_time_pct - 1.5, i,
                f"{pct(r.on_time_pct)} · {idn(r.rata_hari_terlambat, 1)} hari",
                va="center", ha="right", fontsize=7.4, color=color)
    legend = [Patch(fc=ORANGE, ec=ORANGE, label="< 90%"),
              Patch(fc=BLUE, ec=BLUE, label="≥ 90%")]
    ax.legend(handles=legend, frameon=False, loc="lower right", fontsize=8)
    header(fig, "10 wilayah di bawah 90% on-time; AL terburuk (78,6%)",
           "12 state dengan ≥300 pesanan; label = on-time · rata-rata hari terlambat.")
    footer(fig, "Sumber: mart_sla_wilayah | Hanya pesanan dengan tanggal tiba; tanggal kalender.")
    finish(fig, "12_sla_wilayah.png")


# ---------- 13. baru vs berulang (stat tiles) ----------
def fig_baru_berulang(d: dict) -> None:
    orders = pd.read_csv(
        ROOT / "datasets" / "olist_orders_dataset.csv",
        usecols=["order_id", "customer_id", "order_status", "order_purchase_timestamp"],
        parse_dates=["order_purchase_timestamp"])
    customers = pd.read_csv(
        ROOT / "datasets" / "olist_customers_dataset.csv",
        usecols=["customer_id", "customer_unique_id"])
    o = orders[(orders.order_status.eq("delivered")) &
               (orders.order_purchase_timestamp >= "2017-01-01") &
               (orders.order_purchase_timestamp < "2018-09-01")]
    o = o.merge(customers, on="customer_id", how="left")
    first = o.groupby("customer_unique_id").order_purchase_timestamp.min()
    o["first_ts"] = o.customer_unique_id.map(first)
    o["returning"] = o.order_purchase_timestamp > o.first_ts
    o = o.merge(d["pendapatan_order"], on="order_id", how="left")
    g = o.groupby("returning").agg(
        orders=("order_id", "nunique"), rev=("rev", "sum")).reset_index()
    g["aov"] = g.rev / g.orders
    g = g.set_index("returning")
    new_orders = g.loc[False, "orders"] / g.orders.sum() * 100
    ret_orders = g.loc[True, "orders"] / g.orders.sum() * 100
    new_rev = g.loc[False, "rev"] / g.rev.sum() * 100
    ret_rev = g.loc[True, "rev"] / g.rev.sum() * 100
    new_aov = g.loc[False, "aov"]
    ret_aov = g.loc[True, "aov"]

    fig, ax = plt.subplots(figsize=(10.5, 4.8))
    ax.axis("off")
    tiles = [
        ("Pesanan baru", pct(new_orders), f"AOV {rupiah(new_aov)}", BLUE),
        ("Pendapatan baru", pct(new_rev), "dari pelanggan baru", BLUE),
        ("Pesanan berulang", pct(ret_orders), f"AOV {rupiah(ret_aov)}", ORANGE),
        ("Pendapatan berulang", pct(ret_rev), "dari pelanggan berulang", ORANGE),
    ]
    for i, (label, value, sub, color) in enumerate(tiles):
        x = 0.04 + (i % 2) * 0.48
        y = 0.53 - (i // 2) * 0.44
        box = FancyBboxPatch((x, y), 0.43, 0.32, boxstyle="round,pad=0.012,rounding_size=0.02",
                             transform=ax.transAxes, fc="#f7f9fc", ec=GRID, lw=1)
        ax.add_patch(box)
        ax.text(x + 0.03, y + 0.24, label, transform=ax.transAxes,
                fontsize=9.5, color=MUTED, va="top")
        ax.text(x + 0.03, y + 0.12, value, transform=ax.transAxes,
                fontsize=24, fontweight="bold", color=color, va="center")
        ax.text(x + 0.03, y + 0.035, sub, transform=ax.transAxes,
                fontsize=8, color=MUTED, va="bottom")
    header(fig, "Pelanggan berulang hanya 3% pesanan dan 2,7% pendapatan",
           "AOV pelanggan berulang R$125, lebih rendah dari pelanggan baru R$137.")
    footer(fig, "Sumber: fact_pesanan + fact_penjualan | Berulang = pesanan setelah pembelian pertama; delivered.")
    finish(fig, "13_baru_berulang.png")


def main() -> None:
    d = load()
    fig_tren(d)
    fig_kategori(d)
    fig_wilayah(d)
    fig_rfm(d)
    fig_kohort(d)
    fig_delay(d)
    fig_seller(d)
    fig_pembayaran(d)
    fig_target(d)
    fig_produk(d)
    fig_wilayah_kategori(d)
    fig_sla(d)
    fig_baru_berulang(d)
    for f in sorted(OUT.glob("*.png")):
        print(f.name)


if __name__ == "__main__":
    main()
