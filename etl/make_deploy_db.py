"""
Membuat database ringkas untuk deployment Streamlit.

Database penuh (warehouse.db) tetap dipakai untuk ETL/analisis.
Database deploy menghapus tabel mart_* dan fact_ulasan yang tidak dibaca
oleh dashboard, lalu VACUUM.

Jalankan setelah build_marts.py:
    python -I etl/make_deploy_db.py
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "warehouse.db"
DST = ROOT / "data" / "warehouse_deploy.db"


def main() -> None:
    if not SRC.exists():
        raise SystemExit(f"Tidak ada {SRC}. Jalankan etl_pipeline.py dulu.")
    if DST.exists():
        DST.unlink()

    with sqlite3.connect(SRC) as src, sqlite3.connect(DST) as dst:
        src.backup(dst)
        tables = [r[0] for r in dst.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")]
        for table in tables:
            if table.startswith("mart_") or table == "fact_ulasan":
                dst.execute(f'DROP TABLE IF EXISTS "{table}"')
        dst.execute("VACUUM")
        dst.commit()

    size_mb = DST.stat().st_size / 1024 / 1024
    print(f"Database deploy: {DST} ({size_mb:.1f} MB)")
    with sqlite3.connect(DST) as conn:
        names = [r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
    print("Tabel:", ", ".join(names))


if __name__ == "__main__":
    main()
