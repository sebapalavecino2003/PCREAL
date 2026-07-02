import streamlit as st
import requests
import pandas as pd


EVENT_TYPES = [
    "login", "logout", "node_created", "node_online", "node_offline",
    "alert_generated", "alert_resolved", "threshold_changed",
    "user_created", "user_deleted", "user_role_changed",
]


@st.cache_data(ttl=5)
def fetch_logs(api_base, event_type=None, date_from=None, date_to=None, page=1):
    params = {'page': page}
    if event_type:
        params['event_type'] = event_type
    if date_from:
        params['date_from'] = date_from.isoformat()
    if date_to:
        params['date_to'] = date_to.isoformat()
    resp = requests.get(f"{api_base}/logs/", params=params, timeout=5)
    resp.raise_for_status()
    return resp.json()


def render():
    st.title("Auditor\u00eda")
    api_base = st.session_state.api_base_url.rstrip('/')

    col1, col2, col3 = st.columns(3)
    with col1:
        event_type = st.selectbox(
            "Filtrar por tipo de evento",
            options=["Todos"] + EVENT_TYPES,
        )
    with col2:
        date_from = st.date_input("Desde", value=None)
    with col3:
        date_to = st.date_input("Hasta", value=None)

    event_type_param = None if event_type == "Todos" else event_type

    try:
        data = fetch_logs(
            api_base,
            event_type=event_type_param,
            date_from=date_from,
            date_to=date_to,
        )
        results = data.get('results', [])
        total = data.get('count', 0)

        if results:
            df = pd.DataFrame(results)
            if not df.empty:
                df_display = df[['created_at', 'event_type', 'description', 'user', 'node']].copy()
                df_display.columns = ['Fecha/Hora', 'Tipo', 'Descripci\u00f3n', 'Usuario', 'Nodo']
                df_display['Fecha/Hora'] = pd.to_datetime(df_display['Fecha/Hora']).dt.strftime('%Y-%m-%d %H:%M:%S')

                st.dataframe(df_display, use_container_width=True, hide_index=True)
                st.caption(f"Total: {total} registros")

                csv = df.to_csv(index=False).encode('utf-8-sig')
                st.download_button(
                    label="Exportar Auditor\u00eda a CSV",
                    data=csv,
                    file_name=f"auditoria_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv",
                    use_container_width=True,
                )
        else:
            st.info("No hay registros de auditor\u00eda para los filtros seleccionados.")
    except Exception as e:
        st.error(f"Error al cargar registros de auditor\u00eda: {e}")
