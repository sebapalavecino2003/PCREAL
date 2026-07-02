import streamlit as st


def render_navbar():
    cols = st.columns([1, 5, 1])
    with cols[0]:
        st.markdown('### NodeAlert')
    with cols[2]:
        if st.session_state.get('user'):
            st.markdown(f'👤 {st.session_state.user}')
