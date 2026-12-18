#!/usr/bin/env python3
"""Genera data.json: instantánea de ramas y PR de un repo (mismo formato que arma la página).
Uso: GH_TOKEN=<token de solo lectura> python3 generar.py [dueño/repo]   (usa la CLI `gh`)"""
import json, subprocess, sys, time, urllib.parse
repo = sys.argv[1] if len(sys.argv) > 1 else "frandg-cmd/claude_kb"

def gh(ruta):
    r = subprocess.run(["gh", "api", ruta], capture_output=True, text=True)
    if r.returncode: raise RuntimeError(r.stderr.strip() or r.stdout.strip())
    return json.loads(r.stdout)

def todas(ruta):
    out = []
    for p in range(1, 20):
        d = gh(f"{ruta}{'&' if '?' in ruta else '?'}per_page=100&page={p}")
        out += d
        if len(d) < 100: break
    return out

q = lambda s: "/".join(urllib.parse.quote(x, safe="") for x in s.split("/"))
base = gh(f"repos/{repo}")["default_branch"]
pulls = todas(f"repos/{repo}/pulls?state=all")
ramas = todas(f"repos/{repo}/branches")
con_pr = {p["head"]["ref"] for p in pulls}
sin_pr = []
for n in [r["name"] for r in ramas if r["name"] != base and r["name"] not in con_pr]:
    try:
        c = gh(f"repos/{repo}/compare/{q(base)}...{q(n)}")
        if c["ahead_by"] > 0 and c["commits"]:
            f = lambda k: c["commits"][k]["commit"]["committer"]["date"]
            sin_pr.append({"n": n, "ahead": c["ahead_by"], "c0": f(0), "c1": f(-1)})
    except RuntimeError:  # historia sin ancestro común
        u = gh(f"repos/{repo}/commits?sha={urllib.parse.quote(n, safe='')}&per_page=1")
        if u:
            d = u[0]["commit"]["committer"]["date"]
            sin_pr.append({"n": n, "ahead": None, "c0": d, "c1": d})
pulls = [{"number": p["number"], "title": p["title"], "state": p["state"], "created_at": p["created_at"],
          "closed_at": p["closed_at"], "merged_at": p["merged_at"], "head": {"ref": p["head"]["ref"]}} for p in pulls]
datos = {"repo": repo, "base": base, "pulls": pulls, "sinPR": sin_pr, "ramas": len(ramas),
         "generado": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
json.dump(datos, open("data.json", "w"), ensure_ascii=False, separators=(",", ":"))
print("OK", repo, len(pulls), "PR,", len(ramas), "ramas,", len(sin_pr), "sin PR")
