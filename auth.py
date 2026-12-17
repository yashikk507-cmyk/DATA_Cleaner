"""Supabase-backed per-user authentication for DataPilot.

Only the Supabase project URL and public anon key are used here. Never place a
service-role key in Streamlit secrets or in this application.
"""
from __future__ import annotations

import streamlit as st
from supabase import create_client


def _supabase_config():
    try:
        config = st.secrets["supabase"]
        url = str(config.get("url", "")).strip()
        anon_key = str(config.get("anon_key", "")).strip()
    except Exception:
        url = ""
        anon_key = ""
    if not url or not anon_key:
        st.error(
            "Individual sign-in is not configured yet. The app owner must add "
            "the Supabase project URL and anon key in Streamlit Cloud → Settings → Secrets."
        )
        st.stop()
    return url, anon_key


def _client():
    client = st.session_state.get("_datapilot_supabase_client")
    if client is None:
        url, anon_key = _supabase_config()
        client = create_client(url, anon_key)
        st.session_state["_datapilot_supabase_client"] = client
    return client


def require_login() -> None:
    """Require a distinct Supabase Auth identity for this Streamlit session."""
    client = _client()
    try:
        session = client.auth.get_session()
    except Exception:
        session = None

    if session is not None and getattr(session, "user", None) is not None:
        st.session_state["authenticated_user_id"] = session.user.id
        return

    st.title("DataPilot · Sign in")
    st.caption("Sign in with your own account, or create a new account to get started.")

    with st.form("datapilot_signin_form", clear_on_submit=False):
        email = st.text_input("Email address", key="datapilot_signin_email")
        password = st.text_input("Password", type="password", key="datapilot_signin_password")
        submitted = st.form_submit_button("Sign in", type="primary")
    if submitted:
        try:
            response = client.auth.sign_in_with_password(
                {"email": email.strip(), "password": password}
            )
            if response.session is None or response.user is None:
                st.error("Sign-in could not be completed. Check your details and email verification.")
            else:
                st.session_state["authenticated_user_id"] = response.user.id
                st.rerun()
        except Exception:
            st.error("Sign-in failed. Check your email, password and email verification.")

    st.divider()
    st.markdown("**New to DataPilot? Create your own account.**")
    with st.form("datapilot_signup_form", clear_on_submit=True):
        new_email = st.text_input("Email address", key="datapilot_signup_email")
        new_password = st.text_input("Create password", type="password", key="datapilot_signup_password")
        confirm_password = st.text_input("Confirm password", type="password", key="datapilot_signup_confirm")
        create_account = st.form_submit_button("Create account")
    if create_account:
        if not new_email.strip():
            st.error("Enter an email address.")
        elif len(new_password) < 12:
            st.error("Use a password with at least 12 characters.")
        elif new_password != confirm_password:
            st.error("The passwords do not match.")
        else:
            try:
                response = client.auth.sign_up(
                    {"email": new_email.strip(), "password": new_password}
                )
                if response.session is not None and response.user is not None:
                    st.session_state["authenticated_user_id"] = response.user.id
                    st.success("Account created.")
                    st.rerun()
                else:
                    st.success("Account created. Check your email to verify it, then sign in.")
            except Exception:
                st.error("Account creation failed. Check the email address or try again later.")
    st.stop()


def sign_out() -> None:
    """Revoke the current Supabase session and clear all per-user app state."""
    client = st.session_state.get("_datapilot_supabase_client")
    if client is not None:
        try:
            client.auth.sign_out()
        except Exception:
            # Clear local state even if the network is unavailable.
            pass
    st.session_state.clear()
