import os
import sys
import argparse
import subprocess

from pathlib import Path

APP_PATH = Path(__file__).parent / "server.py"


def run():
    parser = argparse.ArgumentParser(
        prog="pulse", description="Run the PULSE app; other arguments go to streamlit run."
    )
    parser.add_argument(
        "--local",
        action="store_true",
        help="one user on the examples folder (PULSE_EXAMPLES_DIR, else data/examples/), without the storage dialog",
    )
    args, streamlit_args = parser.parse_known_args()

    env = {**os.environ, "PULSE_LOCAL": "1"} if args.local else None
    cmd = [sys.executable, "-m", "streamlit", "run", str(APP_PATH), *streamlit_args]
    subprocess.run(cmd, check=True, env=env)


if __name__ == "__main__":
    run()
