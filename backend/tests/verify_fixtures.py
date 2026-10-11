import json
from pathlib import Path

base = Path(__file__).resolve().parent / "fixtures"

baseline = json.loads((base / "baseline.json").read_text(encoding="utf-8-sig"))
modified = json.loads((base / "modified.json").read_text(encoding="utf-8-sig"))

assert "/api/users" in baseline["paths"]
assert "get" in baseline["paths"]["/api/users"]
assert modified["paths"] == {}

print("PASS: baseline contains GET /api/users")
print("PASS: modified specification has no endpoints")
print("PASS: both JSON files are valid")
