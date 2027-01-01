#!/usr/bin/env python3
import argparse, json, re, sys

TOKEN_SPEC = [
    ("PREPROC", r"#[^\n]*"),
    ("COMMENT", r"//[^\n]*|/\*[\s\S]*?\*/"),
    ("KW",      r"\b(?:int|void|return|if|else|while|for|const|constexpr|auto|struct|plugin)\b"),
    ("NUM",     r"\b\d+\b"),
    ("ID",      r"\b[A-Za-z_]\w*\b"),
    ("OP",      r"==|!=|<=|>=|&&|\|\||->|[+\-*/%=<>!&|^~]"),
    ("PUNC",    r"[(){}\[\];,.]"),
    ("WS",      r"\s+"),
]
MASTER_RE = re.compile("|".join(f"(?P<{n}>{p})" for n, p in TOKEN_SPEC))

def lex(src):
    toks, diags, line, col, pos = [], [], 1, 1, 0
    while pos < len(src):
        m = MASTER_RE.match(src, pos)
        if not m:
            diags.append({"level": "error", "line": line, "col": col, "msg": f"Unexpected '{src[pos]}'"})
            pos += 1; col += 1; continue
        k, v = m.lastgroup, m.group()
        if k not in ("WS", "COMMENT", "PREPROC"):
            toks.append({"type": k, "value": v, "line": line, "col": col})
        nl = v.count("\n")
        if nl: line += nl; col = len(v) - v.rfind("\n")
        else: col += len(v)
        pos = m.end()
    return toks, diags

def expand_plugins(src):
    def repl(m):
        fields = [f"  {x.split(':')[1].strip()} {x.split(':')[0].strip()};" for x in m.group(2).split(";") if ":" in x]
        return f"struct {m.group(1)} {{\n" + "\n".join(fields) + "\n}};"
    return re.sub(r"@plugin\s+schema\s+(\w+)\s*\{([^}]*)\}", repl, src)

def fold_const(expr):
    if len(expr) == 3 and expr[0]["type"] == "NUM" and expr[2]["type"] == "NUM":
        a, op, b = int(expr[0]["value"]), expr[1]["value"], int(expr[2]["value"])
        ops = {"+": a + b, "-": a - b, "*": a * b, "/": a // b if b else 0}
        if op in ops:
            return [{"type": "NUM", "value": str(ops[op]), "folded": True}]
    return expr

def sleb128(val):
    out = bytearray()
    while True:
        b = val & 0x7F; val >>= 7
        if (val == 0 and (b & 0x40) == 0) or (val == -1 and (b & 0x40) != 0):
            out.append(b); break
        out.append(b | 0x80)
    return bytes(out)

def build_wasm(ret_val):
    body = b"\x00\x41" + sleb128(ret_val) + b"\x0b"
    cp = b"\x01" + bytes([len(body)]) + body
    return b"\x00asm\x01\x00\x00\x00\x01\x05\x01\x60\x00\x01\x7f\x03\x02\x01\x00\x07\x08\x01\x04main\x00\x00\x0a" + bytes([len(cp)]) + cp

def parse_and_compile(src):
    exp = expand_plugins(src)
    toks, diags = lex(exp)
    ast = {"kind": "TranslationUnit", "functions": [], "pluginsExpanded": exp != src}
    i = 0
    while i < len(toks):
        if toks[i]["type"] == "KW" and toks[i]["value"] in ("int", "void") and i + 2 < len(toks) and toks[i+1]["type"] == "ID" and toks[i+2]["value"] == "(":
            rt, fn = toks[i]["value"], toks[i+1]["value"]
            while i < len(toks) and toks[i]["value"] != "{": i += 1
            i += 1; body = []
            while i < len(toks) and toks[i]["value"] != "}":
                if toks[i]["type"] == "KW" and toks[i]["value"] == "return":
                    i += 1; expr = []
                    while i < len(toks) and toks[i]["value"] != ";": expr.append(toks[i]); i += 1
                    body.append({"stmt": "ReturnStmt", "expr": fold_const(expr)})
                i += 1
            ast["functions"].append({"name": fn, "returnType": rt, "body": body})
        i += 1
    rv = 0
    for f in ast["functions"]:
        if f["name"] == "main" and f["body"] and f["body"][0]["expr"] and f["body"][0]["expr"][0]["type"] == "NUM":
            rv = int(f["body"][0]["expr"][0]["value"])
    wasm = build_wasm(rv)
    return {"ok": not diags, "diagnostics": diags, "ast": ast, "returnValue": rv, "wasmHex": wasm.hex(), "wasmSize": len(wasm)}, wasm

def main():
    p = argparse.ArgumentParser(prog="arnabxc")
    p.add_argument("input"); p.add_argument("-o", "--output", default="out.wasm"); p.add_argument("--json", action="store_true")
    a = p.parse_args()
    rep, wasm = parse_and_compile(open(a.input).read())
    open(a.output, "wb").write(wasm)
    print(json.dumps(rep, indent=2) if a.json else f"[arnabxc] {a.input} -> {a.output} ({rep['wasmSize']}B, ret={rep['returnValue']})")
    sys.exit(0 if rep["ok"] else 1)

if __name__ == "__main__":
    main()
