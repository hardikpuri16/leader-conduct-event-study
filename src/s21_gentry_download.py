"""Step 2.1a: download Gentry et al. CEO dismissal database (Zenodo record 23328926, v. 26Nov25)."""
import hashlib
from common import RAW, download

BASE = "https://zenodo.org/api/records/23328926/files/"
FILES = {
    "CEO Dismissal Dataset Excel 26Nov25.xlsx": "bde3e0c66ff9f80704a8a608fc1b9374",
    "CEO Dismissal Database Documentation 26Nov25.docx": "6f3e6a2117243acedef38437d73e146f",
}
for name, md5 in FILES.items():
    dest = RAW/"gentry"/name
    rec = download(BASE + name.replace(" ", "%20") + "/content", dest, note="Gentry v26Nov25, CC BY 4.0")
    got = hashlib.md5(dest.read_bytes()).hexdigest()
    assert got == md5, f"md5 mismatch for {name}: {got}"
    print("ok", name, rec["bytes"])
