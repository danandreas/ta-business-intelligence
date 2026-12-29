"""Membuat diagram star schema untuk laporan Tahap 2."""
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Patch

OUT = Path(__file__).resolve().parents[1] / "docs" / "02_star_schema.png"

FACT_MAIN = dict(fc="#FEF3C7", ec="#B45309", lw=2.0)
FACT_SUP = dict(fc="#FFEDD5", ec="#C2410C", lw=1.6)
DIM = dict(fc="#DBEAFE", ec="#2563EB", lw=1.4)
TEXT = "#1E293B"
ARROW = "#64748B"

fig, ax = plt.subplots(figsize=(16, 10))
ax.set_xlim(0, 16)
ax.set_ylim(0, 10)
ax.axis("off")
fig.patch.set_facecolor("white")

boxes = {
    "DIM_WAKTU": (0.4, 7.35, 3.0, 1.55, DIM,
                  "DIM_WAKTU", "tanggal · bulan · tahun", "is_akhir_pekan · is_libur"),
    "DIM_PELANGGAN": (0.4, 5.25, 3.0, 1.55, DIM,
                      "DIM_PELANGGAN", "customer_unique_id", "kota · negara_bagian · region"),
    "DIM_LOKASI": (0.4, 3.15, 3.0, 1.55, DIM,
                   "DIM_LOKASI", "kode_pos · kota · region", "lat · lng (agregasi zip)"),
    "DIM_STATUS": (0.4, 1.05, 3.0, 1.35, DIM,
                   "DIM_STATUS", "order_status", "kelompok_status"),

    "FACT_PENJUALAN": (5.85, 6.55, 4.15, 1.95, FACT_MAIN,
                       "FACT_PENJUALAN", "grain: 1 item pesanan",
                       "harga · ongkir · nilai_total"),
    "FACT_PESANAN": (5.85, 3.85, 4.15, 1.95, FACT_SUP,
                     "FACT_PESANAN", "grain: 1 pesanan",
                     "hari_pengiriman · is_terlambat", "skor_ulasan_rata · total_bayar"),
    "FACT_PEMBAYARAN": (5.85, 1.35, 4.15, 1.55, FACT_SUP,
                        "FACT_PEMBAYARAN", "grain: payment_sequential",
                        "nilai_bayar · cicilan"),

    "DIM_PRODUK": (12.1, 7.6, 3.3, 1.5, DIM,
                   "DIM_PRODUK", "product_id · kategori_en", "berat · dimensi"),
    "DIM_SELLER": (12.1, 5.7, 3.3, 1.5, DIM,
                   "DIM_SELLER", "seller_id · kota", "negara_bagian · region"),
    "DIM_PEMBAYARAN": (12.1, 3.8, 3.3, 1.5, DIM,
                       "DIM_PEMBAYARAN", "payment_type", "installment_bucket"),
    "FACT_ULASAN": (12.1, 1.35, 3.3, 1.55, FACT_SUP,
                    "FACT_ULASAN", "grain: review_id + order_id", "skor · ada_komentar"),
}


def draw_box(name):
    x, y, w, h, style, title, *lines = boxes[name]
    patch = FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0.10,rounding_size=0.12",
        fc=style["fc"], ec=style["ec"], lw=style["lw"], zorder=2,
    )
    ax.add_patch(patch)
    ax.text(x + w / 2, y + h - 0.30, title, ha="center", va="center",
            fontsize=10.5, fontweight="bold", color=TEXT, zorder=3)
    for i, line in enumerate(lines):
        ax.text(x + w / 2, y + h - 0.60 - i * 0.26, line, ha="center", va="center",
                fontsize=7.6, color=TEXT, zorder=3)


for name in boxes:
    draw_box(name)


def arrow(start, end, dashed=False, rad=0.0):
    ax.add_patch(FancyArrowPatch(
        start, end, arrowstyle="-|>", mutation_scale=11,
        lw=1.15, color=ARROW, alpha=0.8, zorder=1,
        linestyle=(0, (4, 3)) if dashed else "solid",
        connectionstyle=f"arc3,rad={rad}",
        shrinkA=4, shrinkB=4,
    ))


# Waktu -> fakta
arrow((3.45, 8.15), (5.80, 7.75))
arrow((3.45, 7.55), (5.80, 4.85), rad=-0.12)
# Pelanggan -> fakta
arrow((3.45, 6.05), (5.80, 7.05))
arrow((3.45, 5.55), (5.80, 4.75))
arrow((3.45, 5.25), (5.80, 2.15), rad=0.10)
# Lokasi -> fakta
arrow((3.45, 3.95), (5.80, 6.90), rad=0.18)
arrow((3.45, 3.55), (5.80, 4.45), rad=0.08)
# Status -> pesanan
arrow((3.45, 1.55), (5.80, 4.05), rad=0.12)
# Produk / seller -> penjualan
arrow((12.05, 8.35), (10.05, 7.95))
arrow((12.05, 6.45), (10.05, 7.25))
# Pembayaran -> pembayaran
arrow((12.05, 4.55), (10.05, 2.25), rad=0.08)
# Pesanan -> ulasan
arrow((10.05, 4.45), (12.05, 2.15), dashed=True, rad=-0.08)
# Status -> penjualan (dashed, role status)
arrow((3.45, 1.75), (5.80, 6.75), dashed=True, rad=0.28)

# Judul dan catatan
ax.text(8.0, 9.65, "Star Schema — Nusa Market (Olist)", ha="center", va="center",
        fontsize=18, fontweight="bold", color=TEXT)
ax.text(8.0, 9.25,
        "Fakta utama penjualan per item; fakta pendukung pesanan, pembayaran, dan ulasan; tujuh dimensi",
        ha="center", va="center", fontsize=9.5, color="#475569")

# Legenda
legend_items = [
    Patch(fc=FACT_MAIN["fc"], ec=FACT_MAIN["ec"], lw=1.8, label="Fakta utama"),
    Patch(fc=FACT_SUP["fc"], ec=FACT_SUP["ec"], lw=1.4, label="Fakta pendukung"),
    Patch(fc=DIM["fc"], ec=DIM["ec"], lw=1.2, label="Dimensi"),
]
ax.legend(handles=legend_items, loc="lower center", bbox_to_anchor=(0.5, -0.035),
          ncol=3, frameon=False, fontsize=9)

ax.text(8.0, 0.55,
        "Garis = foreign key. DIM_WAKTU dan DIM_LOKASI adalah role-playing dimension "
        "(dipakai beberapa kali dengan peran berbeda).",
        ha="center", va="center", fontsize=8, color="#64748B", style="italic")

plt.tight_layout()
OUT.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT, dpi=220, bbox_inches="tight", facecolor="white")
print(f"tersimpan: {OUT}")
