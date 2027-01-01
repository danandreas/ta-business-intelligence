from __future__ import annotations

import datetime as dt

import streamlit as st

import auth
import data as dat
import views
from format import month_label

st.set_page_config(
    page_title="Nusa Market — Dashboard BI",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
      #MainMenu, footer, [data-testid="stMainMenu"],
      [data-testid="stToolbarActions"], [data-testid="stStatusWidget"],
      [data-testid="stDecoration"] {visibility: hidden; display: none;}
      .block-container {padding-top: 1.6rem; padding-bottom: 2rem;}
      [data-testid="stMetricValue"] {font-size: 1.45rem;}
      [data-testid="stMetricLabel"] {font-size: 0.82rem;}
    </style>
    """,
    unsafe_allow_html=True,
)

auth.require_login()

with st.spinner("Memuat warehouse..."):
    data = dat.load_data()

st.sidebar.title("Nusa Market")
st.sidebar.caption("Business Intelligence · Olist")
st.sidebar.markdown(f"Masuk sebagai **{st.session_state.get('username', 'pengguna')}**")

months = data["months"]
if not months:
    st.error("Warehouse kosong. Jalankan `python etl/etl_pipeline.py` terlebih dahulu.")
    st.stop()

default_start = "2018-01" if "2018-01" in months else months[0]
start, end = st.sidebar.select_slider(
    "Periode",
    options=months,
    value=(default_start, months[-1]),
    format_func=month_label,
)
st.sidebar.caption("Default 2018; geser untuk melihat 2017–2018.")
regions = st.sidebar.multiselect(
    "Wilayah", options=data["regions"], default=data["regions"],
    help="Kosongkan untuk semua wilayah.",
)
categories = st.sidebar.multiselect(
    "Kategori", options=data["categories"], default=[],
    placeholder="Semua kategori",
    help="Kosongkan untuk semua kategori.",
)

st.sidebar.divider()
page = st.sidebar.radio(
    "Halaman",
    ["Ringkasan Eksekutif", "Penjualan", "Pelanggan", "Operasional"],
)
st.sidebar.divider()
if st.sidebar.button("Keluar", width="stretch"):
    st.session_state.clear()
    st.rerun()

try:
    mtime = dt.datetime.fromtimestamp(dat.DB.stat().st_mtime)
    st.sidebar.caption(f"Database deploy diperbarui: {mtime:%d %b %Y %H:%M}")
except FileNotFoundError:
    st.sidebar.caption("File warehouse belum tersedia.")

s, o, pay = dat.filter_data(data, start, end, regions, categories)
prev_start, prev_end = dat.previous_period(start, end)
prev_s, prev_o, _ = dat.filter_data(data, start=prev_start, end=prev_end,
                                    regions=regions, categories=categories)
# Pembanding hanya dipakai bila periode sebelumnya tercakup data 2017+.
prev_valid = prev_start >= "2017-01"
if not prev_valid:
    prev_s = s.iloc[0:0].copy()
    prev_o = o.iloc[0:0].copy()

st.title("Nusa Market — Business Intelligence")
st.caption("Kinerja penjualan, retensi pelanggan, dan operasional · "
           "basis pesanan delivered")

ctx = {
    "data": data, "s": s, "o": o, "pay": pay,
    "prev_s": prev_s, "prev_o": prev_o,
    "start": start, "end": end,
    "prev_start": prev_start, "prev_end": prev_end,
    "prev_valid": prev_valid,
    "categories": categories, "regions": regions,
}

if page == "Ringkasan Eksekutif":
    views.page_executive(ctx)
elif page == "Penjualan":
    views.page_sales(ctx)
elif page == "Pelanggan":
    views.page_customers(ctx)
else:
    views.page_operations(ctx)

st.divider()
st.caption("Sumber: Brazilian E-Commerce Public Dataset by Olist (2016–2018). "
           "Periode analisis: Jan 2017–Agt 2018. Target penjualan bersifat simulasi.")
