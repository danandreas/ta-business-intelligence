from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from format import idn, month_label, pct, rp, short_id

BLUE = "#257de0"
ORANGE = "#f47230"
INK = "#191919"
MUTED = "#666666"
GRID = "#e7e7e7"
AXIS = "#c2c2c2"
GRAY = "#9c9c9c"

CAT_NAME = {
    "health_beauty": "Health & Beauty", "watches_gifts": "Watches & Gifts",
    "bed_bath_table": "Bed, Bath & Table", "sports_leisure": "Sports & Leisure",
    "computers_accessories": "Computers Accessories",
    "furniture_decor": "Furniture & Decor", "housewares": "Housewares",
    "cool_stuff": "Cool Stuff", "auto": "Auto", "garden_tools": "Garden Tools",
    "computers": "Computers", "baby": "Baby",
}


def cat_label(value: str) -> str:
    return CAT_NAME.get(value, str(value).replace("_", " ").title())


def base(fig: go.Figure, height: int = 380) -> go.Figure:
    fig.update_layout(
        template="plotly_white",
        font=dict(family="system-ui, -apple-system, Segoe UI, sans-serif",
                  size=12, color=INK),
        margin=dict(l=8, r=8, t=30, b=8),
        height=height,
        paper_bgcolor="white",
        plot_bgcolor="white",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0,
                    font=dict(size=10)),
        hoverlabel=dict(bgcolor="white", font_size=11),
        hovermode="x unified",
    )
    fig.update_xaxes(showgrid=False, linecolor=AXIS,
                     tickfont=dict(color=MUTED, size=10))
    fig.update_yaxes(gridcolor=GRID, zeroline=False,
                     tickfont=dict(color=MUTED, size=10))
    return fig


def hbar_style(fig: go.Figure) -> go.Figure:
    fig.update_xaxes(showgrid=True, gridcolor=GRID)
    fig.update_yaxes(showgrid=False)
    return fig


def revenue_trend(monthly: pd.DataFrame) -> go.Figure:
    if monthly.empty:
        return go.Figure()
    x = monthly.tahun_bulan.map(month_label)
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=x, y=monthly.pendapatan, mode="lines+markers", name="Realisasi",
        line=dict(color=BLUE, width=2.5), marker=dict(size=6, color=BLUE),
        hovertemplate="%{x}<br>Realisasi: R$%{y:,.0f}<extra></extra>",
    ))
    if monthly.target.notna().any():
        fig.add_trace(go.Scatter(
            x=x, y=monthly.target, mode="lines", name="Target",
            line=dict(color=ORANGE, width=2, dash="dot"),
            hovertemplate="%{x}<br>Target: R$%{y:,.0f}<extra></extra>",
        ))
    fig.update_yaxes(tickprefix="R$ ", tickformat=",.0f")
    fig.update_xaxes(nticks=10, tickangle=-45)
    return base(fig, 360)


def orders_trend(monthly: pd.DataFrame) -> go.Figure:
    if monthly.empty:
        return go.Figure()
    x = monthly.tahun_bulan.map(month_label)
    fig = go.Figure(go.Scatter(
        x=x, y=monthly.pesanan, mode="lines+markers", name="Pesanan",
        line=dict(color=ORANGE, width=2.5), marker=dict(size=6, color=ORANGE),
        hovertemplate="%{x}<br>Pesanan: %{y:,.0f}<extra></extra>",
        fill="tozeroy", fillcolor="rgba(244,114,48,0.10)",
    ))
    fig.update_yaxes(tickformat=",.0f")
    fig.update_xaxes(nticks=10, tickangle=-45)
    return base(fig, 360)


def category_bar(df: pd.DataFrame, top: int = 10) -> go.Figure:
    d = df.head(top).iloc[::-1]
    labels = [cat_label(v) for v in d.kategori_en]
    fig = go.Figure(go.Bar(
        x=d.pendapatan, y=labels, orientation="h",
        marker_color=BLUE, marker_line_width=0,
        text=[f"{rp(v)} · {pct(s)}" for v, s in zip(d.pendapatan, d.pangsa)],
        textposition="outside", textfont=dict(size=9.5, color=INK),
        cliponaxis=False,
        customdata=d.pangsa,
        hovertemplate="%{y}<br>Pendapatan: R$%{x:,.0f}<br>Pangsa: %{customdata:.2f}%<extra></extra>",
    ))
    fig.update_xaxes(tickprefix="R$ ", tickformat=",.0f",
                     range=[0, d.pendapatan.max() * 1.35])
    hbar_style(fig)
    return base(fig, 430)


def region_bar(df: pd.DataFrame, top: int = 10) -> go.Figure:
    d = df.head(top).iloc[::-1]
    labels = [f"{r.negara_bagian} ({r.region})" for r in d.itertuples()]
    fig = go.Figure(go.Bar(
        x=d.pendapatan, y=labels, orientation="h",
        marker_color=BLUE, marker_line_width=0,
        text=[f"{rp(v)} · {pct(s)}" for v, s in zip(d.pendapatan, d.pangsa)],
        textposition="outside", textfont=dict(size=9.5, color=INK),
        cliponaxis=False,
        customdata=np.stack([d.pangsa, d.aov], axis=-1),
        hovertemplate="%{y}<br>Pendapatan: R$%{x:,.0f}<br>Pangsa: %{customdata[0]:.2f}%"
                      "<br>AOV: R$%{customdata[1]:,.0f}<extra></extra>",
    ))
    fig.update_xaxes(tickprefix="R$ ", tickformat=",.0f",
                     range=[0, d.pendapatan.max() * 1.35])
    hbar_style(fig)
    return base(fig, 430)


def rfm_chart(df: pd.DataFrame, metric: str, color: str) -> go.Figure:
    if df.empty:
        return go.Figure()
    d = df.sort_values(metric, ascending=True)
    fig = go.Figure(go.Bar(
        x=d[metric], y=d.segmen, orientation="h",
        marker_color=color, marker_line_width=0,
        text=[pct(v) for v in d[metric]],
        textposition="outside", textfont=dict(size=9.5, color=INK),
        cliponaxis=False,
        hovertemplate="%{y}<br>%{x:.1f}%<extra></extra>",
    ))
    fig.update_xaxes(ticksuffix="%", range=[0, max(d[metric].max() * 1.3, 5)])
    hbar_style(fig)
    return base(fig, 360)


def cohort_heatmap(df: pd.DataFrame) -> go.Figure:
    if df.empty:
        return go.Figure()
    p = df.pivot(index="bulan_kohort", columns="bulan_ke", values="retensi")
    p = p.sort_index()
    x = [f"M+{int(c)}" for c in p.columns]
    y = [month_label(i) for i in p.index]
    text = [[idn(v, 1) for v in row] for row in p.values]
    vmax = max(1.5, float(np.nanmax(p.values)))
    fig = go.Figure(go.Heatmap(
        z=p.values, x=x, y=y, zmin=0, zmax=vmax,
        colorscale=[[0, "#cce3fd"], [0.25, "#84b9f3"], [0.5, "#338ced"],
                    [0.75, "#1757ac"], [1, "#0e3d7e"]],
        text=text, texttemplate="%{text}", textfont=dict(size=8),
        colorbar=dict(title="Retensi (%)", thickness=12),
        hovertemplate="Kohort %{y} · %{x}<br>Retensi: %{z:.2f}%<extra></extra>",
    ))
    fig.update_layout(yaxis=dict(autorange="reversed"))
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(showgrid=False)
    return base(fig, 520)


def delay_score_chart(df: pd.DataFrame) -> go.Figure:
    if df.empty:
        return go.Figure()
    colors = [GRAY, GRAY, ORANGE, ORANGE, ORANGE, ORANGE][:len(df)]
    fig = go.Figure(go.Bar(
        x=df.bucket.astype(str), y=df.rata_skor,
        marker_color=colors, marker_line_width=0,
        text=[idn(v, 2) for v in df.rata_skor],
        textposition="outside", textfont=dict(size=9.5, color=INK),
        customdata=df.pesanan,
        hovertemplate="%{x}<br>Skor rata-rata: %{y:.2f}<br>Pesanan: %{customdata:,.0f}<extra></extra>",
    ))
    fig.update_yaxes(range=[1, 5], title="Rata-rata skor")
    fig.update_xaxes(tickangle=-20)
    return base(fig, 360)


def delay_low_chart(df: pd.DataFrame) -> go.Figure:
    if df.empty:
        return go.Figure()
    colors = [GRAY, GRAY, ORANGE, ORANGE, ORANGE, ORANGE][:len(df)]
    fig = go.Figure(go.Bar(
        x=df.bucket.astype(str), y=df.low_review,
        marker_color=colors, marker_line_width=0,
        text=[pct(v) for v in df.low_review],
        textposition="outside", textfont=dict(size=9.5, color=INK),
        customdata=df.pesanan,
        hovertemplate="%{x}<br>Ulasan ≤2: %{y:.1f}%<br>Pesanan: %{customdata:,.0f}<extra></extra>",
    ))
    fig.update_yaxes(range=[0, 100], ticksuffix="%", title="Ulasan ≤2")
    fig.update_xaxes(tickangle=-20)
    return base(fig, 360)


def seller_bar(df: pd.DataFrame) -> go.Figure:
    if df.empty:
        return go.Figure()
    d = df.head(10).iloc[::-1]
    y = [f"Seller #{short_id(s)}" for s in d.seller_id]
    custom = np.stack([d.on_time, d.skor, d.flag, d.pesanan], axis=-1)
    fig = go.Figure()
    for flag, name, color in [(0, "Sehat", BLUE), (1, "Perlu pembinaan", ORANGE)]:
        sub = d[d.flag.eq(flag)]
        if sub.empty:
            continue
        fig.add_trace(go.Bar(
            x=sub.pendapatan, y=[f"Seller #{short_id(s)}" for s in sub.seller_id],
            orientation="h", name=name, marker_color=color, marker_line_width=0,
            text=[rp(v) for v in sub.pendapatan], textposition="outside",
            textfont=dict(size=9.5, color=INK), cliponaxis=False,
            customdata=np.stack([sub.on_time, sub.skor, sub.pesanan], axis=-1),
            hovertemplate="%{y}<br>Pendapatan: R$%{x:,.0f}<br>On-time: %{customdata[0]:.1f}%"
                          "<br>Ulasan: %{customdata[1]:.2f}<br>Pesanan: %{customdata[2]:,.0f}<extra></extra>",
        ))
    fig.update_yaxes(categoryorder="array", categoryarray=y)
    fig.update_xaxes(tickprefix="R$ ", tickformat=",.0f",
                     range=[0, d.pendapatan.max() * 1.35])
    hbar_style(fig)
    return base(fig, 420)


def payment_method_chart(df: pd.DataFrame) -> go.Figure:
    if df.empty:
        return go.Figure()
    d = df.sort_values("pangsa")
    labels = d.payment_type.str.replace("_", " ").str.title()
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=d.pangsa, y=labels, orientation="h", name="Pangsa nilai",
        marker_color=BLUE, marker_line_width=0,
        text=[pct(v) for v in d.pangsa], textposition="outside",
        textfont=dict(size=9.5, color=INK), cliponaxis=False,
        hovertemplate="%{y}<br>Pangsa nilai: %{x:.1f}%<extra></extra>",
    ))
    if "pangsa_pesanan" in d.columns:
        fig.add_trace(go.Bar(
            x=d.pangsa_pesanan, y=labels, orientation="h",
            name="Pangsa pesanan",
            marker_color=ORANGE, marker_line_width=0,
            text=[pct(v) for v in d.pangsa_pesanan], textposition="outside",
            textfont=dict(size=9.5, color=INK), cliponaxis=False,
            hovertemplate="%{y}<br>Pangsa pesanan: %{x:.1f}%<extra></extra>",
        ))
    fig.update_layout(barmode="group")
    fig.update_xaxes(ticksuffix="%", range=[0, 100])
    hbar_style(fig)
    return base(fig, 360)


def installment_chart(df: pd.DataFrame) -> go.Figure:
    if df.empty:
        return go.Figure()
    fig = go.Figure(go.Bar(
        x=df.pangsa, y=df.bucket.astype(str), orientation="h",
        marker_color=BLUE, marker_line_width=0,
        text=[f"{pct(s)} · AOV {rp(a)}" for s, a in zip(df.pangsa, df.aov)],
        textposition="outside", textfont=dict(size=9.2, color=INK),
        cliponaxis=False,
        customdata=np.stack([df.pesanan, df.aov], axis=-1),
        hovertemplate="%{y}<br>Pangsa pesanan: %{x:.1f}%<br>Pesanan: %{customdata[0]:,.0f}"
                      "<br>AOV: R$%{customdata[1]:,.0f}<extra></extra>",
    ))
    fig.update_xaxes(ticksuffix="%", range=[0, 100])
    hbar_style(fig)
    return base(fig, 330)


def sla_chart(df: pd.DataFrame, min_pesanan: int = 100,
              top: int = 15) -> go.Figure:
    if df.empty:
        return go.Figure()
    d = df[df.pesanan >= min_pesanan].sort_values("on_time").head(top)
    if d.empty:
        return go.Figure()
    d = d.iloc[::-1]
    colors = [ORANGE if v < 90 else BLUE for v in d.on_time]
    fig = go.Figure(go.Bar(
        x=d.on_time, y=d.negara_bagian, orientation="h",
        marker_color=colors, marker_line_width=0,
        text=[f"{pct(v)} · {idn(h, 1)} hari"
              for v, h in zip(d.on_time, d.late_days)],
        textposition="outside", textfont=dict(size=9, color=INK),
        cliponaxis=False,
        customdata=np.stack([d.pesanan, d.skor, d.pct_terlambat], axis=-1),
        hovertemplate="%{y}<br>On-time: %{x:.1f}%"
                      "<br>Pesanan: %{customdata[0]:,.0f}"
                      "<br>Ulasan: %{customdata[1]:.2f}"
                      "<br>% terlambat: %{customdata[2]:.1f}%<extra></extra>",
    ))
    fig.add_vline(x=95, line=dict(color=INK, width=1, dash="dot"))
    fig.update_xaxes(ticksuffix="%", range=[0, max(105, d.on_time.max() * 1.08)])
    hbar_style(fig)
    return base(fig, 470)


def new_returning_chart(nr: pd.DataFrame) -> go.Figure:
    if nr.empty:
        return go.Figure()
    y = ["Pesanan", "Pendapatan"]
    fig = go.Figure()
    for flag, name, color in [(False, "Pelanggan baru", BLUE),
                              (True, "Berulang", ORANGE)]:
        if flag not in nr.index:
            continue
        row = nr.loc[flag]
        fig.add_trace(go.Bar(
            x=[row.porsi_pesanan, row.porsi_pendapatan], y=y,
            orientation="h", name=name, marker_color=color,
            marker_line_width=0,
            text=[pct(row.porsi_pesanan), pct(row.porsi_pendapatan)],
            textposition="auto", textfont=dict(size=9.5),
            customdata=[row.aov, row.aov],
            hovertemplate="%{y}<br>Pangsa: %{x:.1f}%"
                          "<br>AOV: R$%{customdata:,.0f}<extra></extra>",
        ))
    fig.update_layout(barmode="stack")
    fig.update_yaxes(categoryorder="array", categoryarray=y[::-1])
    fig.update_xaxes(ticksuffix="%", range=[0, 100])
    hbar_style(fig)
    return base(fig, 260)


def target_bullet(df: pd.DataFrame) -> go.Figure:
    if df.empty:
        return go.Figure()
    y = [month_label(m) for m in df.tahun_bulan]
    colors = [ORANGE if a < 100 else BLUE for a in df.pencapaian]
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=df.pendapatan, y=y, orientation="h", name="Realisasi",
        marker_color=colors, marker_line_width=0,
        text=[pct(a) for a in df.pencapaian], textposition="outside",
        textfont=dict(size=9.5, color=INK), cliponaxis=False,
        customdata=np.stack([df.target, df.pencapaian], axis=-1),
        hovertemplate="%{y}<br>Realisasi: R$%{x:,.0f}<br>Target: R$%{customdata[0]:,.0f}"
                      "<br>Pencapaian: %{customdata[1]:.1f}%<extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        x=df.target, y=y, mode="markers", name="Target",
        marker=dict(symbol="line-ns", size=14, color=INK, line=dict(width=3)),
        hovertemplate="%{y}<br>Target: R$%{x:,.0f}<extra></extra>",
    ))
    fig.update_yaxes(categoryorder="array", categoryarray=y)
    fig.update_xaxes(tickprefix="R$ ", tickformat=",.0f",
                     range=[0, max(df.pendapatan.max(), df.target.max()) * 1.20])
    hbar_style(fig)
    return base(fig, 380)


def region_category_heatmap(share: pd.DataFrame,
                            states: list[str], cats: list[str]) -> go.Figure:
    if share.empty:
        return go.Figure()
    z = share.values
    text = [[pct(v, 0) if v >= 0.5 else "" for v in row] for row in z]
    fig = go.Figure(go.Heatmap(
        z=z, x=[cat_label(c) for c in cats], y=states,
        zmin=0, zmax=max(20, float(np.nanmax(z))),
        colorscale=[[0, "#cce3fd"], [0.25, "#84b9f3"], [0.5, "#338ced"],
                    [0.75, "#1757ac"], [1, "#0e3d7e"]],
        text=text, texttemplate="%{text}", textfont=dict(size=9),
        colorbar=dict(title="Pangsa (%)", thickness=12),
        hovertemplate="%{y} · %{x}<br>Pangsa: %{z:.1f}%<extra></extra>",
    ))
    fig.update_xaxes(tickangle=-25)
    fig.update_yaxes(autorange="reversed")
    return base(fig, 420)
