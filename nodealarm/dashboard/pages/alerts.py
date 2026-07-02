import html
import streamlit as st
import requests
import pandas as pd
from components.cards import metric_card, status_badge


@st.cache_data(ttl=4)
def fetch_active_alerts(api_base):
    resp = requests.get(f"{api_base}/telemetry/active-alerts/", timeout=5)
    resp.raise_for_status()
    return resp.json().get('alerts', [])


@st.cache_data(ttl=10)
def fetch_historical_alerts(api_base, node_id=None, days=7, page=1):
    params = {'days': days, 'page': page}
    if node_id:
        params['node_id'] = node_id
    resp = requests.get(f"{api_base}/telemetry/alerts/historical/", params=params, timeout=5)
    resp.raise_for_status()
    return resp.json()


def render():
    st.title("Alertas")
    api_base = st.session_state.api_base_url.rstrip('/')

    tab1, tab2 = st.tabs(["Activas", "Historial"])

    with tab1:
        try:
            alerts = fetch_active_alerts(api_base)
            if alerts:
                for alert in alerts:
                    col1, col2, col3 = st.columns([2, 1, 3])
                    with col1:
                        st.markdown(f"**{alert.get('node_name', '—')}**")
                    with col2:
                        level = html.escape(str(alert.get('level', '—')))
                        st.markdown(status_badge(level), unsafe_allow_html=True)
                    with col3:
                        st.caption(
                            f"{alert.get('type', '—')} — "
                            f"{alert.get('value', '—')} — "
                            f"{alert.get('message', '—')}"
                        )
                    st.divider()
            else:
                st.success("No hay alertas activas.")
        except Exception as e:
            st.error(f"Error al cargar alertas activas: {e}")

    with tab2:
        try:
            historical = fetch_historical_alerts(api_base)
            results = historical.get('results', [])
            if results:
                df = pd.DataFrame(results)
                df['created_at'] = pd.to_datetime(df['created_at'])
                df = df.rename(columns={
                    'node_name': 'Nodo', 'type': 'Tipo',
                    'level': 'Severidad', 'value': 'Valor',
                    'created_at': 'Fecha'
                })
                st.dataframe(
                    df[['Nodo', 'Tipo', 'Severidad', 'Valor', 'Fecha']],
                    use_container_width=True, hide_index=True
                )
                total = historical.get('count', 0)
                st.caption(f"Total: {total} alertas")

                if not df.empty:
                    csv_df = df[['Nodo', 'Tipo', 'Severidad', 'Valor', 'Fecha']].copy()
                    csv = csv_df.to_csv(index=False).encode('utf-8-sig')
                    st.download_button(
                        label="Exportar Alertas a CSV",
                        data=csv,
                        file_name=f"alertas_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.csv",
                        mime="text/csv",
                        use_container_width=True,
                    )
            else:
                st.info("No hay historial de alertas.")
        except Exception as e:
            st.error(f"Error al cargar historial de alertas: {e}")
