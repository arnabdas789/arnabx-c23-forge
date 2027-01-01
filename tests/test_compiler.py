import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from arnabxc import parse_and_compile
rep, wasm = parse_and_compile("@plugin schema P { x: int; }\nint main() { return 20 + 22; }")
assert rep["ok"] and rep["returnValue"] == 42 and rep["ast"]["pluginsExpanded"] and wasm[:4] == b"\x00asm"
print("PASS: return=42, wasm_bytes=", len(wasm))
