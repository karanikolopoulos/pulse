import os

from pathlib import Path

PACKAGE = Path(__file__).resolve().parent.parent
ROOT = PACKAGE.parent

# local folder, mounted bucket, or fsspec URL (e.g. hf://buckets/<user>/<bucket>)
EXAMPLES = os.environ.get("PULSE_EXAMPLES_DIR") or str(ROOT / "data" / "examples")
# one folder per signed-in user, under a local folder or fsspec URL alike
USERS = os.environ.get("PULSE_USERS_DIR") or str(ROOT / "data" / "users")
