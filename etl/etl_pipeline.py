"""
Tahap 3 — ETL Olist ke SQLite.

Jalankan dari root proyek:
    python etl/etl_pipeline.py

Output:
    data/warehouse.db
    data/target_penjualan.csv
    data/validation_report.json
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "datasets"
DATA = ROOT / "data"
DB = DATA / "warehouse.db"
TARGET_CSV = DATA / "target_penjualan.csv"
REPORT = DATA / "validation_report.json"

ANALYSIS_START = "2017-01-01"
ANALYSIS_END = "2018-09-01"  # eksklusif

REGION_MAP = {
    "AC": "N", "AP": "N", "AM": "N", "PA": "N", "RO": "N", "RR": "N", "TO": "N",
    "AL": "NE", "BA": "NE", "CE": "NE", "MA": "NE", "PB": "NE", "PE": "NE",
    "PI": "NE", "RN": "NE", "SE": "NE",
    "DF": "CO", "GO": "CO", "MT": "CO", "MS": "CO",
    "ES": "SE", "MG": "SE", "RJ": "SE", "SP": "SE",
    "PR": "S", "RS": "S", "SC": "S",
}

MONTH_ID = {
    1: "Januari", 2: "Februari", 3: "Maret", 4: "April", 5: "Mei", 6: "Juni",
    7: "Juli", 8: "Agustus", 9: "September", 10: "Oktober", 11: "November", 12: "Desember",
}
DAY_ID = {
    "Monday": "Senin", "Tuesday": "Selasa", "Wednesday": "Rabu", "Thursday": "Kamis",
    "Friday": "Jumat", "Saturday": "Sabtu", "Sunday": "Minggu",
}


def date_key(series: pd.Series) -> pd.Series:
    """Konversi tanggal ke integer YYYYMMDD; NaT -> <NA>."""
    s = pd.to_datetime(series, errors="coerce")
    out = pd.Series(pd.NA, index=s.index, dtype="Int64")
    mask = s.notna()
    out.loc[mask] = (
        s.loc[mask].dt.year * 10000 + s.loc[mask].dt.month * 100 + s.loc[mask].dt.day
    ).astype(int)
    return out


def zip5(series: pd.Series) -> pd.Series:
    return series.astype("string").str.replace(r"\.0$", "", regex=True).str.zfill(5)


def read_sources() -> dict[str, pd.DataFrame]:
    orders = pd.read_csv(
        SRC / "olist_orders_dataset.csv",
        parse_dates=[
            "order_purchase_timestamp", "order_approved_at",
            "order_delivered_carrier_date", "order_delivered_customer_date",
            "order_estimated_delivery_date",
        ],
    )
    items = pd.read_csv(
        SRC / "olist_order_items_dataset.csv",
        parse_dates=["shipping_limit_date"],
        dtype={"product_id": "string", "seller_id": "string", "order_id": "string"},
    )
    payments = pd.read_csv(
        SRC / "olist_order_payments_dataset.csv",
        dtype={"order_id": "string", "payment_type": "string"},
    )
    reviews = pd.read_csv(
        SRC / "olist_order_reviews_dataset.csv",
        parse_dates=["review_creation_date", "review_answer_timestamp"],
        dtype={"order_id": "string", "review_id": "string"},
    )
    customers = pd.read_csv(
        SRC / "olist_customers_dataset.csv",
        dtype={"customer_id": "string", "customer_unique_id": "string"},
    )
    products = pd.read_csv(
        SRC / "olist_products_dataset.csv",
        dtype={"product_id": "string", "product_category_name": "string"},
    )
    sellers = pd.read_csv(
        SRC / "olist_sellers_dataset.csv", dtype={"seller_id": "string"}
    )
    translation = pd.read_csv(
        SRC / "product_category_name_translation.csv",
        dtype={"product_category_name": "string",
               "product_category_name_english": "string"},
    )
    geo = pd.read_csv(
        SRC / "olist_geolocation_dataset.csv",
        dtype={"geolocation_zip_code_prefix": "string",
               "geolocation_city": "string", "geolocation_state": "string"},
    )
    return dict(orders=orders, items=items, payments=payments, reviews=reviews,
                customers=customers, products=products, sellers=sellers,
                translation=translation, geo=geo)


def build_dimensions(src: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    orders, customers = src["orders"], src["customers"]
    products, sellers = src["products"], src["sellers"]
    translation, geo = src["translation"], src["geo"]

    # ---------- dim_waktu ----------
    dates = pd.date_range("2016-01-01", "2018-12-31", freq="D")
    dim_waktu = pd.DataFrame({"tanggal": dates})
    dim_waktu["waktu_key"] = dates.year * 10000 + dates.month * 100 + dates.day
    dim_waktu["tahun"] = dates.year
    dim_waktu["kuartal"] = dates.quarter
    dim_waktu["bulan"] = dates.month
    dim_waktu["nama_bulan"] = dates.month.map(MONTH_ID)
    dim_waktu["tahun_bulan"] = dates.strftime("%Y-%m")
    dim_waktu["hari"] = dates.day
    dim_waktu["nama_hari"] = dates.day_name().map(DAY_ID)
    dim_waktu["minggu_iso"] = dates.isocalendar().week.astype(int)
    dim_waktu["is_akhir_pekan"] = (dates.day_of_week >= 5).astype(int)
    dim_waktu["is_libur"] = 0
    dim_waktu = dim_waktu[[
        "waktu_key", "tanggal", "tahun", "kuartal", "bulan", "nama_bulan",
        "tahun_bulan", "hari", "nama_hari", "minggu_iso", "is_akhir_pekan", "is_libur",
    ]]

    # ---------- dim_status ----------
    statuses = ["delivered", "shipped", "canceled", "unavailable",
                "invoiced", "processing", "created", "approved"]
    extra = sorted(set(orders["order_status"].dropna()) - set(statuses))
    statuses += extra
    dim_status = pd.DataFrame({"order_status": statuses})
    dim_status["status_key"] = range(1, len(dim_status) + 1)
    dim_status["kelompok_status"] = np.select(
        [dim_status.order_status.eq("delivered"),
         dim_status.order_status.isin(["canceled", "unavailable"])],
        ["selesai", "gagal"], default="dalam_proses",
    )
    dim_status["is_delivered"] = dim_status.order_status.eq("delivered").astype(int)
    dim_status["is_canceled"] = dim_status.order_status.isin(
        ["canceled", "unavailable"]).astype(int)

    # ---------- dim_pelanggan ----------
    cust = customers.copy()
    cust["kode_pos"] = zip5(cust["customer_zip_code_prefix"])
    cust = cust.merge(
        orders.loc[orders.order_status.eq("delivered"),
                   ["order_id", "customer_id", "order_purchase_timestamp"]],
        on="customer_id", how="left",
    )
    cust = cust.sort_values("order_purchase_timestamp")
    first = cust.drop_duplicates("customer_unique_id", keep="first")[
        ["customer_unique_id", "customer_id"]].rename(
        columns={"customer_id": "customer_id_pertama"})
    last = cust.drop_duplicates("customer_unique_id", keep="last")[
        ["customer_unique_id", "customer_city", "customer_state", "kode_pos"]].rename(
        columns={"customer_city": "kota_terakhir",
                 "customer_state": "negara_bagian_terakhir",
                 "kode_pos": "kode_pos_terakhir"})
    agg = cust.groupby("customer_unique_id", dropna=False).agg(
        pembelian_pertama=("order_purchase_timestamp", "min"),
        pembelian_terakhir=("order_purchase_timestamp", "max"),
        jumlah_pesanan=("order_id", "nunique"),
    ).reset_index()
    dim_pelanggan = last.merge(first, on="customer_unique_id", how="left").merge(
        agg, on="customer_unique_id", how="left")
    dim_pelanggan["region_terakhir"] = dim_pelanggan[
        "negara_bagian_terakhir"].map(REGION_MAP).fillna("Tidak diketahui")
    dim_pelanggan["jumlah_pesanan"] = dim_pelanggan["jumlah_pesanan"].fillna(0).astype(int)
    dim_pelanggan = dim_pelanggan.sort_values("customer_unique_id").reset_index(drop=True)
    dim_pelanggan.insert(0, "pelanggan_key", range(1, len(dim_pelanggan) + 1))
    dim_pelanggan = dim_pelanggan[[
        "pelanggan_key", "customer_unique_id", "customer_id_pertama",
        "kota_terakhir", "negara_bagian_terakhir", "kode_pos_terakhir",
        "region_terakhir", "pembelian_pertama", "pembelian_terakhir", "jumlah_pesanan",
    ]]

    # ---------- dim_produk ----------
    prod = products.merge(translation, on="product_category_name", how="left")
    prod["kategori_en"] = prod["product_category_name_english"].fillna("Tanpa kategori")
    missing_en = prod.kategori_en.eq("Tanpa kategori") & prod.product_category_name.notna()
    prod.loc[missing_en, "kategori_en"] = prod.loc[missing_en, "product_category_name"]
    dim_produk = pd.DataFrame({
        "product_id": prod["product_id"],
        "kategori_pt": prod["product_category_name"],
        "kategori_en": prod["kategori_en"],
        "berat_g": prod["product_weight_g"],
        "panjang_cm": prod["product_length_cm"],
        "tinggi_cm": prod["product_height_cm"],
        "lebar_cm": prod["product_width_cm"],
        "foto_qty": prod["product_photos_qty"],
        "nama_panjang": prod["product_name_lenght"],
        "deskripsi_panjang": prod["product_description_lenght"],
        "kategori_null": prod["product_category_name"].isna().astype(int),
    }).sort_values("product_id").reset_index(drop=True)
    dim_produk.insert(0, "produk_key", range(1, len(dim_produk) + 1))

    # ---------- dim_seller ----------
    dim_seller = sellers.copy()
    dim_seller["kode_pos"] = zip5(dim_seller["seller_zip_code_prefix"])
    dim_seller["region"] = dim_seller["seller_state"].map(REGION_MAP).fillna("Tidak diketahui")
    dim_seller = dim_seller.rename(columns={
        "seller_city": "kota", "seller_state": "negara_bagian",
    })
    dim_seller = dim_seller[["seller_id", "kode_pos", "kota", "negara_bagian", "region"]]
    dim_seller = dim_seller.sort_values("seller_id").reset_index(drop=True)
    dim_seller.insert(0, "seller_key", range(1, len(dim_seller) + 1))

    # ---------- dim_lokasi ----------
    geo = geo.rename(columns={"geolocation_zip_code_prefix": "kode_pos"})
    geo["kode_pos"] = zip5(geo["kode_pos"])
    geo_agg = geo.groupby("kode_pos", as_index=False).agg(
        kota=("geolocation_city", "first"),
        negara_bagian=("geolocation_state", "first"),
        lat=("geolocation_lat", "median"),
        lng=("geolocation_lng", "median"),
        jumlah_titik=("geolocation_lat", "size"),
    )
    cust_loc = customers.assign(kode_pos=zip5(customers["customer_zip_code_prefix"])).groupby(
        "kode_pos", as_index=False).agg(kota_cust=("customer_city", "first"),
                                        negara_cust=("customer_state", "first"))
    seller_loc = sellers.assign(kode_pos=zip5(sellers["seller_zip_code_prefix"])).groupby(
        "kode_pos", as_index=False).agg(kota_sell=("seller_city", "first"),
                                        negara_sell=("seller_state", "first"))
    universe = pd.DataFrame({"kode_pos": sorted(
        set(geo_agg.kode_pos) | set(cust_loc.kode_pos) | set(seller_loc.kode_pos))})
    dim_lokasi = universe.merge(geo_agg, on="kode_pos", how="left")
    dim_lokasi = dim_lokasi.merge(cust_loc, on="kode_pos", how="left")
    dim_lokasi = dim_lokasi.merge(seller_loc, on="kode_pos", how="left")
    dim_lokasi["kota"] = dim_lokasi["kota"].fillna(dim_lokasi["kota_cust"]).fillna(
        dim_lokasi["kota_sell"])
    dim_lokasi["negara_bagian"] = dim_lokasi["negara_bagian"].fillna(
        dim_lokasi["negara_cust"]).fillna(dim_lokasi["negara_sell"])
    dim_lokasi["region"] = dim_lokasi["negara_bagian"].map(REGION_MAP).fillna("Tidak diketahui")
    dim_lokasi["jumlah_titik"] = dim_lokasi["jumlah_titik"].fillna(0).astype(int)
    dim_lokasi = dim_lokasi[["kode_pos", "kota", "negara_bagian", "region", "lat", "lng",
                             "jumlah_titik"]].sort_values("kode_pos").reset_index(drop=True)
    dim_lokasi.insert(0, "lokasi_key", range(1, len(dim_lokasi) + 1))

    # ---------- dim_pembayaran ----------
    pay = src["payments"].copy()
    pay["installment_bucket"] = pd.cut(
        pay["payment_installments"], bins=[-1, 1, 3, 6, 12, 999],
        labels=["1x", "2-3x", "4-6x", "7-12x", ">12x"],
    )
    dim_pembayaran = pay[["payment_type", "installment_bucket"]].drop_duplicates()
    dim_pembayaran["installment_bucket"] = dim_pembayaran["installment_bucket"].astype(str)
    dim_pembayaran = dim_pembayaran.sort_values(
        ["payment_type", "installment_bucket"]).reset_index(drop=True)
    dim_pembayaran["is_cicilan"] = (dim_pembayaran.installment_bucket != "1x").astype(int)
    dim_pembayaran["deskripsi"] = (
        dim_pembayaran.payment_type.str.replace("_", " ").str.title()
        + " — " + dim_pembayaran.installment_bucket
    )
    dim_pembayaran.insert(0, "pembayaran_key", range(1, len(dim_pembayaran) + 1))
    dim_pembayaran = dim_pembayaran[[
        "pembayaran_key", "payment_type", "installment_bucket", "is_cicilan", "deskripsi"]]

    return dict(dim_waktu=dim_waktu, dim_status=dim_status, dim_pelanggan=dim_pelanggan,
                dim_produk=dim_produk, dim_seller=dim_seller, dim_lokasi=dim_lokasi,
                dim_pembayaran=dim_pembayaran)


def build_facts(src: dict[str, pd.DataFrame],
                dims: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    orders, items, payments, reviews, customers = (
        src["orders"], src["items"], src["payments"], src["reviews"], src["customers"])
    sellers = src["sellers"]

    cust = customers.copy()
    cust["kode_pos"] = zip5(cust["customer_zip_code_prefix"])
    sell = sellers.copy()
    sell["kode_pos"] = zip5(sell["seller_zip_code_prefix"])

    cust_key = dims["dim_pelanggan"].set_index("customer_unique_id")["pelanggan_key"]
    prod_key = dims["dim_produk"].set_index("product_id")["produk_key"]
    seller_key = dims["dim_seller"].set_index("seller_id")["seller_key"]
    loc_key = dims["dim_lokasi"].set_index("kode_pos")["lokasi_key"]
    status_key = dims["dim_status"].set_index("order_status")["status_key"]

    # ---------- fact_penjualan ----------
    f = items.merge(
        orders[["order_id", "customer_id", "order_status", "order_purchase_timestamp"]],
        on="order_id", how="left", validate="many_to_one",
    ).merge(
        cust[["customer_id", "customer_unique_id", "kode_pos"]].rename(
            columns={"kode_pos": "kode_pos_pelanggan"}),
        on="customer_id", how="left", validate="many_to_one",
    ).merge(
        sell[["seller_id", "kode_pos"]].rename(columns={"kode_pos": "kode_pos_seller"}),
        on="seller_id", how="left", validate="many_to_one",
    )
    f["pelanggan_key"] = f.customer_unique_id.map(cust_key)
    f["produk_key"] = f.product_id.map(prod_key)
    f["seller_key"] = f.seller_id.map(seller_key)
    f["lokasi_pelanggan_key"] = f.kode_pos_pelanggan.map(loc_key)
    f["lokasi_seller_key"] = f.kode_pos_seller.map(loc_key)
    f["status_key"] = f.order_status.map(status_key)
    f["waktu_key"] = date_key(f.order_purchase_timestamp)
    f["batas_kirim_key"] = date_key(f.shipping_limit_date)
    f["harga"] = f.price.astype(float)
    f["ongkir"] = f.freight_value.astype(float)
    f["kuantitas"] = 1
    f["nilai_total"] = f.harga + f.ongkir
    fact_penjualan = f[[
        "order_id", "order_item_id", "waktu_key", "batas_kirim_key", "pelanggan_key",
        "produk_key", "seller_key", "lokasi_pelanggan_key", "lokasi_seller_key",
        "status_key", "harga", "ongkir", "kuantitas", "nilai_total",
    ]].copy()
    fact_penjualan.insert(0, "penjualan_key", range(1, len(fact_penjualan) + 1))

    # ---------- fact_pesanan ----------
    item_agg = items.groupby("order_id", as_index=False).agg(
        jumlah_item=("order_item_id", "size"),
        is_multi_seller=("seller_id", lambda s: int(s.nunique() > 1)),
    )
    pay_agg = payments.groupby("order_id", as_index=False).agg(
        total_bayar=("payment_value", "sum"),
        jumlah_pembayaran=("payment_sequential", "size"),
        max_cicilan=("payment_installments", "max"),
    )
    reviews = reviews.copy()
    reviews["ada_komentar_row"] = reviews[
        ["review_comment_title", "review_comment_message"]].notna().any(axis=1).astype(int)
    rev_agg = reviews.groupby("order_id", as_index=False).agg(
        skor_ulasan_rata=("review_score", "mean"),
        jumlah_ulasan=("review_id", "size"),
        ada_komentar=("ada_komentar_row", "max"),
    )

    o = orders.merge(
        cust[["customer_id", "customer_unique_id", "kode_pos"]].rename(
            columns={"kode_pos": "kode_pos_pelanggan"}),
        on="customer_id", how="left", validate="many_to_one",
    ).merge(item_agg, on="order_id", how="left").merge(
        pay_agg, on="order_id", how="left").merge(rev_agg, on="order_id", how="left")
    o["pelanggan_key"] = o.customer_unique_id.map(cust_key)
    o["status_key"] = o.order_status.map(status_key)
    o["lokasi_pelanggan_key"] = o.kode_pos_pelanggan.map(loc_key)
    for col, src_col in [("waktu_pesan_key", "order_purchase_timestamp"),
                         ("waktu_disetujui_key", "order_approved_at"),
                         ("waktu_kirim_key", "order_delivered_carrier_date"),
                         ("waktu_tiba_key", "order_delivered_customer_date"),
                         ("waktu_estimasi_key", "order_estimated_delivery_date")]:
        o[col] = date_key(o[src_col])
    pesan = o.order_purchase_timestamp.dt.normalize()
    tiba = o.order_delivered_customer_date.dt.normalize()
    est = o.order_estimated_delivery_date.dt.normalize()
    o["hari_pengiriman"] = (tiba - pesan).dt.days
    o["selisih_estimasi_hari"] = (tiba - est).dt.days
    o["hari_terlambat"] = o.selisih_estimasi_hari.clip(lower=0)
    mask = tiba.notna()
    late = pd.Series(pd.NA, index=o.index, dtype="Int64")
    ontime = pd.Series(pd.NA, index=o.index, dtype="Int64")
    late.loc[mask] = (tiba.loc[mask] > est.loc[mask]).astype(int)
    ontime.loc[mask] = (tiba.loc[mask] <= est.loc[mask]).astype(int)
    o["is_terlambat"] = late
    o["is_tepat_waktu"] = ontime
    for col in ["jumlah_item", "jumlah_pembayaran", "max_cicilan", "jumlah_ulasan",
                "ada_komentar", "is_multi_seller"]:
        o[col] = o[col].fillna(0).astype(int)
    o["waktu_pesan_ts"] = o["order_purchase_timestamp"]
    fact_pesanan = o[[
        "order_id", "waktu_pesan_ts", "waktu_pesan_key", "waktu_disetujui_key",
        "waktu_kirim_key", "waktu_tiba_key", "waktu_estimasi_key", "pelanggan_key",
        "status_key", "lokasi_pelanggan_key", "hari_pengiriman",
        "selisih_estimasi_hari", "hari_terlambat", "is_terlambat", "is_tepat_waktu",
        "jumlah_item", "total_bayar", "jumlah_pembayaran", "max_cicilan",
        "skor_ulasan_rata", "jumlah_ulasan", "ada_komentar", "is_multi_seller",
    ]].copy()
    fact_pesanan.insert(0, "pesanan_key", range(1, len(fact_pesanan) + 1))

    # ---------- fact_pembayaran ----------
    p = payments.merge(
        orders[["order_id", "customer_id", "order_purchase_timestamp"]],
        on="order_id", how="left", validate="many_to_one",
    ).merge(
        cust[["customer_id", "customer_unique_id"]], on="customer_id", how="left",
        validate="many_to_one",
    )
    p["installment_bucket"] = pd.cut(
        p.payment_installments, bins=[-1, 1, 3, 6, 12, 999],
        labels=["1x", "2-3x", "4-6x", "7-12x", ">12x"],
    ).astype(str)
    p = p.merge(
        dims["dim_pembayaran"][["payment_type", "installment_bucket", "pembayaran_key"]],
        on=["payment_type", "installment_bucket"], how="left", validate="many_to_one",
    )
    p["waktu_key"] = date_key(p.order_purchase_timestamp)
    p["pelanggan_key"] = p.customer_unique_id.map(cust_key)
    p = p.rename(columns={"payment_value": "nilai_bayar",
                          "payment_installments": "cicilan"})
    fact_pembayaran = p[[
        "order_id", "payment_sequential", "waktu_key", "pelanggan_key",
        "pembayaran_key", "nilai_bayar", "cicilan",
    ]].copy()
    fact_pembayaran.insert(0, "pembayaran_fakta_key", range(1, len(fact_pembayaran) + 1))

    # ---------- fact_ulasan ----------
    r = reviews.merge(
        orders[["order_id", "customer_id", "order_purchase_timestamp"]],
        on="order_id", how="left", validate="many_to_one",
    ).merge(
        cust[["customer_id", "customer_unique_id"]], on="customer_id", how="left",
        validate="many_to_one",
    )
    r["waktu_ulasan_key"] = date_key(r.review_creation_date)
    r["pelanggan_key"] = r.customer_unique_id.map(cust_key)
    r["skor"] = r.review_score.astype(int)
    r["ada_judul"] = r.review_comment_title.notna().astype(int)
    r["ada_komentar"] = r.review_comment_message.notna().astype(int)
    r["lama_respons_hari"] = (
        r.review_answer_timestamp - r.review_creation_date).dt.days
    fact_ulasan = r[[
        "review_id", "order_id", "waktu_ulasan_key", "pelanggan_key", "skor",
        "ada_judul", "ada_komentar", "lama_respons_hari",
    ]].copy()
    fact_ulasan.insert(0, "ulasan_key", range(1, len(fact_ulasan) + 1))

    return dict(fact_penjualan=fact_penjualan, fact_pesanan=fact_pesanan,
                fact_pembayaran=fact_pembayaran, fact_ulasan=fact_ulasan)


def build_target(src: dict[str, pd.DataFrame],
                 dims: dict[str, pd.DataFrame],
                 facts: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Target bergulir: 1,05 x rata-rata realisasi 3 bulan sebelumnya."""
    fp = facts["fact_penjualan"]
    fs = dims["dim_status"].set_index("status_key")
    fw = dims["dim_waktu"].set_index("waktu_key")
    x = fp.copy()
    x["is_delivered"] = x.status_key.map(fs.is_delivered)
    x = x[x.is_delivered.eq(1)]
    x["tahun_bulan"] = x.waktu_key.map(fw.tahun_bulan)
    x = x[(x.tahun_bulan >= "2017-01") & (x.tahun_bulan <= "2018-08")]
    monthly = x.groupby("tahun_bulan", as_index=False).harga.sum().rename(
        columns={"harga": "pendapatan"})

    months = pd.period_range("2017-01", "2018-08", freq="M").astype(str)
    s = monthly.set_index("tahun_bulan").reindex(months, fill_value=0.0)["pendapatan"]
    total_target = (s.shift(1).rolling(3).mean() * 1.05).round(-3)
    total_target = total_target[total_target.notna()]

    # target per kategori, dinormalisasi ke total
    cat = x.merge(dims["dim_produk"][["produk_key", "kategori_en"]],
                  on="produk_key", how="left")
    cat_m = cat.pivot_table(index="tahun_bulan", columns="kategori_en",
                            values="harga", aggfunc="sum").reindex(months).fillna(0.0)
    cat_target = cat_m.shift(1).rolling(3).mean() * 1.05
    rows = []
    for month, tgt in total_target.items():
        ct = cat_target.loc[month]
        ssum = ct.sum()
        if ssum > 0:
            ct = ct * (tgt / ssum)
        ct = ct.round(-3)
        rows.append({"periode": month, "kategori": "ALL",
                     "target_revenue": float(tgt)})
        for k, v in ct.items():
            if v > 0:
                rows.append({"periode": month, "kategori": k,
                             "target_revenue": float(v)})
    target = pd.DataFrame(rows)
    target["metode"] = "rolling_3m_x1.05"
    target["versi"] = "2026-12-19"
    return target


def load_warehouse(tables: dict[str, pd.DataFrame]) -> None:
    DATA.mkdir(exist_ok=True)
    with sqlite3.connect(DB) as conn:
        for name, df in tables.items():
            df.to_sql(name, conn, if_exists="replace", index=False)
        indexes = [
            ("fact_penjualan", "waktu_key"), ("fact_penjualan", "pelanggan_key"),
            ("fact_penjualan", "produk_key"), ("fact_penjualan", "seller_key"),
            ("fact_penjualan", "status_key"),
            ("fact_pesanan", "order_id"), ("fact_pesanan", "waktu_pesan_key"),
            ("fact_pesanan", "pelanggan_key"), ("fact_pesanan", "status_key"),
            ("fact_pembayaran", "order_id"), ("fact_pembayaran", "pelanggan_key"),
            ("fact_ulasan", "order_id"), ("fact_ulasan", "pelanggan_key"),
        ]
        for table, col in indexes:
            conn.execute(f"CREATE INDEX IF NOT EXISTS idx_{table}_{col} "
                         f"ON {table}({col})")
        conn.commit()


def validate(src: dict[str, pd.DataFrame], tables: dict[str, pd.DataFrame]) -> dict:
    with sqlite3.connect(DB) as conn:
        counts = {name: int(pd.read_sql_query(
            f"SELECT COUNT(*) AS n FROM {name}", conn).iloc[0, 0])
            for name in tables}
        orphans = {}
        checks = {
            "fact_penjualan.pelanggan_key->dim_pelanggan": (
                "SELECT COUNT(*) FROM fact_penjualan f LEFT JOIN dim_pelanggan d "
                "ON f.pelanggan_key=d.pelanggan_key WHERE d.pelanggan_key IS NULL"),
            "fact_penjualan.produk_key->dim_produk": (
                "SELECT COUNT(*) FROM fact_penjualan f LEFT JOIN dim_produk d "
                "ON f.produk_key=d.produk_key WHERE d.produk_key IS NULL"),
            "fact_penjualan.seller_key->dim_seller": (
                "SELECT COUNT(*) FROM fact_penjualan f LEFT JOIN dim_seller d "
                "ON f.seller_key=d.seller_key WHERE d.seller_key IS NULL"),
            "fact_penjualan.waktu_key->dim_waktu": (
                "SELECT COUNT(*) FROM fact_penjualan f LEFT JOIN dim_waktu d "
                "ON f.waktu_key=d.waktu_key WHERE d.waktu_key IS NULL"),
            "fact_pesanan.pelanggan_key->dim_pelanggan": (
                "SELECT COUNT(*) FROM fact_pesanan f LEFT JOIN dim_pelanggan d "
                "ON f.pelanggan_key=d.pelanggan_key WHERE d.pelanggan_key IS NULL"),
            "fact_pembayaran.pembayaran_key->dim_pembayaran": (
                "SELECT COUNT(*) FROM fact_pembayaran f LEFT JOIN dim_pembayaran d "
                "ON f.pembayaran_key=d.pembayaran_key WHERE d.pembayaran_key IS NULL"),
            "fact_ulasan.order_id->fact_pesanan": (
                "SELECT COUNT(*) FROM fact_ulasan f LEFT JOIN fact_pesanan d "
                "ON f.order_id=d.order_id WHERE d.order_id IS NULL"),
        }
        for name, q in checks.items():
            orphans[name] = int(pd.read_sql_query(q, conn).iloc[0, 0])

        revenue_all = float(pd.read_sql_query(
            "SELECT COALESCE(SUM(f.harga),0) AS rev FROM fact_penjualan f "
            "JOIN dim_status s ON f.status_key=s.status_key WHERE s.is_delivered=1",
            conn).iloc[0, 0])
        revenue_period = float(pd.read_sql_query(
            "SELECT COALESCE(SUM(f.harga),0) AS rev FROM fact_penjualan f "
            "JOIN dim_status s ON f.status_key=s.status_key "
            "WHERE s.is_delivered=1 AND f.waktu_key BETWEEN 20170101 AND 20180831",
            conn).iloc[0, 0])
        date_range = pd.read_sql_query(
            "SELECT MIN(tanggal) AS min_tanggal, MAX(tanggal) AS max_tanggal "
            "FROM dim_waktu", conn).iloc[0].to_dict()

    source_counts = {k: int(len(v)) for k, v in src.items()}
    report = {
        "source_counts": source_counts,
        "warehouse_counts": counts,
        "orphans": orphans,
        "revenue_delivered_all": round(revenue_all, 2),
        "revenue_delivered_period": round(revenue_period, 2),
        "date_range_dim_waktu": {k: str(v) for k, v in date_range.items()},
        "nulls": {
            "orders_delivered_date": int(src["orders"].order_delivered_customer_date.isna().sum()),
            "products_category": int(src["products"].product_category_name.isna().sum()),
            "payments_missing_orders": int(len(src["orders"]) - src["payments"].order_id.nunique()),
            "items_missing_orders": int(len(src["orders"]) - src["items"].order_id.nunique()),
        },
        "duplicates": {
            "review_id_rows": int(src["reviews"].review_id.duplicated().sum()),
            "review_composite_rows": int(src["reviews"].duplicated(
                ["review_id", "order_id"]).sum()),
            "orders": int(src["orders"].order_id.duplicated().sum()),
        },
    }
    return report


def main() -> None:
    print("1/5 extract...")
    src = read_sources()
    print("2/5 dimensi...")
    dims = build_dimensions(src)
    print("3/5 fakta...")
    facts = build_facts(src, dims)
    print("4/5 target...")
    target = build_target(src, dims, facts)
    tables = {**dims, **facts, "target_penjualan": target}
    print("5/5 load + validasi...")
    load_warehouse(tables)
    target.to_csv(TARGET_CSV, index=False)
    report = validate(src, tables)
    DATA.mkdir(exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    print("\nSelesai.")
    for name, df in tables.items():
        print(f"  {name:20s} {len(df):>8,} baris")
    print(f"\n  revenue delivered (semua)  : R$ {report['revenue_delivered_all']:,.2f}")
    print(f"  revenue delivered (periode): R$ {report['revenue_delivered_period']:,.2f}")
    print(f"  orphan key                 : {sum(report['orphans'].values())}")
    print(f"  DB                         : {DB}")
    print(f"  target                     : {TARGET_CSV}")
    print(f"  laporan validasi           : {REPORT}")


if __name__ == "__main__":
    main()
