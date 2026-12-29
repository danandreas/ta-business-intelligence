from __future__ import annotations

import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
DB_FULL = ROOT / "data" / "warehouse.db"
DB_DEPLOY = ROOT / "data" / "warehouse_deploy.db"
DB = DB_DEPLOY if DB_DEPLOY.exists() else DB_FULL

REGION_OPTIONS = ["SE", "S", "NE", "CO", "N"]
SEGMENT_ORDER = ["Champions", "Loyal", "New/Potensial", "Reguler",
                 "At risk", "Hibernating", "One-time low value"]


def month_index(ym: str) -> int:
    year, month = ym.split("-")
    return int(year) * 12 + int(month)


def shift_month(ym: str, delta: int) -> str:
    return str(pd.Period(ym, freq="M") + delta)


@st.cache_data(show_spinner=False, ttl=3600)
def load_data() -> dict:
    with sqlite3.connect(DB) as conn:
        fp = pd.read_sql_query("SELECT * FROM fact_penjualan", conn)
        fpe = pd.read_sql_query("SELECT * FROM fact_pesanan", conn)
        fpay = pd.read_sql_query("SELECT * FROM fact_pembayaran", conn)
        dw = pd.read_sql_query("SELECT * FROM dim_waktu", conn)
        ds = pd.read_sql_query("SELECT * FROM dim_status", conn)
        dc = pd.read_sql_query("SELECT * FROM dim_pelanggan", conn)
        dp = pd.read_sql_query("SELECT * FROM dim_produk", conn)
        dpay = pd.read_sql_query("SELECT * FROM dim_pembayaran", conn)
        dl = pd.read_sql_query("SELECT * FROM dim_lokasi", conn)
        dsel = pd.read_sql_query("SELECT * FROM dim_seller", conn)
        target = pd.read_sql_query("SELECT * FROM target_penjualan", conn)

    ds = ds[["status_key", "order_status", "is_delivered", "is_canceled"]]
    dc_small = dc[["pelanggan_key", "customer_unique_id"]]
    dp_small = dp[["produk_key", "product_id", "kategori_en"]]
    dl_small = dl[["lokasi_key", "negara_bagian", "region"]].rename(
        columns={"lokasi_key": "lokasi_pelanggan_key"})
    dsel_small = dsel[["seller_key", "seller_id", "negara_bagian", "region"]].rename(
        columns={"negara_bagian": "seller_state", "region": "seller_region"})

    sales = (fp.merge(ds, on="status_key", how="left")
               .merge(dw[["waktu_key", "tahun_bulan"]], on="waktu_key", how="left")
               .merge(dp_small, on="produk_key", how="left")
               .merge(dl_small, on="lokasi_pelanggan_key", how="left")
               .merge(dc_small, on="pelanggan_key", how="left")
               .merge(dsel_small, on="seller_key", how="left"))
    sales["kategori_en"] = sales.kategori_en.fillna("Tanpa kategori")
    sales["region"] = sales.region.fillna("Tidak diketahui")
    sales["negara_bagian"] = sales.negara_bagian.fillna("Tidak diketahui")

    orders = (fpe.merge(ds, on="status_key", how="left")
                 .merge(dw.rename(columns={"waktu_key": "waktu_pesan_key"})[
                     ["waktu_pesan_key", "tahun_bulan"]],
                     on="waktu_pesan_key", how="left")
                 .merge(dl_small, on="lokasi_pelanggan_key", how="left")
                 .merge(dc_small, on="pelanggan_key", how="left"))
    orders["region"] = orders.region.fillna("Tidak diketahui")
    orders["negara_bagian"] = orders.negara_bagian.fillna("Tidak diketahui")
    orders["waktu_pesan_ts"] = pd.to_datetime(orders["waktu_pesan_ts"], errors="coerce")

    pay = (fpay.merge(dpay[["pembayaran_key", "payment_type", "installment_bucket"]],
                      on="pembayaran_key", how="left")
               .merge(orders[["order_id", "tahun_bulan", "region",
                              "negara_bagian", "is_delivered"]],
                      on="order_id", how="left"))

    months = sorted(m for m in sales.tahun_bulan.dropna().unique()
                    if "2017-01" <= m <= "2018-08")
    categories = sorted(sales.kategori_en.dropna().unique())
    states = sorted(sales.negara_bagian.dropna().unique())
    return {
        "sales": sales,
        "orders": orders,
        "pay": pay,
        "target": target,
        "months": months,
        "categories": categories,
        "states": states,
        "regions": [r for r in REGION_OPTIONS if r in set(sales.region)],
    }


def filter_data(data: dict, start: str, end: str,
                regions: list[str], categories: list[str]):
    sales = data["sales"]
    mask = sales.tahun_bulan.between(start, end)
    if regions:
        mask &= sales.region.isin(regions)
    if categories:
        mask &= sales.kategori_en.isin(categories)
    s = sales[mask].copy()

    orders = data["orders"]
    omask = orders.tahun_bulan.between(start, end)
    if regions:
        omask &= orders.region.isin(regions)
    if categories:
        omask &= orders.order_id.isin(set(s.order_id))
    o = orders[omask].copy()

    pay = data["pay"][data["pay"].order_id.isin(set(o.order_id))]
    return s, o, pay


def previous_period(start: str, end: str) -> tuple[str, str]:
    n = len(pd.period_range(start, end, freq="M"))
    return shift_month(start, -n), shift_month(start, -1)


def compute_metrics(s: pd.DataFrame, o: pd.DataFrame) -> dict:
    sd = s[s.is_delivered.eq(1)]
    od = o[o.is_delivered.eq(1)]
    revenue = float(sd.harga.sum())
    n_orders = int(od.order_id.nunique())
    aov = revenue / n_orders if n_orders else 0.0
    freq = od.groupby("customer_unique_id").order_id.nunique()
    active = int(len(freq))
    repeat = float((freq >= 2).mean() * 100) if active else 0.0
    avg_freq = float(n_orders / active) if active else 0.0
    on = od.is_tepat_waktu.dropna()
    ontime = float(on.mean() * 100) if len(on) else 0.0
    late = od.loc[od.is_terlambat.fillna(0).eq(1), "hari_terlambat"].dropna()
    avg_late = float(late.mean()) if len(late) else 0.0
    reviews = od.skor_ulasan_rata.dropna()
    avg_review = float(reviews.mean()) if len(reviews) else 0.0
    low_review = float((reviews <= 2).mean() * 100) if len(reviews) else 0.0
    cancel = float(o.is_canceled.mean() * 100) if len(o) else 0.0
    newret = compute_new_returning(s, o)
    ret_rev = 0.0
    ret_orders = 0.0
    if not newret.empty and True in newret.index:
        ret_rev = float(newret.loc[True, "porsi_pendapatan"])
        ret_orders = float(newret.loc[True, "porsi_pesanan"])
    return {
        "revenue": revenue,
        "orders": n_orders,
        "aov": aov,
        "customers": active,
        "repeat": repeat,
        "avg_freq": avg_freq,
        "on_time": ontime,
        "avg_late": avg_late,
        "avg_review": avg_review,
        "low_review": low_review,
        "cancel": cancel,
        "items": int(len(sd)),
        "returning_rev": ret_rev,
        "returning_orders": ret_orders,
        "late_orders": int(od.is_terlambat.fillna(0).sum()),
        "reviewed": int(len(reviews)),
    }


def compute_new_returning(s: pd.DataFrame, o: pd.DataFrame) -> pd.DataFrame:
    od = o[o.is_delivered.eq(1)].copy()
    if od.empty:
        return pd.DataFrame()
    od["waktu_pesan_ts"] = pd.to_datetime(od["waktu_pesan_ts"], errors="coerce")
    od = od.dropna(subset=["waktu_pesan_ts", "customer_unique_id"])
    if od.empty:
        return pd.DataFrame()
    first = od.groupby("customer_unique_id").waktu_pesan_ts.min()
    od["returning"] = od.waktu_pesan_ts > od.customer_unique_id.map(first)
    rev_order = (s[s.is_delivered.eq(1)].groupby("order_id").harga.sum()
                 .rename("revenue_order"))
    od = od.merge(rev_order, on="order_id", how="left")
    od["revenue_order"] = od.revenue_order.fillna(0)
    g = od.groupby("returning", as_index=False).agg(
        pesanan=("order_id", "nunique"),
        pendapatan=("revenue_order", "sum"),
    )
    g["aov"] = g.pendapatan / g.pesanan
    g["porsi_pesanan"] = g.pesanan / g.pesanan.sum() * 100
    g["porsi_pendapatan"] = g.pendapatan / g.pendapatan.sum() * 100
    return g.set_index("returning")


def compute_monthly(s: pd.DataFrame, target: pd.DataFrame,
                    start: str, end: str, categories: list[str]) -> pd.DataFrame:
    sd = s[s.is_delivered.eq(1)]
    if sd.empty:
        return pd.DataFrame()
    g = sd.groupby("tahun_bulan", as_index=False).agg(
        pendapatan=("harga", "sum"),
        pesanan=("order_id", "nunique"),
        item=("penjualan_key", "size"),
        ongkir=("ongkir", "sum"),
    )
    g["aov"] = g.pendapatan / g.pesanan
    t = target[target.periode.between(start, end)]
    if categories:
        t = t[t.kategori.isin(categories)]
    else:
        t = t[t.kategori.eq("ALL")]
    t = (t.groupby("periode", as_index=False).target_revenue.sum()
         .rename(columns={"periode": "tahun_bulan", "target_revenue": "target"}))
    g = g.merge(t, on="tahun_bulan", how="left")
    g["pencapaian"] = g.pendapatan / g.target * 100
    return g.sort_values("tahun_bulan")


def compute_category(s: pd.DataFrame) -> pd.DataFrame:
    sd = s[s.is_delivered.eq(1)]
    g = sd.groupby("kategori_en", as_index=False).agg(
        pendapatan=("harga", "sum"),
        item=("penjualan_key", "size"),
        pesanan=("order_id", "nunique"),
    )
    g["pangsa"] = g.pendapatan / g.pendapatan.sum() * 100
    return g.sort_values("pendapatan", ascending=False)


def compute_region(s: pd.DataFrame) -> pd.DataFrame:
    sd = s[s.is_delivered.eq(1)]
    g = sd.groupby(["negara_bagian", "region"], as_index=False).agg(
        pendapatan=("harga", "sum"),
        pesanan=("order_id", "nunique"),
        pelanggan=("customer_unique_id", "nunique"),
    )
    g["pangsa"] = g.pendapatan / g.pendapatan.sum() * 100
    g["aov"] = g.pendapatan / g.pesanan
    return g.sort_values("pendapatan", ascending=False)


def compute_products(s: pd.DataFrame) -> pd.DataFrame:
    sd = s[s.is_delivered.eq(1)]
    g = sd.groupby(["product_id", "kategori_en"], as_index=False).agg(
        pendapatan=("harga", "sum"),
        unit=("penjualan_key", "size"),
        pesanan=("order_id", "nunique"),
    )
    g["pangsa"] = g.pendapatan / g.pendapatan.sum() * 100
    return g.sort_values("pendapatan", ascending=False)


def compute_region_category(s: pd.DataFrame) -> tuple[pd.DataFrame, list[str], list[str]]:
    sd = s[s.is_delivered.eq(1)]
    top_states = (sd.groupby("negara_bagian").harga.sum()
                  .sort_values(ascending=False).head(8).index.tolist())
    top_cats = (sd.groupby("kategori_en").harga.sum()
                .sort_values(ascending=False).head(8).index.tolist())
    p = sd.pivot_table(index="negara_bagian", columns="kategori_en",
                       values="harga", aggfunc="sum", fill_value=0)
    p = p.reindex(index=top_states, columns=top_cats).fillna(0)
    share = p.div(p.sum(axis=1), axis=0) * 100
    return share, top_states, top_cats


def _qcut_score(values: pd.Series, labels: list[int]) -> pd.Series:
    if len(values) < 5 or values.nunique() < 2:
        return pd.Series(3, index=values.index, dtype=int)
    return pd.qcut(values.rank(method="first"), 5, labels=labels).astype(int)


def compute_rfm(s: pd.DataFrame, o: pd.DataFrame) -> pd.DataFrame:
    od = o[o.is_delivered.eq(1)].copy()
    if od.empty:
        return pd.DataFrame()
    od["tanggal"] = pd.to_datetime(od.waktu_pesan_ts, errors="coerce").dt.normalize()
    od = od.dropna(subset=["tanggal", "customer_unique_id"])
    if od.empty:
        return pd.DataFrame()
    cust = od.groupby("customer_unique_id", as_index=False).agg(
        tanggal_terakhir=("tanggal", "max"),
        frequency=("order_id", "nunique"),
        region=("region", "first"),
    )
    mon = (s[s.is_delivered.eq(1)].groupby("customer_unique_id", as_index=False)
           .harga.sum().rename(columns={"harga": "monetary"}))
    rfm = cust.merge(mon, on="customer_unique_id", how="left")
    rfm["monetary"] = rfm.monetary.fillna(0)
    snapshot = od.tanggal.max()
    rfm["recency_hari"] = (snapshot - rfm.tanggal_terakhir).dt.days
    rfm["r_score"] = _qcut_score(rfm.recency_hari, [5, 4, 3, 2, 1])
    rfm["m_score"] = _qcut_score(rfm.monetary, [1, 2, 3, 4, 5])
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
    return rfm


def compute_cohort(o: pd.DataFrame) -> pd.DataFrame:
    od = o[o.is_delivered.eq(1)]
    if od.empty:
        return pd.DataFrame()
    act = od[["customer_unique_id", "tahun_bulan"]].drop_duplicates()
    first = act.groupby("customer_unique_id").tahun_bulan.min().rename("bulan_kohort")
    act = act.merge(first, on="customer_unique_id")
    act["bulan_ke"] = act.tahun_bulan.map(month_index) - act.bulan_kohort.map(month_index)
    act = act[act.bulan_ke.between(0, 12)]
    count = act.groupby(["bulan_kohort", "bulan_ke"], as_index=False).agg(
        pelanggan_aktif=("customer_unique_id", "nunique"))
    size = count[count.bulan_ke.eq(0)][["bulan_kohort", "pelanggan_aktif"]].rename(
        columns={"pelanggan_aktif": "ukuran_kohort"})
    cohorts = sorted(count.bulan_kohort.unique())
    max_ke = int(count.bulan_ke.max())
    grid = pd.MultiIndex.from_product([cohorts, range(max_ke + 1)],
                                      names=["bulan_kohort", "bulan_ke"])
    out = (count.set_index(["bulan_kohort", "bulan_ke"]).reindex(grid, fill_value=0)
           .reset_index().merge(size, on="bulan_kohort", how="left"))
    out["retensi"] = out.pelanggan_aktif / out.ukuran_kohort * 100
    return out.sort_values(["bulan_kohort", "bulan_ke"])


def compute_seller(s: pd.DataFrame, o: pd.DataFrame) -> pd.DataFrame:
    sd = s[s.is_delivered.eq(1)]
    if sd.empty:
        return pd.DataFrame()
    base = sd.groupby("seller_id", as_index=False).agg(
        pendapatan=("harga", "sum"),
        pesanan=("order_id", "nunique"),
        item=("penjualan_key", "size"),
        negara_bagian=("seller_state", "first"),
        region=("seller_region", "first"),
    )
    pairs = (sd[["seller_id", "order_id"]].drop_duplicates()
             .merge(o[o.is_delivered.eq(1)][["order_id", "is_tepat_waktu",
                                              "skor_ulasan_rata"]],
                    on="order_id", how="left"))
    m = pairs.groupby("seller_id", as_index=False).agg(
        on_time=("is_tepat_waktu", lambda x: x.mean() * 100),
        skor=("skor_ulasan_rata", "mean"),
    )
    allp = (s[["seller_id", "order_id"]].drop_duplicates()
            .merge(o[["order_id", "is_canceled"]], on="order_id", how="left"))
    canc = allp.groupby("seller_id", as_index=False).agg(
        pesanan_semua=("order_id", "nunique"),
        batal=("is_canceled", "sum"),
    )
    out = (base.merge(m, on="seller_id", how="left")
               .merge(canc, on="seller_id", how="left"))
    out["cancel_rate"] = out.batal / out.pesanan_semua * 100
    out["flag"] = ((out.pesanan >= 30) &
                   ((out.on_time < 90) | (out.skor < 4.0) | (out.cancel_rate > 2))
                   ).astype(int)
    return out.sort_values("pendapatan", ascending=False)


def compute_payment(pay: pd.DataFrame, o: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    p = pay[pay.is_delivered.eq(1)]
    if p.empty:
        return pd.DataFrame(), pd.DataFrame()
    metode = p.groupby("payment_type", as_index=False).agg(
        nilai=("nilai_bayar", "sum"),
        pesanan=("order_id", "nunique"),
    )
    metode["pangsa"] = metode.nilai / metode.nilai.sum() * 100
    metode = metode.sort_values("nilai", ascending=False)

    od = o[o.is_delivered.eq(1)].copy()
    od["bucket"] = pd.cut(od.max_cicilan, bins=[-1, 1, 3, 6, 12, 999],
                          labels=["1x", "2-3x", "4-6x", "7-12x", ">12x"])
    cic = od.groupby("bucket", as_index=False, observed=True).agg(
        pesanan=("order_id", "nunique"),
        nilai=("total_bayar", "sum"),
    )
    cic["aov"] = cic.nilai / cic.pesanan
    cic["pangsa"] = cic.pesanan / cic.pesanan.sum() * 100
    return metode, cic


def _mean_late(s: pd.Series) -> float:
    v = s[s > 0]
    return float(v.mean()) if len(v) else np.nan


def _low_review(s: pd.Series) -> float:
    v = s.dropna()
    return float((v <= 2).mean() * 100) if len(v) else np.nan


def compute_sla(o: pd.DataFrame) -> pd.DataFrame:
    od = o[o.is_delivered.eq(1)]
    if od.empty:
        return pd.DataFrame()
    g = od.groupby(["negara_bagian", "region"], as_index=False).agg(
        pesanan=("order_id", "nunique"),
        dinilai=("is_tepat_waktu", "count"),
        terlambat=("is_terlambat", "sum"),
        on_time=("is_tepat_waktu", "mean"),
        late_days=("hari_terlambat", _mean_late),
        skor=("skor_ulasan_rata", "mean"),
        low_review=("skor_ulasan_rata", _low_review),
    )
    g["on_time"] = g.on_time * 100
    g["pct_terlambat"] = g.terlambat / g.dinilai * 100
    return g.sort_values("on_time")


def compute_delay(o: pd.DataFrame) -> pd.DataFrame:
    od = o[o.is_delivered.eq(1)].dropna(
        subset=["selisih_estimasi_hari", "skor_ulasan_rata"]).copy()
    if od.empty:
        return pd.DataFrame()
    od["bucket"] = pd.cut(
        od.selisih_estimasi_hari, bins=[-999, -7, 0, 3, 7, 30, 999],
        labels=["≤ -7 hari", "-6..0 hari", "1..3 hari", "4..7 hari",
                "8..30 hari", ">30 hari"], right=True)
    g = od.groupby("bucket", as_index=False, observed=True).agg(
        pesanan=("order_id", "nunique"),
        rata_skor=("skor_ulasan_rata", "mean"),
        low_review=("skor_ulasan_rata", _low_review),
    )
    return g
