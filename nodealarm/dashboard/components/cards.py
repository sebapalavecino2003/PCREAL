import streamlit as st


def metric_card(label, value, delta=None, alert_level=None):
    color = {
        'normal': '#4CAF50',
        'warning': '#FF9800',
        'critical': '#F44336',
    }.get(alert_level, '#4CAF50') if alert_level else '#4CAF50'

    delta_html = f'<span style="color: {color}; font-size: 0.85rem;">{delta}</span>' if delta else ''
    st.markdown(
        f'''
        <div class="metric-card" style="background: #1a1d23; border: 1px solid #2d2d2d; '
             f'border-radius: 8px; padding: 1rem; margin: 0.5rem 0;">
            <p style="color: #888; font-size: 0.85rem; margin: 0;">{label}</p>
            <h2 style="color: #fff; margin: 0.25rem 0;">{value}</h2>
            {delta_html}
        </div>
        ''',
        unsafe_allow_html=True,
    )


def status_badge(status):
    colors = {
        'online': '#4CAF50',
        'offline': '#F44336',
        'warning': '#FF9800',
        'critical': '#F44336',
    }
    color = colors.get(status, '#888')
    return f'<span style="background: {color}22; color: {color}; padding: 2px 8px; border-radius: 4px; font-size: 0.8rem;">{status}</span>'
