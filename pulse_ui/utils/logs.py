import logging

import streamlit as st

FORMAT = "%(asctime)s %(levelname) -7s %(name)s: %(message)s"


def setup_logging() -> None:
    """PULSE's loggers print to the console in Streamlit's default format, at its `logger.level`; once per process."""
    formatter = logging.Formatter(FORMAT)
    formatter.default_msec_format = "%s.%03d"
    for name in ("pulse", "pulse_ui"):
        logger = logging.getLogger(name)
        if logger.handlers:
            continue
        handler = logging.StreamHandler()
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        logger.setLevel(st.get_option("logger.level").upper())
        logger.propagate = False
