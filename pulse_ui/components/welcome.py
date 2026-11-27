import re

from typing import Literal, NamedTuple

import streamlit as st

from pulse_ui.session import LOCAL, account, signed_in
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
    if account.mode is None and not signed_in():
        _welcome()


def status() -> None:
    """Who is using this session: the Hugging Face user, or Guest until the dialog is answered; Switch starts over."""
    with st.container(
        border=True, horizontal=True, horizontal_alignment="distribute", vertical_alignment="center", gap="small"
    ):
        with st.container(width="content", horizontal=True, vertical_alignment="center", gap="small"):
            if signed_in():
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
    embedded = _embedded()

    if st.button("Continue as guest", key="enter_guest", icon=Icon.guest, width="stretch"):
        _enter("guest")
    st.caption(MODES["guest"].about)

    if st.button(
        f"Sign in with Hugging Face {Icon.hugging_face}",
        key="sign_in",
        icon=Icon.sign_in,
        type="primary",
        width="stretch",
        disabled=not signs_in or embedded,
        help=_sign_in_help(signs_in, embedded),
    ):
        st.login(PROVIDER)
    if signs_in and embedded:
        st.caption(f"{SIGN_IN_ABOUT}  \n[Open PULSE in its own tab]({_own_tab_url()}) to sign in.")
    else:
        st.caption(SIGN_IN_ABOUT)


def _embedded() -> bool:
    """Shown inside another page: with `?embed=true`, or by a Hugging Face Space page, which adds `?__theme`."""
    return bool(st.context.is_embedded) or "__theme" in st.query_params


def _sign_in_help(signs_in: bool, embedded: bool) -> str | None:
    if not signs_in:
        return "Sign-in isn't set up on this server"
    if embedded:
        return "Embedded pages can't keep the sign-in cookie: sign in from PULSE's own tab"
    return None


def _own_tab_url() -> str:
    """This app's address without `?embed=true` and other query parameters."""
    return str(st.context.url).split("?", 1)[0]


def _username() -> str:
    return str(st.user.get("preferred_username") or st.user.get("name") or "Signed in")


def _switch() -> None:
    """Back to the storage dialog: a signed-in user signs out, which also starts a new session."""
    if signed_in():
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
