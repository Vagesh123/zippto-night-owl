"""Extract only allowlisted data. Run from the repository root, e.g. python prepare.py my.zip."""
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile
from io import BytesIO
import sys
import hashlib

URL = "https://github.com/neeraj0786/aiopen-r2-datasets/releases/download/v1/zippto_night_owl_v1.zip"
# A content-pinned copy of the original contest archive, used only when explicitly requested.
MIRROR = "https://raw.githubusercontent.com/AbinTAbey/Zippto-Night-Owl/74a4de898548a0552b4ac2a49cce981421807916/zippto_night_owl_v1.zip"
RELEASE_BLOB = "e568c0ac5b5ab442f3081a56ee1d85a1e3893ea7"
FILES = ("cost_sheet.json", "customers.csv", "cost_rider_by_hour.csv", "orders.csv",
         "experiment_assignment.csv", "stores.csv", "riders.csv")

def extract(b):
    # Git object identifier for version checking, not a signature.
    blob = hashlib.sha1(b"blob " + str(len(b)).encode() + b"\0" + b).hexdigest()
    print("Archive", blob)
    if blob != RELEASE_BLOB:
        raise ValueError("Different archive. Inspect the revised release before using the v1 results.")
    dest = Path("data/raw")
    dest.mkdir(parents=True, exist_ok=True)
    with ZipFile(BytesIO(b)) as z:
        print("All archive members", z.namelist())
        for name in FILES:
            [src] = [v for v in z.namelist() if Path(v).name == name]
            (dest / name).write_bytes(z.read(src))

if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv)>1 else "--official"
    if arg in ("--official","--mirror"):
        with urlopen(MIRROR if arg == "--mirror" else URL, timeout=60) as response:
            payload = response.read()
    else:
        payload = Path(arg).read_bytes()
    extract(payload)
