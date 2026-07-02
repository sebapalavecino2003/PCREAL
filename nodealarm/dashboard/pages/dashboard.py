import time
import pandas as pd
import plotly.express as px
import requests
import streamlit as st
from components.cards import metric_card


@st.cache_data(ttl=4)
def fetch_dashboard_data(api_base):
    averages = requests.get(
        f"{api_base}/telemetry/averages/", timeout=5
    ).json()
    latest = requests.get(
        f"{api_base}/telemetry/latest/", timeout=5
    ).json()
    return averages, latest


@st.cache_data(ttl=4)
def fetch_historical_data(api_base, node_id):
    resp = requests.get(
        f"{api_base}/telemetry/historical/?node_id={node_id}&hours=24",
        timeout=5,
    )
    resp.raise_for_status()
    return resp.json()


def render():
    st.title("Panel Principal")

    api_base = st.session_state.api_base_url.rstrip('/')

    try:
        averages, latest = fetch_dashboard_data(api_base)
        data_ok = True
        st.session_state.cached_averages = averages
        st.session_state.cached_latest = latest
    except Exception:
        averages = st.session_state.get('cached_averages')
        latest = st.session_state.get('cached_latest')
        data_ok = False

    if not data_ok:
        if averages is None:
            st.warning("Sin conexión con el servidor")
            return
        st.warning("Sin conexión con el servidor — mostrando últimos datos conocidos")

    row1 = st.columns(3)
    with row1[0]:
        metric_card("Total Nodos", averages['total_nodes'])
    with row1[1]:
        metric_card("Nodos Online", averages['online_nodes'])
    with row1[2]:
        metric_card("Nodos Offline", averages['offline_nodes'])

    row2 = st.columns(3)
    with row2[0]:
        level = 'warning' if averages['active_alerts'] > 0 else 'normal'
        metric_card("Alertas Activas", averages['active_alerts'], alert_level=level)
    with row2[1]:
        metric_card("Temp. Promedio", f"{averages['avg_temperature']}°C")
    with row2[2]:
        metric_card("Humedad Promedio", f"{averages['avg_humidity']}%")

    # --- Alertas expandable section ---
    try:
        active_resp = requests.get(
            f"{api_base}/telemetry/active-alerts/", timeout=5
        )
        active_alerts = active_resp.json().get('alerts', [])
    except Exception:
        active_alerts = []

    if active_alerts:
        with st.expander(f"Alertas activas ({len(active_alerts)})"):
            for alert in active_alerts[:5]:
                st.markdown(
                    f"**{alert.get('node_name', '—')}** — "
                    f"{alert.get('type', '—')} — "
                    f"{alert.get('level', '—')}"
                )
    else:
        st.success("No hay alertas activas")

    # --- Per-node selector ---
    node_names = [entry['node_name'] for entry in latest] if latest else []
    selected_node = st.selectbox(
        "Seleccionar nodo",
        options=node_names if node_names else ["—"],
    )

    # --- Historical charts ---
    if selected_node and selected_node != "—":
        try:
            historical = fetch_historical_data(api_base, selected_node)
        except Exception:
            historical = None

        if historical:
            df_hist = pd.DataFrame(historical)

            if not df_hist.empty:
                fig_temp = px.line(
                    df_hist, x='timestamp', y='temperature',
                    title=None, labels={'temperature': '°C'},
                    color_discrete_sequence=['#FF5722'],
                )
                fig_temp.update_layout(
                    template='plotly_dark', height=300,
                    margin=dict(l=0, r=0, t=10, b=0),
                    showlegend=False,
                    xaxis=dict(tickformat='%H:%M'),
                    yaxis=dict(title='°C'),
                )
                st.subheader("Temperatura")
                st.plotly_chart(fig_temp, use_container_width=True)

                fig_hum = px.line(
                    df_hist, x='timestamp', y='humidity',
                    title=None, labels={'humidity': '%'},
                    color_discrete_sequence=['#2196F3'],
                )
                fig_hum.update_layout(
                    template='plotly_dark', height=300,
                    margin=dict(l=0, r=0, t=10, b=0),
                    showlegend=False,
                    xaxis=dict(tickformat='%H:%M'),
                    yaxis=dict(title='%'),
                )
                st.subheader("Humedad")
                st.plotly_chart(fig_hum, use_container_width=True)

                fig_gas = px.line(
                    df_hist, x='timestamp', y='gas',
                    title=None, labels={'gas': 'ppm'},
                    color_discrete_sequence=['#9C27B0'],
                )
                fig_gas.update_layout(
                    template='plotly_dark', height=300,
                    margin=dict(l=0, r=0, t=10, b=0),
                    showlegend=False,
                    xaxis=dict(tickformat='%H:%M'),
                    yaxis=dict(title='ppm'),
                )
                st.subheader("Gas")
                st.plotly_chart(fig_gas, use_container_width=True)
            else:
                st.info(f"No hay datos históricos para {selected_node} en las últimas 24h")

    st.subheader("Telemetría en Tiempo Real")

    if not latest:
        st.info("No hay datos de telemetría disponibles.")
        return

    rows = []
    for entry in latest:
        rows.append({
            "Nombre": entry['node_name'],
            "Estado": "Online" if entry['is_online'] else "Offline",
            "Temperatura": entry.get('temperature'),
            "Humedad": entry.get('humidity'),
            "Gas": int(entry['gas']) if entry.get('gas') is not None else None,
            "Llama": "Sí" if entry.get('flame') else "No",
            "Última vez": entry['timestamp'],
        })

    rows.sort(key=lambda r: (0 if r["Estado"] == "Online" else 1, r["Nombre"]))
    df = pd.DataFrame(rows)

    st.dataframe(
        df,
        column_config={
            "Nombre": st.column_config.TextColumn("Nombre"),
            "Estado": st.column_config.TextColumn("Estado"),
            "Temperatura": st.column_config.NumberColumn(
                "Temperatura", format="%.1f °C",
            ),
            "Humedad": st.column_config.NumberColumn(
                "Humedad", format="%.1f %%",
            ),
            "Gas": st.column_config.NumberColumn("Gas", format="%d"),
            "Llama": st.column_config.TextColumn("Llama"),
            "Última vez": st.column_config.DatetimeColumn(
                "Última vez", format="DD/MM/YY HH:mm:ss",
            ),
        },
        hide_index=True,
        use_container_width=True,
    )

    # CSV Export
    if latest:
        st.subheader("Exportar Datos")
        df_export = pd.DataFrame(latest)
        df_export_csv = df_export.to_csv(index=False).encode('utf-8-sig')
        st.download_button(
            label="Exportar Telemetría a CSV",
            data=df_export_csv,
            file_name=f"telemetria_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv",
            use_container_width=True,
        )

    # Auto-refresh every 5 seconds
    time.sleep(5)
    st.rerun()
