import os
import streamlit as st
from components.sidebar import render_sidebar
from pages.dashboard import render as render_dashboard
from pages.nodes import render as render_nodes
from pages.alerts import render as render_alerts
from pages.users import render as render_users
from pages.logs import render as render_logs
from pages.settings import render as render_settings
from pages.login import render as render_login

st.set_page_config(
    page_title="NodeAlert",
    layout="wide",
    initial_sidebar_state="expanded",
)

API_BASE_URL = os.environ.get('API_BASE_URL', 'http://localhost:8000/api/')

if 'authenticated' not in st.session_state:
    st.session_state.authenticated = False
if 'user' not in st.session_state:
    st.session_state.user = None
if 'role' not in st.session_state:
    st.session_state.role = None
if 'api_base_url' not in st.session_state:
    st.session_state.api_base_url = API_BASE_URL
if 'dark_mode' not in st.session_state:
    dark_mode_param = st.query_params.get("dark_mode", "true")
    st.session_state.dark_mode = dark_mode_param == "true"

if st.session_state.dark_mode:
    css_path = os.path.join(os.path.dirname(__file__), 'assets', 'styles.css')
    if os.path.exists(css_path):
        with open(css_path) as f:
            st.markdown(f'<style>{f.read()}</style>', unsafe_allow_html=True)

render_sidebar()

login_page = st.Page(render_login, title="Iniciar Sesión", url_path="login")
dashboard_page = st.Page(render_dashboard, title="Panel Principal", default=True, url_path="dashboard")
nodes_page = st.Page(render_nodes, title="Gestión de Nodos", url_path="nodes")
alerts_page = st.Page(render_alerts, title="Alertas", url_path="alerts")
users_page = st.Page(render_users, title="Usuarios", url_path="users")
logs_page = st.Page(render_logs, title="Auditoría", url_path="logs")
settings_page = st.Page(render_settings, title="Configuración", url_path="settings")

if st.session_state.authenticated:
    pg = st.navigation([dashboard_page, nodes_page, alerts_page, users_page, logs_page, settings_page])
else:
    pg = st.navigation([login_page])

pg.run()
