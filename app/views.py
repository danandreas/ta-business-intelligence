from __future__ import annotations

import numpy as np
import pandas as pd
import streamlit as st

import charts
import data as dat
from format import delta_pct, idn, month_label, pct, pp, rp, short_id


def _delta_pp(current: float, previous: float) -> str | None:
    if pd.isna(previous) or previous == 0:
        return None
    return pp(current - previous)


def _delta_abs(current: float, previous: float, digits: int = 2) -> str | None:
    if pd.isna(previous) or previous == 0:
        return None
    return f"{current - previous:+.{digits}f}".replace(".", ",")


def _chg(current: float, previous: float) -> float | None:
    """Perubahan relatif dalam persen; None bila tidak dapat dibandingkan."""
    if previous is None or pd.isna(previous) or previous == 0 or pd.isna(current):
        return None
    return (current / previous - 1) * 100


def _direction(delta: float | None, flat: float = 0.5) -> str:
    """Frasa arah perubahan untuk judul yang menyatakan pesan."""
    if delta is None or pd.isna(delta):
        return "belum bisa dibandingkan"
    if delta > flat:
        return f"naik {pct(abs(delta))}"
    if delta < -flat:
        return f"turun {pct(abs(delta))}"
    return "relatif datar"


def _chart_title(text: str) -> None:
    st.markdown(f"**{text}**")


def _chart_note(text: str) -> None:
    st.caption(text)


def _pay_label(value: str) -> str:
    return str(value).replace("_", " ").title()


def kpi_cards(items: list[tuple[str, str, str | None]]) -> None:
    cols = st.columns(len(items))
    for col, (label, value, delta) in zip(cols, items):
        with col:
            st.metric(label, value, delta=delta)


def _period_caption(start: str, end: str, prev_start: str, prev_end: str,
                    categories: list[str], prev_valid: bool = True) -> None:
    kat = "Semua kategori" if not categories else (
        f"{len(categories)} kategori dipilih" if len(categories) > 3
        else ", ".join(categories))
    pembanding = (f"pembanding {month_label(prev_start)} – {month_label(prev_end)}"
                  if prev_valid else "pembanding tidak tersedia")
    st.caption(
        f"Periode **{month_label(start)} – {month_label(end)}** · {pembanding} · {kat}"
    )


def page_executive(ctx: dict) -> None:
    s, o = ctx["s"], ctx["o"]
    st.subheader("Ringkasan Eksekutif")
    _period_caption(ctx["start"], ctx["end"], ctx["prev_start"],
                    ctx["prev_end"], ctx["categories"], ctx.get("prev_valid", True))
    if s.empty or o.empty:
        st.warning("Tidak ada data pada filter ini.")
        return

    m = dat.compute_metrics(s, o)
    pm = dat.compute_metrics(ctx["prev_s"], ctx["prev_o"])
    kpi_cards([
        ("Pendapatan", rp(m["revenue"]), delta_pct(m["revenue"], pm["revenue"])),
        ("Pesanan", idn(m["orders"], 0), delta_pct(m["orders"], pm["orders"])),
        ("AOV", rp(m["aov"]), delta_pct(m["aov"], pm["aov"])),
        ("Repeat rate", pct(m["repeat"]), _delta_pp(m["repeat"], pm["repeat"])),
        ("On-time", pct(m["on_time"]), _delta_pp(m["on_time"], pm["on_time"])),
        ("Skor ulasan", idn(m["avg_review"], 2), _delta_abs(m["avg_review"], pm["avg_review"])),
    ])
    st.caption("KPI dihitung pada filter aktif; repeat rate bergantung pada panjang periode.")

    monthly = dat.compute_monthly(s, ctx["data"]["target"], ctx["start"],
                                  ctx["end"], ctx["categories"])
    if monthly.empty:
        st.warning("Tidak ada pesanan delivered pada filter ini.")
        return

    full_months = ctx["data"]["months"]
    s_full, _, _ = dat.filter_data(ctx["data"], full_months[0], full_months[-1],
                                   ctx["regions"], ctx["categories"])
    sf = s_full[s_full.is_delivered.eq(1)]
    if not sf.empty:
        yearly = (sf.assign(tahun=sf.tahun_bulan.str[:4])
                  .groupby("tahun", as_index=False)
                  .agg(pendapatan=("harga", "sum"),
                       bulan=("tahun_bulan", "nunique")))
        yearly["rata_rata"] = yearly.pendapatan / yearly.bulan
        year_items: list[tuple[str, str, str | None]] = []
        prev_avg = None
        for row in yearly.itertuples():
            year_items.append(
                (f"Rata-rata bulanan {row.tahun}",
                 rp(row.rata_rata),
                 delta_pct(row.rata_rata, prev_avg) if prev_avg else None))
            prev_avg = row.rata_rata
        kpi_cards(year_items)
        _chart_note(
            f"Rata-rata pendapatan per bulan tiap tahun, dihitung dari seluruh "
            f"periode {month_label(full_months[0])}–{month_label(full_months[-1])} "
            "dengan filter wilayah/kategori aktif (tidak terpengaruh slider "
            "periode). Dataset tidak memuat 2014; perbandingan memakai tahun "
            "yang tersedia.")

    mt = monthly.dropna(subset=["target"])
    if not mt.empty:
        ach = mt.pendapatan.sum() / mt.target.sum() * 100
        st.metric("Pencapaian target (bulan bertarget)", pct(ach),
                  help="Realisasi ÷ target pada bulan yang memiliki target.")
    else:
        ach = float("nan")
        st.info("Target tidak tersedia untuk kombinasi filter ini.")

    last = monthly.iloc[-1]
    prev = monthly.iloc[-2] if len(monthly) >= 2 else None
    d_rev = _chg(last.pendapatan, prev.pendapatan) if prev is not None else None
    d_ord = _chg(last.pesanan, prev.pesanan) if prev is not None else None
    d_aov = _chg(last.aov, prev.aov) if prev is not None else None
    peak = monthly.loc[monthly.pendapatan.idxmax()]
    last_label = month_label(last.tahun_bulan)

    c1, c2 = st.columns(2)
    with c1:
        _chart_title(
            f"Pendapatan {_direction(d_rev)} di {last_label}; "
            f"puncak {month_label(peak.tahun_bulan)} ({rp(peak.pendapatan)})")
        st.plotly_chart(charts.revenue_trend(monthly), width="stretch")
        if d_rev is not None and d_rev < -0.5:
            _chart_note("Tren melemah: tahan belanja stok kategori besar dan "
                        "alihkan anggaran ke program retensi pelanggan berulang.")
        else:
            _chart_note("Tren positif: amankan stok kategori utama dan kapasitas "
                        "gudang sebelum musim puncak berikutnya.")
    with c2:
        _chart_title(
            f"Pesanan {_direction(d_ord)} ({idn(last.pesanan, 0)}) di {last_label}; "
            f"AOV {_direction(d_aov)}")
        st.plotly_chart(charts.orders_trend(monthly), width="stretch")
        if d_aov is None or abs(d_aov) < 2:
            _chart_note("Perubahan pendapatan berasal dari volume pesanan, bukan nilai "
                        "keranjang — kendali pertumbuhan ada di akuisisi dan retensi.")
        else:
            _chart_note("Nilai keranjang ikut bergerak — tinjau harga dan bundling "
                        "sebelum menambah anggaran promosi.")

    if not mt.empty:
        worst_m = mt.loc[mt.pencapaian.idxmin()]
        n_ok = int((mt.pencapaian >= 100).sum())
        _chart_title(
            f"Target tercapai di {n_ok} dari {len(mt)} bulan; terlemah "
            f"{month_label(worst_m.tahun_bulan)} ({pct(worst_m.pencapaian)})")
        st.plotly_chart(charts.target_bullet(mt), width="stretch")
        if pd.notna(ach) and ach < 100:
            _chart_note(f"Kesenjangan agregat {pct(100 - ach)} dari target — tutup lewat "
                        f"insentif penjualan di bulan terlemah, bukan diskon menyeluruh.")
        else:
            _chart_note("Target agregat terlampaui; pertahankan momentum dan naikkan "
                        "target kuartal berikutnya secara bertahap.")
    else:
        _chart_title("Realisasi vs target")
        _chart_note("Tidak ada bulan dengan target pada filter ini.")

    st.markdown("#### Peringatan dini")
    sla = dat.compute_sla(o)
    a1, a2 = st.columns(2)
    with a1:
        if sla.empty:
            _chart_title("Wilayah dengan on-time terendah")
            st.caption("Tidak ada data pengiriman.")
        else:
            d = sla[sla.pesanan >= 100].head(5).copy()
            if d.empty:
                _chart_title("Wilayah dengan on-time terendah")
                st.caption("Belum ada wilayah dengan minimal 100 pesanan.")
            else:
                worst = d.iloc[0]
                _chart_title(
                    f"{worst.negara_bagian} on-time {pct(worst.on_time)} — "
                    f"terendah, rata-rata periode {pct(m['on_time'])}")
                d["on_time"] = d.on_time.map(lambda v: pct(v))
                d["late_days"] = d.late_days.map(lambda v: idn(v, 1))
                d["skor"] = d.skor.map(lambda v: idn(v, 2))
                d = d.rename(columns={"negara_bagian": "Wilayah", "pesanan": "Pesanan",
                                      "on_time": "On-time", "late_days": "Hari terlambat",
                                      "skor": "Ulasan"})
                st.dataframe(d[["Wilayah", "Pesanan", "On-time", "Hari terlambat",
                                "Ulasan"]], width="stretch", hide_index=True)
                _chart_note(f"Prioritaskan negosiasi SLA dan mitra kurir di "
                            f"{worst.negara_bagian}; evaluasi mingguan sampai on-time "
                            f"mendekati rata-rata.")
    with a2:
        cur = dat.compute_category(s)
        prev_cat = dat.compute_category(ctx["prev_s"])
        if prev_cat.empty or cur.empty:
            _chart_title("Kategori dengan penurunan terbesar")
            st.caption("Pembanding tidak tersedia.")
        else:
            comp = cur[["kategori_en", "pendapatan"]].merge(
                prev_cat[["kategori_en", "pendapatan"]], on="kategori_en",
                suffixes=("_kini", "_lalu"))
            comp["delta"] = (comp.pendapatan_kini / comp.pendapatan_lalu - 1) * 100
            comp = comp.sort_values("delta").head(5).copy()
            worst_cat = comp.iloc[0]
            _chart_title(f"{charts.cat_label(worst_cat.kategori_en)} turun "
                         f"{pct(abs(worst_cat.delta))} vs pembanding — terbesar")
            comp["Perubahan"] = comp.delta.map(lambda v: f"{v:+.1f}%".replace(".", ","))
            comp["Pendapatan"] = comp.pendapatan_kini.map(rp)
            comp["Kategori"] = comp.kategori_en.map(charts.cat_label)
            st.dataframe(comp[["Kategori", "Pendapatan", "Perubahan"]],
                         width="stretch", hide_index=True)
            _chart_note("Tinjau stok, harga, dan visibilitas kategori ini; penurunan "
                        "di atas 10% perlu rencana pemulihan 30 hari.")


def page_sales(ctx: dict) -> None:
    s, o = ctx["s"], ctx["o"]
    st.subheader("Penjualan")
    _period_caption(ctx["start"], ctx["end"], ctx["prev_start"],
                    ctx["prev_end"], ctx["categories"], ctx.get("prev_valid", True))
    if s.empty:
        st.warning("Tidak ada data pada filter ini.")
        return

    sd = s[s.is_delivered.eq(1)]
    if sd.empty:
        st.warning("Tidak ada pesanan delivered pada filter ini.")
        return
    m = dat.compute_metrics(s, o)
    nilai_ongkir = sd.harga.sum() + sd.ongkir.sum()
    ongkir_share = (sd.ongkir.sum() / nilai_ongkir * 100) if nilai_ongkir else np.nan
    kpi_cards([
        ("Pendapatan", rp(m["revenue"]), None),
        ("Pesanan", idn(m["orders"], 0), None),
        ("AOV", rp(m["aov"]), None),
        ("Item terjual", idn(m["items"], 0), None),
        ("Rasio ongkir", pct(ongkir_share), None),
    ])
    _chart_note(f"Ongkir menyerap {pct(ongkir_share)} dari nilai barang + ongkir — "
                "tekan biaya ini lewat konsolidasi pengiriman dan minimum belanja "
                "gratis ongkir.")

    monthly = dat.compute_monthly(s, ctx["data"]["target"], ctx["start"],
                                  ctx["end"], ctx["categories"])
    last = monthly.iloc[-1]
    prev = monthly.iloc[-2] if len(monthly) >= 2 else None
    d_rev = _chg(last.pendapatan, prev.pendapatan) if prev is not None else None
    d_ord = _chg(last.pesanan, prev.pesanan) if prev is not None else None
    last_label = month_label(last.tahun_bulan)

    c1, c2 = st.columns(2)
    with c1:
        _chart_title(f"Pendapatan {_direction(d_rev)} di {last_label}; rata-rata "
                     f"{rp(monthly.pendapatan.mean())} per bulan")
        st.plotly_chart(charts.revenue_trend(monthly), width="stretch")
        if d_rev is not None and d_rev < -0.5:
            _chart_note("Bila pelemahan berlanjut dua bulan, jadwalkan promosi "
                        "terarah pada kategori dan wilayah bertumbuh, bukan diskon umum.")
        else:
            _chart_note("Pertumbuhan pendapatan sedang berjalan; kunci pasokan "
                        "kategori penyumbang terbesar agar tidak kehabisan stok.")
    with c2:
        _chart_title(f"Pesanan {_direction(d_ord)} di {last_label}; rata-rata "
                     f"{idn(monthly.pesanan.mean(), 0)} pesanan per bulan")
        st.plotly_chart(charts.orders_trend(monthly), width="stretch")
        peak_ord = monthly.loc[monthly.pesanan.idxmax()]
        _chart_note(f"Puncak pesanan {month_label(peak_ord.tahun_bulan)} — siapkan "
                    "kapasitas gudang dan kurir satu bulan sebelum bulan tersebut.")

    cat = dat.compute_category(s)
    reg = dat.compute_region(s)
    c1, c2 = st.columns(2)
    with c1:
        top_cat = cat.iloc[0]
        n80 = int((cat.pangsa.cumsum() < 80).sum()) + 1
        _chart_title(f"{charts.cat_label(top_cat.kategori_en)} terbesar "
                     f"({pct(top_cat.pangsa)}); {n80} dari {len(cat)} kategori "
                     "= 80% pendapatan")
        st.plotly_chart(charts.category_bar(cat), width="stretch")
        _chart_note(f"Fokus stok, ketersediaan, dan promosi pada {n80} kategori ini; "
                    "kategori sisanya dijaga tanpa tambahan anggaran.")
    with c2:
        top_reg = reg.iloc[0]
        top3 = reg.pangsa.head(3).sum()
        aov_top = reg.head(10).sort_values("aov", ascending=False).iloc[0]
        _chart_title(f"{top_reg.negara_bagian} = {pct(top_reg.pangsa)} pendapatan; "
                     f"3 wilayah teratas = {pct(top3)}")
        st.plotly_chart(charts.region_bar(reg), width="stretch")
        _chart_note(f"AOV tertinggi di {aov_top.negara_bagian} "
                    f"({rp(aov_top.aov)}) — kampanye bernilai tinggi di wilayah "
                    "utama, perluasan logistik mengikuti tiga wilayah teratas.")

    share, states, cats = dat.compute_region_category(s)
    if not share.empty:
        vals = share.values.astype(float)
        if not np.isnan(vals).all():
            i_state, i_cat = np.unravel_index(np.nanargmax(vals), vals.shape)
            _chart_title(
                f"{charts.cat_label(cats[i_cat])} = {pct(vals[i_state, i_cat])} "
                f"pendapatan {states[i_state]} — bauran paling terkonsentrasi")
        else:
            _chart_title("Bauran kategori per wilayah")
        st.plotly_chart(charts.region_category_heatmap(share, states, cats),
                        width="stretch")
        _chart_note("Wilayah dengan bauran sempit paling rentan; replikasi kategori "
                    "kuat itu ke wilayah lain membuka pertumbuhan tanpa kategori baru.")

    products = dat.compute_products(s)
    prod = products.head(20).copy()
    top20_share = prod.pangsa.sum()
    _chart_title(f"20 produk teratas = {pct(top20_share)} pendapatan — "
                 + ("ketergantungan tinggi pada sedikit produk" if top20_share >= 40
                    else "penjualan tersebar di banyak produk"))
    prod["ID"] = prod.product_id.map(short_id)
    prod["Kategori"] = prod.kategori_en.map(charts.cat_label)
    prod["Pendapatan"] = prod.pendapatan.map(rp)
    prod["Unit"] = prod.unit.map(lambda v: idn(v, 0))
    prod["Pesanan"] = prod.pesanan.map(lambda v: idn(v, 0))
    st.dataframe(prod[["ID", "Kategori", "Pendapatan", "Unit", "Pesanan"]],
                 width="stretch", hide_index=True)
    _chart_note("Ulasan dan ketersediaan 20 produk ini adalah pengungkit penjualan — "
                 "jadikan prioritas kampanye dan pemantauan stok. Nama produk tidak "
                 "tersedia di dataset; ID dipendekkan 8 karakter.")


def page_customers(ctx: dict) -> None:
    s, o = ctx["s"], ctx["o"]
    st.subheader("Pelanggan")
    _period_caption(ctx["start"], ctx["end"], ctx["prev_start"],
                    ctx["prev_end"], ctx["categories"], ctx.get("prev_valid", True))
    if s.empty or o.empty:
        st.warning("Tidak ada data pada filter ini.")
        return

    m = dat.compute_metrics(s, o)
    kpi_cards([
        ("Pelanggan aktif", idn(m["customers"], 0), None),
        ("Repeat rate", pct(m["repeat"]), None),
        ("Frekuensi", idn(m["avg_freq"], 2), None),
        ("Pendapatan berulang", pct(m["returning_rev"]), None),
    ])
    st.caption("Repeat rate dan pendapatan berulang dihitung dalam periode terfilter.")

    rfm = dat.compute_rfm(s, o)
    if rfm.empty:
        st.info("RFM tidak dapat dihitung pada filter ini.")
        return
    seg = rfm.groupby("segmen", as_index=False).agg(
        n=("customer_unique_id", "size"), rev=("monetary", "sum"))
    seg["share_n"] = seg.n / seg.n.sum() * 100
    seg["share_rev"] = seg.rev / seg.rev.sum() * 100
    seg["avg_m"] = seg.rev / seg.n
    order = [x for x in dat.SEGMENT_ORDER if x in set(seg.segmen)]
    seg["ord"] = seg.segmen.map({x: i for i, x in enumerate(order)})
    seg = seg.sort_values("ord")
    top_n = seg.sort_values("share_n", ascending=False).iloc[0]
    top_rev = seg.sort_values("share_rev", ascending=False).iloc[0]

    st.markdown("#### Segmentasi RFM")
    c1, c2 = st.columns(2)
    with c1:
        _chart_title(f"{top_n.segmen} = {pct(top_n.share_n)} pelanggan — segmen terbesar")
        st.plotly_chart(charts.rfm_chart(seg, "share_n", charts.BLUE),
                        width="stretch")
        _chart_note(f"Program loyalitas dan komunikasi massal menyasar {top_n.segmen} "
                    "lebih dulu; perubahan kecil di segmen ini berdampak luas.")
    with c2:
        _chart_title(f"{top_rev.segmen} menyumbang {pct(top_rev.share_rev)} "
                     "pendapatan — konsentrasi omzet tertinggi")
        st.plotly_chart(charts.rfm_chart(seg, "share_rev", charts.ORANGE),
                        width="stretch")
        _chart_note(f"Reaktivasi dan retensi {top_rev.segmen} adalah pengungkit omzet "
                    "terbesar; kehilangan segmen ini langsung menurunkan pendapatan.")
    table = seg.copy()
    table["Pelanggan"] = table.n.map(lambda v: idn(v, 0))
    table["Pangsa pelanggan"] = table.share_n.map(pct)
    table["Pangsa pendapatan"] = table.share_rev.map(pct)
    table["AOV/M"] = table.avg_m.map(rp)
    st.dataframe(table.rename(columns={"segmen": "Segmen"})[
        ["Segmen", "Pelanggan", "Pangsa pelanggan", "Pangsa pendapatan", "AOV/M"]],
        width="stretch", hide_index=True)
    st.caption(f"Snapshot RFM: {rfm.tanggal_terakhir.max().date()} · "
               "F = jumlah pesanan; R = hari sejak pembelian terakhir.")

    st.markdown("#### Retensi")
    cohort = dat.compute_cohort(o)
    if cohort.empty:
        _chart_title("Retensi kohort")
        st.caption("Kohort belum dapat dibentuk pada filter ini.")
    else:
        m1 = cohort.loc[cohort.bulan_ke.eq(1), "retensi"].mean()
        m3 = cohort.loc[cohort.bulan_ke.eq(3), "retensi"].mean()
        if pd.isna(m1):
            _chart_title("Retensi kohort per bulan sejak pembelian pertama")
        else:
            _chart_title(f"Retensi M+1 rata-rata {pct(m1)}; M+3 tinggal {pct(m3)}")
        st.plotly_chart(charts.cohort_heatmap(cohort), width="stretch")
        _chart_note("Pelanggan cepat tidak aktif — program pasca-beli 30 hari "
                    "(voucher, edukasi produk) lebih murah daripada akuisisi baru. "
                    "M+0 = 100% tidak ditampilkan; kohort dengan observasi ≤12 bulan.")

    nr = dat.compute_new_returning(s, o)
    st.markdown("#### Pelanggan baru vs berulang")
    if nr.empty:
        _chart_title("Pelanggan baru vs berulang")
        st.caption("Tidak ada data pembelian.")
    else:
        ret = nr.loc[True] if True in nr.index else None
        new = nr.loc[False] if False in nr.index else None
        if ret is not None and new is not None:
            _chart_title(f"Pelanggan berulang = {pct(ret.porsi_pesanan)} pesanan, "
                         f"{pct(ret.porsi_pendapatan)} pendapatan")
        else:
            _chart_title("Pelanggan baru vs berulang")
        st.plotly_chart(charts.new_returning_chart(nr), width="stretch")
        d = nr.reset_index()
        d["Kelompok"] = d.returning.map({False: "Baru", True: "Berulang"})
        d["Pesanan"] = d.pesanan.map(lambda v: idn(v, 0))
        d["Pendapatan"] = d.pendapatan.map(rp)
        d["AOV"] = d.aov.map(rp)
        d["Porsi pesanan"] = d.porsi_pesanan.map(pct)
        d["Porsi pendapatan"] = d.porsi_pendapatan.map(pct)
        st.dataframe(d[["Kelompok", "Pesanan", "Porsi pesanan", "Pendapatan",
                        "Porsi pendapatan", "AOV"]],
                     width="stretch", hide_index=True)
        if ret is not None and new is not None:
            _chart_note(f"AOV berulang {rp(ret.aov)} vs baru {rp(new.aov)} — dorong "
                        "pembelian kedua lewat bundling dan gratis ongkir bersyarat.")


def page_operations(ctx: dict) -> None:
    s, o, pay = ctx["s"], ctx["o"], ctx["pay"]
    st.subheader("Operasional")
    _period_caption(ctx["start"], ctx["end"], ctx["prev_start"],
                    ctx["prev_end"], ctx["categories"], ctx.get("prev_valid", True))
    if o.empty:
        st.warning("Tidak ada data pada filter ini.")
        return

    m = dat.compute_metrics(s, o)
    kpi_cards([
        ("On-time", pct(m["on_time"]), None),
        ("Rata-rata terlambat", f"{idn(m['avg_late'], 1)} hari", None),
        ("Ulasan rendah ≤2", pct(m["low_review"]), None),
        ("Pembatalan", pct(m["cancel"]), None),
    ])

    delay = dat.compute_delay(o)
    if delay.empty:
        _chart_title("Keterlambatan dan skor ulasan")
        st.caption("Tidak ada data pengiriman dan ulasan pada filter ini.")
    else:
        buckets = delay.bucket.astype(str)
        on = delay.loc[buckets.eq("-6..0 hari")]
        late = delay.loc[buckets.eq(">30 hari")]
        on_score = on.rata_skor.iloc[0] if not on.empty else np.nan
        late_score = late.rata_skor.iloc[0] if not late.empty else np.nan
        on_low = on.low_review.iloc[0] if not on.empty else np.nan
        late_low = late.low_review.iloc[0] if not late.empty else np.nan
        st.markdown("#### Keterlambatan dan skor ulasan")
        c1, c2 = st.columns(2)
        with c1:
            _chart_title(f"Skor ulasan {idn(on_score, 2)} → {idn(late_score, 2)} "
                         "saat paket terlambat >30 hari")
            st.plotly_chart(charts.delay_score_chart(delay), width="stretch")
            _chart_note("Keterlambatan menurunkan rating secara langsung — tiap hari "
                        "lebih cepat berdampak pada ulasan dan pembelian ulang.")
        with c2:
            _chart_title(f"Ulasan ≤2 naik dari {pct(on_low)} ke {pct(late_low)} "
                         "pada keterlambatan ekstrem")
            st.plotly_chart(charts.delay_low_chart(delay), width="stretch")
            _chart_note("Ulasan buruk terkonsentrasi pada pesanan telat — intervensi "
                        "proaktif (notifikasi dan kompensasi sebelum paket tiba) "
                        "menekan dampaknya.")

    seller = dat.compute_seller(s, o)
    st.markdown("#### Kinerja seller")
    if seller.empty:
        _chart_title("Kinerja seller")
        st.caption("Tidak ada data seller.")
    else:
        flagged = seller[seller.flag.eq(1)]
        flag_share = (flagged.pendapatan.sum() / seller.pendapatan.sum() * 100
                      if seller.pendapatan.sum() else np.nan)
        if flagged.empty:
            _chart_title(f"Tidak ada seller berflag dari {len(seller)} seller — "
                         "semua di atas ambang kinerja")
        else:
            worst_seller = flagged.sort_values("pendapatan", ascending=False).iloc[0]
            _chart_title(f"{len(flagged)} dari {len(seller)} seller perlu pembinaan "
                         f"({pct(flag_share)} pendapatan)")
        st.plotly_chart(charts.seller_bar(seller), width="stretch")
        d = seller.head(30).copy()
        d["Seller"] = d.seller_id.map(short_id)
        d["Pendapatan"] = d.pendapatan.map(rp)
        d["Pesanan"] = d.pesanan.map(lambda v: idn(v, 0))
        d["On-time"] = d.on_time.map(pct)
        d["Ulasan"] = d.skor.map(lambda v: idn(v, 2))
        d["Pembatalan"] = d.cancel_rate.map(pct)
        d["Flag"] = d.flag.map({0: "—", 1: "Perlu pembinaan"})
        st.dataframe(d[["Seller", "Pendapatan", "Pesanan", "On-time", "Ulasan",
                        "Pembatalan", "Flag"]],
                     width="stretch", hide_index=True)
        if flagged.empty:
            _chart_note("Ambang flag: ≥30 pesanan dan on-time <90%, ulasan <4,0, "
                        "atau pembatalan >2%. ID seller dipendekkan.")
        else:
            _chart_note(f"Mulai pembinaan dari seller berpendapatan terbesar yang "
                        f"berflag ({short_id(worst_seller.seller_id)}, on-time "
                        f"{pct(worst_seller.on_time)}); ambang flag: on-time <90%, "
                        "ulasan <4,0, atau pembatalan >2%.")

    metode, cic = dat.compute_payment(pay, o)
    st.markdown("#### Metode pembayaran dan cicilan")
    c1, c2 = st.columns(2)
    with c1:
        if metode.empty:
            _chart_title("Komposisi metode pembayaran")
            st.caption("Tidak ada data pembayaran.")
        else:
            metode = metode.copy()
            metode["pangsa_pesanan"] = (metode.pesanan / metode.pesanan.sum()
                                        * 100)
            top_freq = metode.sort_values("pesanan", ascending=False).iloc[0]
            top_val = metode.sort_values("pangsa", ascending=False).iloc[0]
            if top_freq.payment_type == top_val.payment_type:
                _chart_title(
                    f"{_pay_label(top_freq.payment_type)} terbanyak dipakai "
                    f"({pct(top_freq.pangsa_pesanan)} pesanan) dan terbesar "
                    f"nilainya ({pct(top_val.pangsa)}).")
            else:
                _chart_title(
                    f"{_pay_label(top_freq.payment_type)} terbanyak dipakai "
                    f"({pct(top_freq.pangsa_pesanan)} pesanan); "
                    f"{_pay_label(top_val.payment_type)} terbesar nilainya "
                    f"({pct(top_val.pangsa)}).")
            st.plotly_chart(charts.payment_method_chart(metode), width="stretch")
            _chart_note(f"Kebijakan pembayaran di "
                        f"{_pay_label(top_freq.payment_type)} menjangkau mayoritas "
                        "pesanan; selisih kecil antara pangsa pesanan dan nilai "
                        "berarti insentif cicilan di sana berdampak luas.")
    with c2:
        if cic.empty:
            _chart_title("Komposisi cicilan")
            st.caption("Tidak ada data cicilan.")
        else:
            top_ins = cic.sort_values("pangsa", ascending=False).iloc[0]
            aov_max = cic.loc[cic.aov.idxmax()]
            _chart_title(f"{top_ins.bucket} = {pct(top_ins.pangsa)} pesanan; AOV "
                         f"tertinggi di {aov_max.bucket} ({rp(aov_max.aov)})")
            st.plotly_chart(charts.installment_chart(cic), width="stretch")
            _chart_note("Cicilan panjang menaikkan nilai transaksi — dorong opsi "
                        "4–12x untuk kategori bernilai tinggi dengan kontrol risiko.")

    sla = dat.compute_sla(o)
    st.markdown("#### SLA per wilayah")
    if sla.empty:
        _chart_title("SLA per wilayah")
        st.caption("Tidak ada data pengiriman.")
    else:
        d = sla[sla.pesanan >= 100].head(15).copy()
        if d.empty:
            _chart_title("SLA per wilayah")
            st.caption("Belum ada wilayah dengan minimal 100 pesanan.")
        else:
            worst_sla = d.iloc[0]
            n_below = int((sla[sla.pesanan >= 100].on_time < 90).sum())
            _chart_title(f"{worst_sla.negara_bagian} on-time "
                         f"{pct(worst_sla.on_time)} — {n_below} wilayah di bawah 90%")
            st.plotly_chart(charts.sla_chart(sla), width="stretch")
            d["Wilayah"] = d.negara_bagian
            d["Pesanan"] = d.pesanan.map(lambda v: idn(v, 0))
            d["On-time"] = d.on_time.map(pct)
            d["Hari terlambat"] = d.late_days.map(lambda v: idn(v, 1))
            d["Ulasan"] = d.skor.map(lambda v: idn(v, 2))
            d["% terlambat"] = d.pct_terlambat.map(pct)
            st.dataframe(d[["Wilayah", "Pesanan", "On-time", "Hari terlambat",
                            "Ulasan", "% terlambat"]],
                         width="stretch", hide_index=True)
            _chart_note("Tinjau mitra logistik dan estimasi tiba di wilayah ini; "
                        "garis putus-putus = target on-time 95%, hanya wilayah "
                        "dengan ≥100 pesanan. Samakan ekspektasi pelanggan lewat "
                        "estimasi yang lebih realistis.")
