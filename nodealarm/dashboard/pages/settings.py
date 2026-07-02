import streamlit as st
import requests


@st.cache_data(ttl=5)
def fetch_nodes(api_base):
    resp = requests.get(f"{api_base}/nodes/", timeout=5)
    resp.raise_for_status()
    return resp.json()


@st.cache_data(ttl=2)
def fetch_thresholds(api_base, node_id):
    resp = requests.get(f"{api_base}/nodes/{node_id}/thresholds/", timeout=5)
    resp.raise_for_status()
    return resp.json()


def render():
    st.title("Configuraci\u00f3n de Umbrales")
    api_base = st.session_state.api_base_url.rstrip('/')

    try:
        nodes = fetch_nodes(api_base)
        if not nodes:
            st.info("No hay nodos registrados. Registre un nodo primero.")
            return

        node_options = {
            f"{n['name'] or n['node_id'][:8]} ({n['node_id'][:12]}...)": n['node_id']
            for n in nodes
        }
        selected_label = st.selectbox(
            "Seleccionar nodo",
            options=list(node_options.keys()),
        )
        selected_node_id = node_options[selected_label]

        try:
            thresholds = fetch_thresholds(api_base, selected_node_id)
        except Exception:
            st.warning("No se pudieron cargar los umbrales. Usando valores por defecto.")
            thresholds = {
                'temperature_critical': 50.0,
                'gas_warning': 3000,
                'gas_critical': 4000,
                'buzzer_enabled': True,
            }

        with st.form("threshold_form"):
            st.subheader("Umbrales de Alerta")

            col1, col2 = st.columns(2)
            with col1:
                temp_critical = st.number_input(
                    "Temperatura Cr\u00edtica (\u00b0C)",
                    value=thresholds.get('temperature_critical', 50.0),
                    min_value=0.0, max_value=100.0, step=1.0,
                )
                gas_warning = st.number_input(
                    "Gas - Nivel de Advertencia (ppm)",
                    value=thresholds.get('gas_warning', 3000),
                    min_value=0, max_value=4095, step=100,
                )
            with col2:
                gas_critical = st.number_input(
                    "Gas - Nivel Cr\u00edtico (ppm)",
                    value=thresholds.get('gas_critical', 4000),
                    min_value=0, max_value=4095, step=100,
                )

            st.subheader("Control de Buzzer")
            buzzer_enabled = st.toggle(
                "Buzzer Habilitado",
                value=thresholds.get('buzzer_enabled', True),
                help="Si est\u00e1 desactivado, el buzzer del ESP32 no sonar\u00e1 aunque haya alertas activas.",
            )

            submitted = st.form_submit_button("Guardar Configuraci\u00f3n", type="primary")
            if submitted:
                payload = {
                    "temperature_critical": temp_critical,
                    "gas_warning": int(gas_warning),
                    "gas_critical": int(gas_critical),
                    "buzzer_enabled": buzzer_enabled,
                }
                try:
                    resp = requests.put(
                        f"{api_base}/nodes/{selected_node_id}/thresholds/",
                        json=payload,
                        timeout=5,
                    )
                    if resp.status_code == 200:
                        st.success("Configuraci\u00f3n guardada y publicada al nodo v\u00eda MQTT")
                        st.rerun()
                    else:
                        st.error(f"Error: {resp.json().get('error', 'Error desconocido')}")
                except requests.exceptions.ConnectionError:
                    st.error("Sin conexi\u00f3n con el servidor")
                except Exception as e:
                    st.error(f"Error al guardar: {e}")

    except Exception as e:
        st.error(f"Error al cargar nodos: {e}")
