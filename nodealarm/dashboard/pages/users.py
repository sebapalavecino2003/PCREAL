import streamlit as st
import requests
import pandas as pd


@st.cache_data(ttl=5)
def fetch_users(api_base):
    resp = requests.get(f"{api_base}/users/", timeout=5)
    resp.raise_for_status()
    return resp.json()


def render():
    st.title("Usuarios")
    api_base = st.session_state.api_base_url.rstrip('/')
    role = st.session_state.get('role', 'operator')

    st.subheader("Crear Usuario")
    if role == 'admin':
        with st.form("create_user_form"):
            username = st.text_input("Nombre de usuario")
            password = st.text_input("Contrase\u00f1a", type="password")
            role_select = st.selectbox("Rol", ["operator", "admin"])
            submitted = st.form_submit_button("Crear Usuario", type="primary")
            if submitted:
                try:
                    resp = requests.post(
                        f"{api_base}/users/",
                        data={"username": username, "password": password, "role": role_select},
                        timeout=5,
                    )
                    if resp.status_code == 201:
                        st.success(f"Usuario {username} creado")
                        st.rerun()
                    else:
                        st.error(resp.json().get('error', 'Error al crear usuario'))
                except requests.exceptions.ConnectionError:
                    st.error("Sin conexi\u00f3n con el servidor")
    else:
        st.info("Solo administradores pueden crear usuarios.")

    st.subheader("Usuarios Registrados")
    try:
        users = fetch_users(api_base)
        if users:
            df = pd.DataFrame(users)
            if not df.empty:
                df_display = df[['username', 'role', 'is_active', 'date_joined']].copy()
                df_display.columns = ['Usuario', 'Rol', 'Activo', 'Fecha Registro']
                st.dataframe(df_display, use_container_width=True, hide_index=True)

                if role == 'admin':
                    st.subheader("Acciones")
                    for user in users:
                        col1, col2, col3 = st.columns([3, 2, 2])
                        with col1:
                            st.write(f"**{user['username']}** ({user['role']})")
                        with col2:
                            if user['role'] != 'admin' and st.button(f"\u2192 Admin", key=f"promote_{user['id']}"):
                                resp = requests.patch(
                                    f"{api_base}/users/{user['id']}/role/",
                                    data={"role": "admin"},
                                    timeout=5,
                                )
                                if resp.status_code == 200:
                                    st.success("Rol actualizado")
                                    st.rerun()
                                else:
                                    st.error("Error al cambiar rol")
                            elif user['role'] == 'admin' and st.button(f"\u2192 Operator", key=f"demote_{user['id']}"):
                                resp = requests.patch(
                                    f"{api_base}/users/{user['id']}/role/",
                                    data={"role": "operator"},
                                    timeout=5,
                                )
                                if resp.status_code == 200:
                                    st.success("Rol actualizado")
                                    st.rerun()
                        with col3:
                            if st.button(f"Eliminar", key=f"delete_{user['id']}"):
                                resp = requests.delete(
                                    f"{api_base}/users/{user['id']}/", timeout=5
                                )
                                if resp.status_code == 204:
                                    st.success(f"Usuario {user['username']} eliminado")
                                    st.rerun()
                                else:
                                    st.error("Error al eliminar usuario")
        else:
            st.info("No hay usuarios registrados.")
    except Exception as e:
        st.error(f"Error al cargar usuarios: {e}")
