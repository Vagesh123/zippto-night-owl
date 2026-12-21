"""Extract only allowlisted data. Run from the repository root, e.g. python prepare.py my.zip."""
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile
from io import BytesIO
import sys
import hashlib

URL = "https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip"
# A content-pinned copy of the original contest archive, used only when explicitly requested.
MIRROR = "https://raw.githubusercontent.com/AbinTAbey/Zippto-Night-Owl/74a4de898548a0552b4ac2a49cce981421807916/zippto_night_owl_v1.zip"
FILES = ("cost_sheet.json", "customers.csv", "cost_rider_by_hour.csv", "orders.csv",
         "experiment_assignment.csv", "stores.csv", "riders.csv")

# Pin the seven supplied v1.1 inputs individually so ZIP metadata can change.
DIGESTS = {'cost_rider_by_hour.csv': '4f8ba6517b8b0ee5b9c973fd2251528237cc6de68f49ccd79a35f2b010ec9340',
           'cost_sheet.json': 'fc6edd8559a59e517c8d1db386a632f9e3e6b2519b9c3c671a541ebe90a920e7',
           'customers.csv': '27f8a912c85715843d158ba13d9fd1bff4f69c5de262e88b216a5da3da02323a',
           'experiment_assignment.csv': '93f293de82d980d78f0d2a9793a25604db3c3939819ba5575467c3433e50a721',
           'orders.csv': 'edc4f4fe34450a0651fdc2e34a60a2aca5d440c7de36e5461391f58b191b643a',
           'riders.csv': '08f1467ad0ae74ebe0b993a83b5646badde1343a4dbf73bbf1af531f36f2bfa9',
           'stores.csv': '1cb786716e2d85a68eefa7f1b2af90df827f821b33f6dbe6423703759534adfc'}

def extract(b):
    with ZipFile(BytesIO(b)) as z:
        checked = {}
        for name in FILES:
            [src] = [v for v in z.namelist() if Path(v).name == name]
            payload = z.read(src)
            if hashlib.sha256(payload).hexdigest() != DIGESTS[name]:
                raise ValueError(f"{name} differs from v1.1. Inspect before rebuilding.")
            checked[name] = payload
    dest = Path("data/raw")
    dest.mkdir(parents=True, exist_ok=True)
    for name, payload in checked.items():
        (dest/name).write_bytes(payload)
    print("Verified seven v1.1 inputs")

if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv)>1 else "--official"
    if arg in ("--official","--mirror"):
        with urlopen(MIRROR if arg == "--mirror" else URL, timeout=60) as response:
            payload = response.read()
    else:
        payload = Path(arg).read_bytes()
    extract(payload)
