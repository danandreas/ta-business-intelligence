from __future__ import annotations

import pandas as pd


def idn(value: float, digits: int = 1) -> str:
    if pd.isna(value):
        return "—"
    s = f"{value:,.{digits}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def rp(value: float) -> str:
    if pd.isna(value):
        return "—"
    if abs(value) >= 1_000_000:
        return f"R${idn(value / 1_000_000, 1)} jt"
    if abs(value) >= 1_000:
        return f"R${idn(value / 1_000, 0)} rb"
    return f"R${idn(value, 0)}"


def pct(value: float, digits: int = 1) -> str:
    if pd.isna(value):
        return "—"
    return f"{idn(value, digits)}%"


def pp(value: float) -> str:
    if pd.isna(value):
        return "—"
    return f"{value:+.1f} pp".replace(".", ",")


def delta_pct(current: float, previous: float) -> str | None:
    if pd.isna(previous) or previous == 0:
        return None
    return f"{(current / previous - 1) * 100:+.1f}%".replace(".", ",")


def month_label(ym: str) -> str:
    bulan = {
        "01": "Jan", "02": "Feb", "03": "Mar", "04": "Apr", "05": "Mei",
        "06": "Jun", "07": "Jul", "08": "Agt", "09": "Sep", "10": "Okt",
        "11": "Nov", "12": "Des",
    }
    y, m = ym.split("-")
    return f"{bulan[m]} {y}"


def short_id(value: str, n: int = 8) -> str:
    return str(value)[:n]
