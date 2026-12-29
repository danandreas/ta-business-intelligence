from __future__ import annotations

import hashlib
import hmac

import streamlit as st


def _hash(password: str, salt: str) -> str:
    return hashlib.sha256((salt + password).encode("utf-8")).hexdigest()


def require_login() -> None:
    """Gerbang login sebelum dashboard dirender."""
    if st.session_state.get("auth_ok"):
        return

    _, mid, _ = st.columns([1, 1.1, 1])
    with mid:
        st.markdown("## Nusa Market")
        st.markdown("**Dashboard Business Intelligence**")
        st.caption("Silakan masuk untuk melanjutkan.")
        with st.form("login_form"):
            username = st.text_input("Username", autocomplete="username")
            password = st.text_input("Password", type="password",
                                     autocomplete="current-password")
            submitted = st.form_submit_button("Masuk")

        if submitted:
            try:
                cfg = st.secrets["auth"]
            except Exception:
                st.error("Konfigurasi kredensial belum tersedia. "
                         "Buat `.streamlit/secrets.toml` terlebih dahulu.")
                st.stop()

            if not username or not password:
                st.error("Username dan password wajib diisi.")
            elif (
                username == cfg["username"]
                and hmac.compare_digest(
                    _hash(password, cfg["salt"]), cfg["password_hash"]
                )
            ):
                st.session_state["auth_ok"] = True
                st.session_state["username"] = username
                st.rerun()
            else:
                st.error("Username atau password salah.")

    st.stop()
