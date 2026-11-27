import os
import logging
import secrets

from pathlib import Path

import streamlit as st

from pulse_ui.utils.logs import setup_logging

_LOGGER = logging.getLogger("pulse_ui.server")  # run as __main__ by streamlit run

SCRIPT = Path(__file__).parent / "streamlit_app.py"
LOCAL_REDIRECT = "http://localhost:8501/oauth2callback"


def auth_from_env() -> dict:
    """Sign-in settings for `st.login` from the environment, or none to keep file secrets or guest-only mode.

    A Space with `hf_oauth: true` sets:
        1. OAUTH_CLIENT_ID
        2. OAUTH_CLIENT_SECRET
        3. OPENID_PROVIDER_URL
        4. SPACE_HOST
        5. SPACE_SIGNING_SECRET (or COOKIE_SECRET from .env)

    Elsewhere they come from an env file.
    """
    client_id = os.environ.get("OAUTH_CLIENT_ID")
    if not client_id:
        _LOGGER.info("Sign-in off: OAUTH_CLIENT_ID is not set")
        return {}

    host = os.environ.get("SPACE_HOST")
    redirect_uri = f"https://{host}/oauth2callback" if host else os.environ.get("OAUTH_REDIRECT_URI", LOCAL_REDIRECT)
    provider = os.environ.get("OPENID_PROVIDER_URL", "https://huggingface.co").rstrip("/")
    cookie_secret = os.environ.get("COOKIE_SECRET") or os.environ.get("SPACE_SIGNING_SECRET")

    if not cookie_secret:
        _LOGGER.warning(
            "Neither COOKIE_SECRET nor SPACE_SIGNING_SECRET is set: sign-ins last until the server restarts"
        )
        cookie_secret = secrets.token_hex(32)
    _LOGGER.info("Sign-in with Hugging Face on, returning to %s", redirect_uri)

    return {
        "auth": {
            "redirect_uri": redirect_uri,
            "cookie_secret": cookie_secret,
            "huggingface": {
                "client_id": client_id,
                "client_secret": os.environ["OAUTH_CLIENT_SECRET"],
                "server_metadata_url": f"{provider}/.well-known/openid-configuration",
                "client_kwargs": {"scope": "openid profile", "prompt": "consent"},
            },
        }
    }


setup_logging()
app = st.App(str(SCRIPT), secrets=auth_from_env())
