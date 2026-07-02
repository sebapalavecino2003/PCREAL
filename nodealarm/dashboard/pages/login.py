import streamlit as st
from utils.client import post, clear_session


def render():
    st.title("Iniciar Sesión")
    st.markdown("Ingrese sus credenciales para acceder al panel de monitoreo.")

    with st.form("login_form"):
        username = st.text_input("Usuario")
        password = st.text_input("Contraseña", type="password")
        submitted = st.form_submit_button("Ingresar", type="primary")

        if submitted:
            try:
                clear_session()
                resp = post(
                    "/auth/login/",
                    data={"username": username, "password": password},
                )
                if resp.status_code == 200:
                    data = resp.json()
                    st.session_state.authenticated = True
                    st.session_state.user = data["username"]
                    st.session_state.role = data.get("role", "operator")
                    st.rerun()
                else:
                    st.error("Credenciales inválidas")
            except Exception:
                st.error("Sin conexión con el servidor")
