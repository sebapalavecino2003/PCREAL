import streamlit as st
import requests


def get_session():
    if 'http_session' not in st.session_state:
        st.session_state.http_session = requests.Session()
    return st.session_state.http_session


def clear_session():
    if 'http_session' in st.session_state:
        st.session_state.http_session.cookies.clear()
        st.session_state.http_session.close()
        del st.session_state.http_session


def get(path, **kwargs):
    return _request('GET', path, **kwargs)


def post(path, **kwargs):
    return _request('POST', path, **kwargs)


def put(path, **kwargs):
    return _request('PUT', path, **kwargs)


def patch(path, **kwargs):
    return _request('PATCH', path, **kwargs)


def delete(path, **kwargs):
    return _request('DELETE', path, **kwargs)


def _request(method, path, **kwargs):
    api_base = st.session_state.api_base_url.rstrip('/')
    kwargs.setdefault('timeout', 5)
    session = get_session()
    return session.request(method, f'{api_base}{path}', **kwargs)
