"""Phase 6: assert CODEBOOK §1.3 and §12.1 match the hashes locked in §14 (2026-12-18). Import before any P step."""
import hashlib
from pathlib import Path

LOCK = {"1.3": "9e90090afd0d95fe3c5a20123e25a01048ecb5437ef982801a32f7875aa7c02e", "12.1": "4ac3f1917262ac84824847c26f3fb39f73607b78341445d4f91b038fe7cc9a12"}
d = (Path(__file__).resolve().parents[1]/"CODEBOOK.md").read_text()
s13 = d[d.index("### 1.3 Personal shocks"):d.index("---\n\n## 2. Unit of observation")]
s121 = d[d.index("### 12.1 Personal-shock hypotheses"):d.index("\n---\n\n## 13. Event log columns")]
assert hashlib.sha256(s13.encode()).hexdigest() == LOCK["1.3"], "CODEBOOK §1.3 changed since the Phase 6 lock"
assert hashlib.sha256(s121.encode()).hexdigest() == LOCK["12.1"], "CODEBOOK §12.1 changed since the Phase 6 lock"
