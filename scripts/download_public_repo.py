"""Download the fixed public example. Never installs or executes its contents."""

import hashlib
import json
import urllib.request
from pathlib import Path

root = Path(__file__).resolve().parents[1]
meta = json.loads((root / "sample_data/public_repo.json").read_text())
request = urllib.request.Request(meta["archive_url"], headers={"User-Agent": "OpsLens-setup/0.1"})
with urllib.request.urlopen(request, timeout=60) as response:
    content = response.read(5_000_001)
if len(content) > 5_000_000 or hashlib.sha256(content).hexdigest() != meta["archive_sha256"]:
    raise SystemExit(
        "Archive differs from tested bytes. Inspect the upstream source before updating provenance."
    )
(root / "sample_data/bonobo-public.zip").write_bytes(content)
print("Downloaded and checksum-verified Bonobo commit", meta["commit"])
