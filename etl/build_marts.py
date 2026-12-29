"""
Tahap 3 — pembentukan mart agregat dari warehouse SQLite.

Jalankan setelah etl_pipeline.py:
    python etl/build_marts.py

Output:
    data/mart/*.csv
    tabel mart_* di data/warehouse.db
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "warehouse.db"
MART = ROOT / "data" / "mart"
MART.mkdir(parents=True, exist_ok=True)

START = "2017-01"
END = "2018-08"
SNAPSHOT = pd.Timestamp("2018-08-31")
BUCKET_LABELS = ["1x", "2-3x", "4-6x", "7-12x", ">12x"]
BUCKET_BINS = [-1, 1, 3, 6, 12, 999]


def month_index(value: str) -> int:
    year, month = value.split("-")
    return int(year) * 12 + int(month)


def main() -> None:
    with sqlite3.connect(DB) as conn:
        fp = pd.read_sql_query("SELECT * FROM fact_penjualan", conn)
        fpe = pd.read_sql_query("SELECT * FROM fact_pesanan", conn)
        fpay = pd.read_sql_query("SELECT * FROM fact_pembayaran", conn)
        dim_waktu = pd.read_sql_query("SELECT * FROM dim_waktu", conn)
        dim_status = pd.read_sql_query("SELECT * FROM dim_status", conn)
        dim_pelanggan = pd.read_sql_query("SELECT * FROM dim_pelanggan", conn)
        dim_produk = pd.read_sql_query("SELECT * FROM dim_produk", conn)
        dim_seller = pd.read_sql_query("SELECT * FROM dim_seller", conn)
        dim_lokasi = pd.read_sql_query("SELECT * FROM dim_lokasi", conn)
        dim_pembayaran = pd.read_sql_query("SELECT * FROM dim_pembayaran", conn)
        target = pd.read_sql_query("SELECT * FROM target_penjualan", conn)

    # ---------- enrich ----------
    dt = dim_waktu[["waktu_key", "tanggal", "tahun", "bulan", "tahun_bulan"]]
    ds = dim_status[["status_key", "order_status", "is_delivered", "is_canceled"]]
    dp = dim_produk[["produk_key", "product_id", "kategori_en"]]
    dc = dim_pelanggan[["pelanggan_key", "customer_unique_id",
                        "negara_bagian_terakhir"]]
    dsell = dim_seller[["seller_key", "seller_id", "negara_bagian", "region"]]
    dl = dim_lokasi[["lokasi_key", "negara_bagian", "region"]].rename(columns={
        "lokasi_key": "lokasi_pelanggan_key",
        "negara_bagian": "negara_bagian_pelanggan",
        "region": "region_pelanggan",
    })

    fs = (fp.merge(ds, on="status_key", how="left")
            .merge(dt, on="waktu_key", how="left")
            .merge(dp, on="produk_key", how="left")
            .merge(dl, on="lokasi_pelanggan_key", how="left")
            .merge(dc, on="pelanggan_key", how="left")
            .merge(dsell, on="seller_key", how="left"))
    fs["negara_bagian_pelanggan"] = fs["negara_bagian_pelanggan"].fillna("Tidak diketahui")
    fs["region_pelanggan"] = fs["region_pelanggan"].fillna("Tidak diketahui")
    fs["kategori_en"] = fs["kategori_en"].fillna("Tanpa kategori")
    period = fs.tahun_bulan.between(START, END)
    sales = fs[period & fs.is_delivered.eq(1)].copy()
    period_all = fs[period].copy()

    fpe = (fpe.merge(ds, on="status_key", how="left")
              .merge(dt.rename(columns={"waktu_key": "waktu_pesan_key"}),
                     on="waktu_pesan_key", how="left")
              .merge(dc, on="pelanggan_key", how="left"))
    fpe["negara_bagian_pelanggan"] = fpe["negara_bagian_terakhir"].fillna("Tidak diketahui")
    fpe["region_pelanggan"] = fpe["negara_bagian_pelanggan"].map(
        {"AC": "N", "AP": "N", "AM": "N", "PA": "N", "RO": "N", "RR": "N", "TO": "N",
         "AL": "NE", "BA": "NE", "CE": "NE", "MA": "NE", "PB": "NE", "PE": "NE",
         "PI": "NE", "RN": "NE", "SE": "NE", "DF": "CO", "GO": "CO", "MT": "CO",
         "MS": "CO", "ES": "SE", "MG": "SE", "RJ": "SE", "SP": "SE", "PR": "S",
         "RS": "S", "SC": "S"}).fillna("Tidak diketahui")
    p_period = fpe.tahun_bulan.between(START, END)
    pes = fpe[p_period & fpe.is_delivered.eq(1)].copy()
    pes_all = fpe[p_period].copy()

    # ---------- mart penjualan bulanan ----------
    bulanan = sales.groupby(["tahun", "bulan", "tahun_bulan"], as_index=False).agg(
        pendapatan=("harga", "sum"),
        ongkir=("ongkir", "sum"),
        item=("penjualan_key", "size"),
        pesanan=("order_id", "nunique"),
    )
    bulanan["aov"] = bulanan.pendapatan / bulanan.pesanan
    bulanan = bulanan.sort_values(["tahun", "bulan"]).reset_index(drop=True)
    bulanan["mom_pct"] = bulanan.pendapatan.pct_change() * 100
    ly = bulanan[["tahun", "bulan", "pendapatan"]].copy()
    ly["tahun"] += 1
    ly = ly.rename(columns={"pendapatan": "pendapatan_tahun_lalu"})
    bulanan = bulanan.merge(ly, on=["tahun", "bulan"], how="left")
    bulanan["yoy_pct"] = (bulanan.pendapatan / bulanan.pendapatan_tahun_lalu - 1) * 100
    tgt_total = target.loc[target.kategori.eq("ALL"),
                           ["periode", "target_revenue"]].rename(columns={
        "periode": "tahun_bulan", "target_revenue": "target"})
    bulanan = bulanan.merge(tgt_total, on="tahun_bulan", how="left")
    bulanan["pencapaian_pct"] = bulanan.pendapatan / bulanan.target * 100
    bulanan = bulanan.round({
        "pendapatan": 2, "ongkir": 2, "aov": 2, "mom_pct": 2, "yoy_pct": 2,
        "target": 0, "pencapaian_pct": 2,
    })

    # ---------- mart kategori bulanan ----------
    kategori = sales.groupby(["tahun_bulan", "kategori_en"], as_index=False).agg(
        pendapatan=("harga", "sum"),
        item=("penjualan_key", "size"),
        pesanan=("order_id", "nunique"),
    )
    tgt_cat = target.loc[~target.kategori.eq("ALL"),
                         ["periode", "kategori", "target_revenue"]].rename(columns={
        "periode": "tahun_bulan", "kategori": "kategori_en",
        "target_revenue": "target"})
    kategori = kategori.merge(tgt_cat, on=["tahun_bulan", "kategori_en"], how="left")
    kategori["pencapaian_pct"] = kategori.pendapatan / kategori.target * 100
    kategori = kategori.sort_values(["tahun_bulan", "pendapatan"],
                                    ascending=[True, False])

    # ---------- mart wilayah ----------
    wilayah = sales.groupby(["negara_bagian_pelanggan", "region_pelanggan"],
                            as_index=False).agg(
        pendapatan=("harga", "sum"),
        pesanan=("order_id", "nunique"),
        pelanggan=("customer_unique_id", "nunique"),
    )
    wilayah["pangsa_pct"] = wilayah.pendapatan / wilayah.pendapatan.sum() * 100
    wilayah["aov"] = wilayah.pendapatan / wilayah.pesanan
    wilayah = wilayah.sort_values("pendapatan", ascending=False)

    wilayah_kategori = sales.groupby(
        ["negara_bagian_pelanggan", "kategori_en"], as_index=False).agg(
        pendapatan=("harga", "sum"),
        pesanan=("order_id", "nunique"),
    )
    wilayah_kategori["peringkat"] = wilayah_kategori.groupby(
        "negara_bagian_pelanggan").pendapatan.rank(ascending=False, method="first").astype(int)
    wilayah_kategori = wilayah_kategori.sort_values(
        ["negara_bagian_pelanggan", "peringkat"])

    # ---------- mart produk ----------
    produk = sales.groupby(["product_id", "kategori_en"], as_index=False).agg(
        pendapatan=("harga", "sum"),
        unit=("penjualan_key", "size"),
        pesanan=("order_id", "nunique"),
    )
    produk["pangsa_pct"] = produk.pendapatan / produk.pendapatan.sum() * 100
    produk["peringkat"] = produk.pendapatan.rank(ascending=False, method="first").astype(int)
    produk = produk.sort_values("pendapatan", ascending=False)

    # ---------- RFM ----------
    cust = pes.groupby("pelanggan_key", as_index=False).agg(
        tanggal_terakhir=("tanggal", "max"),
        frequency=("order_id", "nunique"),
    )
    cust["tanggal_terakhir"] = pd.to_datetime(cust["tanggal_terakhir"])
    cust["recency_hari"] = (SNAPSHOT - cust["tanggal_terakhir"]).dt.days
    mon = sales.groupby("pelanggan_key", as_index=False).harga.sum().rename(
        columns={"harga": "monetary"})
    rfm = (cust.merge(mon, on="pelanggan_key", how="left")
               .merge(dc[["pelanggan_key", "negara_bagian_terakhir"]],
                      on="pelanggan_key", how="left"))
    rfm["monetary"] = rfm.monetary.fillna(0)
    rfm["r_score"] = pd.qcut(rfm.recency_hari.rank(method="first"), 5,
                             labels=[5, 4, 3, 2, 1]).astype(int)
    rfm["m_score"] = pd.qcut(rfm.monetary.rank(method="first"), 5,
                             labels=[1, 2, 3, 4, 5]).astype(int)
    rfm["f_score"] = np.select(
        [rfm.frequency.eq(1), rfm.frequency.eq(2), rfm.frequency.ge(3)],
        [1, 3, 5], default=1).astype(int)
    conditions = [
        (rfm.r_score >= 4) & (rfm.f_score >= 3) & (rfm.m_score >= 4),
        (rfm.f_score >= 3) & (rfm.r_score >= 3),
        (rfm.f_score.eq(1)) & (rfm.r_score >= 4) & (rfm.m_score >= 4),
        (rfm.f_score.eq(1)) & (rfm.m_score <= 2),
        (rfm.f_score >= 3) & (rfm.r_score <= 2),
        (rfm.f_score.eq(1)) & (rfm.r_score <= 2),
    ]
    choices = ["Champions", "Loyal", "New/Potensial", "One-time low value",
               "At risk", "Hibernating"]
    rfm["segmen"] = np.select(conditions, choices, default="Reguler")
    rfm = rfm.rename(columns={"negara_bagian_terakhir": "negara_bagian"})
    rfm = rfm[["pelanggan_key", "negara_bagian", "recency_hari", "frequency",
               "monetary", "r_score", "f_score", "m_score", "segmen"]]

    # ---------- kohort retensi ----------
    activity = pes[["pelanggan_key", "tahun_bulan"]].drop_duplicates()
    first = activity.groupby("pelanggan_key", as_index=False).tahun_bulan.min().rename(
        columns={"tahun_bulan": "bulan_kohort"})
    activity = activity.merge(first, on="pelanggan_key", how="left")
    activity["bulan_ke"] = activity.tahun_bulan.map(month_index) - \
        activity.bulan_kohort.map(month_index)
    kohort_count = activity.groupby(["bulan_kohort", "bulan_ke"], as_index=False).agg(
        pelanggan_aktif=("pelanggan_key", "nunique"))
    size = kohort_count.loc[kohort_count.bulan_ke.eq(0),
                            ["bulan_kohort", "pelanggan_aktif"]].rename(
        columns={"pelanggan_aktif": "ukuran_kohort"})
    cohorts = sorted(kohort_count.bulan_kohort.unique())
    max_ke = int(kohort_count.bulan_ke.max())
    grid = pd.MultiIndex.from_product([cohorts, range(max_ke + 1)],
                                      names=["bulan_kohort", "bulan_ke"])
    kohort = kohort_count.set_index(["bulan_kohort", "bulan_ke"]).reindex(
        grid, fill_value=0).reset_index().merge(size, on="bulan_kohort", how="left")
    kohort["retensi_pct"] = kohort.pelanggan_aktif / kohort.ukuran_kohort * 100
    kohort = kohort.sort_values(["bulan_kohort", "bulan_ke"])

    # ---------- SLA wilayah ----------
    def _mean_late(s):
        v = s[s > 0]
        return v.mean() if len(v) else np.nan

    def _low_review(s):
        v = s.dropna()
        return (v <= 2).mean() * 100 if len(v) else np.nan

    sla = pes.groupby(["negara_bagian_pelanggan", "region_pelanggan"],
                      as_index=False).agg(
        pesanan=("order_id", "nunique"),
        dinilai=("is_tepat_waktu", "count"),
        terlambat=("is_terlambat", "sum"),
        on_time_pct=("is_tepat_waktu", "mean"),
        rata_hari_terlambat=("hari_terlambat", _mean_late),
        rata_skor_ulasan=("skor_ulasan_rata", "mean"),
        pct_ulasan_rendah=("skor_ulasan_rata", _low_review),
    )
    sla["on_time_pct"] = sla.on_time_pct * 100
    sla["pct_terlambat"] = sla.terlambat / sla.dinilai * 100
    sla = sla.sort_values("on_time_pct")

    # ---------- keterlambatan vs ulasan ----------
    dr = pes.dropna(subset=["selisih_estimasi_hari", "skor_ulasan_rata"]).copy()
    dr["bucket_keterlambatan"] = pd.cut(
        dr.selisih_estimasi_hari, bins=[-999, -7, 0, 3, 7, 30, 999],
        labels=["≤ -7 hari", "-6..0 hari", "1..3 hari", "4..7 hari",
                "8..30 hari", ">30 hari"], right=True)
    delay_review = dr.groupby("bucket_keterlambatan", as_index=False,
                              observed=True).agg(
        pesanan=("order_id", "nunique"),
        rata_skor=("skor_ulasan_rata", "mean"),
        pct_ulasan_rendah=("skor_ulasan_rata", _low_review),
    )

    # ---------- seller ----------
    seller_sales = sales.groupby("seller_key", as_index=False).agg(
        pendapatan=("harga", "sum"),
        pesanan=("order_id", "nunique"),
        item=("penjualan_key", "size"),
    )
    seller_all = period_all[["seller_key", "order_id", "is_canceled"]].drop_duplicates()
    cancel = seller_all.groupby("seller_key", as_index=False).agg(
        pesanan_semua=("order_id", "nunique"),
        batal=("is_canceled", "sum"),
    )
    so = sales[["seller_key", "order_id"]].drop_duplicates().merge(
        pes[["order_id", "is_tepat_waktu", "skor_ulasan_rata"]],
        on="order_id", how="left")
    seller_sla = so.groupby("seller_key", as_index=False).agg(
        on_time_pct=("is_tepat_waktu", lambda s: s.mean() * 100),
        rata_skor_ulasan=("skor_ulasan_rata", "mean"),
    )
    seller = (seller_sales.merge(cancel, on="seller_key", how="left")
                           .merge(seller_sla, on="seller_key", how="left")
                           .merge(dsell, on="seller_key", how="left"))
    seller["cancel_rate_pct"] = seller.batal / seller.pesanan_semua * 100
    seller["flag_pembinaan"] = (
        (seller.pesanan >= 30) &
        ((seller.on_time_pct < 90) | (seller.rata_skor_ulasan < 4.0) |
         (seller.cancel_rate_pct > 2))
    ).astype(int)
    seller["peringkat"] = seller.pendapatan.rank(ascending=False, method="first").astype(int)
    seller = seller.sort_values("pendapatan", ascending=False)

    # ---------- pembayaran ----------
    pay = fpay.merge(pes[["order_id"]], on="order_id", how="inner").merge(
        dim_pembayaran, on="pembayaran_key", how="left")
    metode = pay.groupby("payment_type", as_index=False).agg(
        nilai=("nilai_bayar", "sum"),
        pesanan=("order_id", "nunique"),
    )
    metode["pangsa_pct"] = metode.nilai / metode.nilai.sum() * 100
    metode = metode.sort_values("nilai", ascending=False)

    pes["installment_bucket"] = pd.cut(
        pes.max_cicilan, bins=BUCKET_BINS, labels=BUCKET_LABELS).astype(str)
    cicilan = pes.groupby("installment_bucket", as_index=False).agg(
        pesanan=("order_id", "nunique"),
        nilai=("total_bayar", "sum"),
    )
    cicilan["aov"] = cicilan.nilai / cicilan.pesanan
    cicilan["pangsa_pesanan_pct"] = cicilan.pesanan / cicilan.pesanan.sum() * 100
    cicilan["urutan"] = cicilan.installment_bucket.map(
        {b: i for i, b in enumerate(BUCKET_LABELS)})
    cicilan = cicilan.sort_values("urutan").drop(columns="urutan")

    # ---------- status & ringkasan ----------
    status = pes_all.groupby("order_status", as_index=False).agg(
        pesanan=("order_id", "nunique"))
    status["pangsa_pct"] = status.pesanan / status.pesanan.sum() * 100
    status = status.sort_values("pesanan", ascending=False)

    ringkasan = pd.DataFrame([{
        "periode": f"{START} s.d. {END}",
        "pendapatan": sales.harga.sum(),
        "pesanan": sales.order_id.nunique(),
        "aov": sales.harga.sum() / sales.order_id.nunique(),
        "pelanggan": len(rfm),
        "pelanggan_repeat": int((rfm.frequency >= 2).sum()),
        "repeat_rate_pct": (rfm.frequency >= 2).mean() * 100,
        "on_time_pct": pes.is_tepat_waktu.mean() * 100,
        "rata_skor_ulasan": pes.skor_ulasan_rata.mean(),
        "pct_ulasan_rendah": (pes.skor_ulasan_rata.dropna() <= 2).mean() * 100,
        "cancel_rate_pct": pes_all.is_canceled.mean() * 100,
    }])

    marts = {
        "mart_penjualan_bulanan": bulanan,
        "mart_kategori_bulanan": kategori,
        "mart_wilayah": wilayah,
        "mart_wilayah_kategori": wilayah_kategori,
        "mart_produk": produk,
        "mart_rfm": rfm,
        "mart_kohort": kohort,
        "mart_sla_wilayah": sla,
        "mart_delay_review": delay_review,
        "mart_seller": seller,
        "mart_metode_bayar": metode,
        "mart_cicilan": cicilan,
        "mart_status": status,
        "mart_ringkasan": ringkasan,
    }

    for name, df in marts.items():
        df.to_csv(MART / f"{name}.csv", index=False)
        df.to_sql(name, conn, if_exists="replace", index=False)

    # ---------- validasi mart ----------
    report = {
        "mart_rows": {k: int(len(v)) for k, v in marts.items()},
        "revenue_sales": round(float(sales.harga.sum()), 2),
        "revenue_monthly": round(float(bulanan.pendapatan.sum()), 2),
        "revenue_category": round(float(kategori.pendapatan.sum()), 2),
        "revenue_region": round(float(wilayah.pendapatan.sum()), 2),
        "rfm_customers": int(len(rfm)),
        "repeat_customers": int((rfm.frequency >= 2).sum()),
        "cohort_zero_retention_all_100": bool(
            (kohort.loc[kohort.bulan_ke.eq(0), "retensi_pct"] == 100).all()),
        "seller_flagged": int(seller.flag_pembinaan.sum()),
        "payment_value": round(float(metode.nilai.sum()), 2),
    }
    (ROOT / "data" / "mart_validation.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    print("Mart selesai:")
    for name, df in marts.items():
        print(f"  {name:26s} {len(df):>7,} baris")
    print(f"\n  revenue sales     : R$ {report['revenue_sales']:,.2f}")
    print(f"  revenue monthly   : R$ {report['revenue_monthly']:,.2f}")
    print(f"  revenue kategori  : R$ {report['revenue_category']:,.2f}")
    print(f"  revenue wilayah   : R$ {report['revenue_region']:,.2f}")
    print(f"  repeat customers  : {report['repeat_customers']:,}")
    print(f"  seller flagged    : {report['seller_flagged']:,}")


if __name__ == "__main__":
    main()
