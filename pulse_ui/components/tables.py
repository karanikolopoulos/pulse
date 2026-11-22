"""Personas and completions tables: a picker with create, view/edit and delete dialogs."""

import pandas as pd
import streamlit as st

from streamlit.runtime.uploaded_file_manager import UploadedFile

from pulse_ui.session import app, form
from pulse.domain.poll import TableKind
from pulse_ui.utils.notify import notify, attempt


def picker(kind: TableKind) -> None:
    """Select a table of this kind for the poll, or create, edit or delete one."""
    create, edit, delete = _DIALOGS[kind]
    field = f"{kind}_table"

    with st.container(gap="xxsmall"):  # the selectbox and its buttons, alike for both kinds
        st.selectbox(label=f"Select {kind}", options=app().tables.names(kind=kind), index=None, **form.bind(field))

        selected = getattr(form, field)
        with st.container(horizontal=True):
            if st.button("Create", icon=":material/add:", key=f"{kind}_create", width="stretch"):
                create()
            if st.button(
                "View/edit",
                icon=":material/edit:",
                disabled=not selected,
                key=f"{kind}_edit",
                width="stretch",
            ):
                edit(selected)
            if st.button(
                "Delete",
                icon=":material/delete:",
                disabled=not selected,
                key=f"{kind}_delete",
                width="stretch",
            ):
                delete(selected)


def _create(kind: TableKind, default_columns: list[str] | None = None, column_placeholder: str = "") -> None:
    name = st.text_input("Name")
    uploaded_file = st.file_uploader(f"Upload {kind} file", type=("csv", "json"))

    columns = None
    if uploaded_file:
        try:
            df = _read_upload(uploaded_file)
        except Exception as e:
            st.error(f"Failed to read file: {e}. Upload another file, or type the rows below.")
            df = pd.DataFrame(columns=default_columns or [])
    else:
        if default_columns:
            columns = default_columns
        else:
            columns_input = st.text_input("Columns (comma-separated)", placeholder=column_placeholder)
            columns = list(dict.fromkeys(c.strip() for c in columns_input.split(",") if c.strip()))  # unique, non-empty
        df = pd.DataFrame(columns=columns)

    changed = st.data_editor(df, num_rows="dynamic")

    if st.button("Save") and attempt(
        app().tables.add, kind=kind, name=name, df=changed.reset_index(drop=True), show=st.error
    ):
        notify(f"Created {kind} '{name}'")
        st.rerun()


def _edit(kind: TableKind, name: str) -> None:
    st.markdown(f"**{name.capitalize()}**")
    changed = st.data_editor(app().tables.get(kind=kind, name=name), num_rows="dynamic")

    if st.button("Save") and attempt(app().tables.update, kind=kind, name=name, df=changed, show=st.error):
        notify(f"Updated {kind} '{name}'")
        st.rerun()


def _delete(kind: TableKind, name: str) -> None:
    st.error(f"Confirm: Delete {kind} '{name}'?")
    if st.button("Confirm") and attempt(app().tables.delete, kind=kind, name=name, show=st.error):
        setattr(form, f"{kind}_table", None)
        notify(f"Deleted {kind} '{name}'")
        st.rerun()


def _read_upload(uploaded_file: UploadedFile) -> pd.DataFrame:
    if uploaded_file.name.endswith(".json"):
        return pd.read_json(uploaded_file)
    if uploaded_file.name.endswith(".csv"):
        return pd.read_csv(uploaded_file)
    raise ValueError("Unsupported file type. Use CSV or JSON.")


@st.dialog("Create persona table", width="large", on_dismiss=st.rerun)
def _create_personas() -> None:
    _create(kind="personas", column_placeholder="demographic, group, persona")


@st.dialog("Edit persona table", width="large", on_dismiss=st.rerun)
def _edit_personas(name: str) -> None:
    _edit(kind="personas", name=name)


@st.dialog("Delete persona table", width="small", on_dismiss=st.rerun)
def _delete_personas(name: str) -> None:
    _delete(kind="personas", name=name)


@st.dialog("Create completion table", width="large", on_dismiss=st.rerun)
def _create_completions() -> None:
    _create(kind="completions", default_columns=["A", "B", "alias"], column_placeholder="A, B, alias")


@st.dialog("Edit completion table", width="large", on_dismiss=st.rerun)
def _edit_completions(name: str) -> None:
    _edit(kind="completions", name=name)


@st.dialog("Delete completion table", width="small", on_dismiss=st.rerun)
def _delete_completions(name: str) -> None:
    _delete(kind="completions", name=name)


_DIALOGS = {
    "personas": (_create_personas, _edit_personas, _delete_personas),
    "completions": (_create_completions, _edit_completions, _delete_completions),
}
