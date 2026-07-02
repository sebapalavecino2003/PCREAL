import streamlit as st
import requests


def render_sidebar():
    with st.sidebar:
        st.markdown(
            '<div style="text-align: center; padding: 1rem 0;">'
            '<h1 style="font-size: 1.5rem; margin: 0;">NodeAlert</h1>'
            '<p style="font-size: 0.8rem; color: #888;">Sistema de Monitoreo IoT</p>'
            '</div>',
            unsafe_allow_html=True,
        )

        st.divider()

        dark_mode = st.toggle(
            "Modo oscuro",
            value=st.session_state.get('dark_mode', True),
        )
        if dark_mode != st.session_state.get('dark_mode', True):
            st.session_state.dark_mode = dark_mode
            st.query_params["dark_mode"] = "true" if dark_mode else "false"
            st.rerun()

        st.divider()

        if st.session_state.get('authenticated'):
            st.markdown(
                f'<p style="font-size: 0.85rem; color: #888;">'
                f'Usuario: <strong>{st.session_state.get("user", "\u2014")}</strong></p>',
                unsafe_allow_html=True,
            )
            role = st.session_state.get('role', 'operator')
            st.markdown(
                f'<p style="font-size: 0.85rem; color: #888;">'
                f'Rol: <strong>{role}</strong></p>',
                unsafe_allow_html=True,
            )
            if st.button("Cerrar Sesi\u00f3n", key="logout_btn"):
                try:
                    api_base = st.session_state.api_base_url.rstrip('/')
                    requests.post(f"{api_base}/auth/logout/", timeout=5)
                except Exception:
                    pass
                st.session_state.authenticated = False
                st.session_state.user = None
                st.session_state.role = None
                st.rerun()

        st.markdown(
            '<div style="position: fixed; bottom: 1rem; width: 100%; text-align: center;">'
            '<p style="font-size: 0.75rem; color: #555;">NodeAlert v1.0.0</p>'
            '</div>',
            unsafe_allow_html=True,
        )
