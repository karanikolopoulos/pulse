import re

from typing import Literal, NamedTuple

import streamlit as st

from pulse_ui.session import LOCAL, account
from pulse_ui.utils.tools import Icon


class Mode(NamedTuple):
    name: str
    icon: str
    about: str


MODES = {
    "guest": Mode("Guest", Icon.guest, "Try PULSE with the example polls. Changes kept in-session."),
    "local": Mode("Data folder", Icon.local, "The data folder on this machine, started with `pulse --local`."),
}
SIGN_IN_ABOUT = "Persistent storage between visits, stored in a bucket."
PROVIDER = "huggingface"  # [auth.huggingface] in secrets.toml
_MARKDOWN = re.compile(r"([\\`*_{}\[\]()#+\-.!|~:<>])")


def require_mode() -> None:
    """Opens the storage dialog for a session that hasn't chosen yet; the page still renders behind it, as a guest."""
    if account.mode is None and not _signed_in():
        _welcome()


def status() -> None:
    """Who is using this session: the Hugging Face user, or Guest until the dialog is answered; Switch starts over."""
    with st.container(
        border=True, horizontal=True, horizontal_alignment="distribute", vertical_alignment="center", gap="small"
    ):
        with st.container(width="content", horizontal=True, wrap=False, vertical_alignment="center", gap="small"):
            if _signed_in():
                if picture := st.user.get("picture"):
                    st.image(str(picture), width=24)
                st.markdown(f":small[**{_MARKDOWN.sub(r'\\\1', _username())}**]")
            else:
                mode = MODES[account.mode or "guest"]
                st.markdown(f":small[{mode.icon} **{mode.name}**]")
        if st.button(
            "Switch",
            key="switch_mode",
            icon=Icon.switch,
            type="primary",
            disabled=LOCAL,
            help="Started with `pulse --local`: one user on the data folder" if LOCAL else None,
        ):
            _switch()


@st.dialog("Select storage", dismissible=False)
def _welcome() -> None:
    signs_in = _sign_in_configured()

    if st.button("Continue as guest", key="enter_guest", icon=Icon.guest, width="stretch"):
        _enter("guest")
    st.caption(MODES["guest"].about)

    if st.button(
        f"Sign in with Hugging Face {Icon.hugging_face}",
        key="sign_in",
        icon=Icon.sign_in,
        type="primary",
        width="stretch",
        disabled=not signs_in,
        help=None if signs_in else "Sign-in isn't set up on this server",
    ):
        st.login(PROVIDER)
    st.caption(SIGN_IN_ABOUT)


def _signed_in() -> bool:
    return bool(st.user.get("is_logged_in", False))


def _username() -> str:
    return str(st.user.get("preferred_username") or st.user.get("name") or "Signed in")


def _switch() -> None:
    """Back to the storage dialog: a signed-in user signs out, which also starts a new session."""
    if _signed_in():
        st.logout()
    else:
        st.session_state.clear()
        st.rerun()


def _enter(mode: Literal["guest"]) -> None:
    account.mode = mode
    st.rerun()


def _sign_in_configured() -> bool:
    try:
        return "auth" in st.secrets
    except FileNotFoundError:
        return False
