import streamlit as st
import requests
import pandas as pd


@st.cache_data(ttl=5)
def fetch_nodes(api_base):
    resp = requests.get(f"{api_base}/nodes/", timeout=5)
    resp.raise_for_status()
    return resp.json()


def render():
    st.title("Gesti\u00f3n de Nodos")
    api_base = st.session_state.api_base_url.rstrip('/')

    st.subheader("Registrar Nuevo Nodo")
    with st.form("register_node"):
        col1, col2 = st.columns(2)
        with col1:
            node_id = st.text_input("Node ID (MAC)", help="ID \u00fanico del ESP32")
        with col2:
            name = st.text_input("Nombre descriptivo", help="Ej: Sala Principal")
        submitted = st.form_submit_button("Registrar Nodo", type="primary")
        if submitted:
            try:
                resp = requests.post(
                    f"{api_base}/nodes/register/",
                    data={"node_id": node_id, "name": name},
                    timeout=5,
                )
                if resp.status_code == 200:
                    st.success(f"Nodo {node_id} registrado como '{name}'")
                    st.rerun()
                else:
                    st.error(resp.json().get('error', 'Error al registrar nodo'))
            except requests.exceptions.ConnectionError:
                st.error("Sin conexi\u00f3n con el servidor")

    st.subheader("Nodos Registrados")
    try:
        nodes = fetch_nodes(api_base)
        if nodes:
            rows = []
            for node in nodes:
                rows.append({
                    "Node ID": node['node_id'],
                    "Nombre": node['name'] or '\u2014',
                    "Estado": "Online" if node['is_online'] else "Offline",
                    "\u00daltima Conexi\u00f3n": node.get('last_seen', '\u2014'),
                })
            df = pd.DataFrame(rows)
            st.dataframe(df, use_container_width=True, hide_index=True)

            st.subheader("Renombrar Nodo")
            node_options = {
                f"{n['name'] or n['node_id'][:8]} ({n['node_id'][:12]}...)": n
                for n in nodes
            }
            if node_options:
                selected_label = st.selectbox(
                    "Seleccionar nodo", options=list(node_options.keys())
                )
                selected = node_options[selected_label]
                new_name = st.text_input(
                    "Nuevo nombre",
                    value=selected.get('name', ''),
                    key="rename_input",
                )
                if st.button("Actualizar Nombre", type="secondary"):
                    resp = requests.patch(
                        f"{api_base}/nodes/{selected['id']}/",
                        data={"name": new_name},
                        timeout=5,
                    )
                    if resp.status_code == 200:
                        st.success("Nombre actualizado")
                        st.rerun()
                    else:
                        st.error("Error al actualizar nombre")
        else:
            st.info("No hay nodos registrados. Los nodos aparecen autom\u00e1ticamente al enviar telemetr\u00eda.")
    except Exception as e:
        st.error(f"Error al cargar nodos: {e}")
