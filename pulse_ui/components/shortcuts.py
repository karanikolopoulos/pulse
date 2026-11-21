import streamlit as st
import streamlit_hotkeys as hotkeys

SHORTCUTS = {
    "palette": [
        {
            "key": "k",
            "ctrl": True,
            "prevent_default": True,
            "help": "Show keyboard shortcuts",
        },
    ],
    "save": [
        {
            "key": "s",
            "ctrl": True,
            "prevent_default": True,
            "help": "Save Poll configuration",
        },
    ],
    "rank": [
        {
            "key": "r",
            "ctrl": True,
            "prevent_default": True,
            "help": "Rank completions",
        }
    ],
    "run": [
        {
            "key": "Enter",
            "ctrl": True,
            "prevent_default": True,
            "help": "Run Poll task",
        }
    ],
}


@st.dialog("Keyboard shortcuts", on_dismiss=st.rerun)
def _shortcuts():
    hotkeys.legend()


def activate() -> None:
    """Listen for the shortcuts; Ctrl+K shows them."""
    hotkeys.activate(SHORTCUTS, key="global")
    if hotkeys.pressed("palette"):
        _shortcuts()


def pressed(name: str) -> bool:
    """Whether a shortcut was pressed for this run; call after `activate`."""
    return hotkeys.pressed(name)
