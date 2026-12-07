"""Génère les schémas de sécurisation des API (token statique Sanctum, JWT + refresh token).

Usage : python3 scripts/schemas-api/generate.py (depuis la racine du repo, nécessite rsvg-convert).
Sorties (PNG) : public/cours/sources/securite_applications/img/ et cheatsheets/owasp/res/.
"""
import subprocess
import tempfile
from pathlib import Path
from html import escape

W = 1400
LANES = {"client": 220, "api": 700, "bdd": 1180}
NAMES = {"client": "Client (app, navigateur)", "api": "API Laravel", "bdd": "Base de données"}
COLORS = {"client": "#2563eb", "api": "#ea580c", "bdd": "#16a34a"}
FONT = "font-family='DejaVu Sans, Helvetica, Arial, sans-serif'"


def build(title, steps, api_name="API"):
    names = dict(NAMES, api=api_name)
    top = 120
    row = 50
    y = top
    body = []
    for s in steps:
        kind = s[0]
        extra = (len(s[3].split('\n')) - 1) * 22 if kind in ('req', 'ret') else 0
        y += row + extra + (8 if kind == 'sep' else 0)
        if kind == "sep":
            body.append(f"<line x1='40' y1='{y}' x2='{W-40}' y2='{y}' stroke='#94a3b8' stroke-dasharray='6 6'/>")
            body.append(f"<rect x='{W/2-230}' y='{y-16}' width='460' height='32' rx='16' fill='#f1f5f9' stroke='#94a3b8'/>")
            body.append(f"<text x='{W/2}' y='{y+6}' text-anchor='middle' font-size='17' font-style='italic' fill='#475569' {FONT}>{escape(s[1])}</text>")
            y += 8 if kind == 'sep' else 0
            continue
        if kind == "note":
            lane, text, color = s[1], s[2], s[3]
            x = LANES[lane]
            w = 300
            body.append(f"<rect x='{x-w/2}' y='{y-20}' width='{w}' height='40' rx='8' fill='{color}' stroke='#64748b'/>")
            body.append(f"<text x='{x}' y='{y+6}' text-anchor='middle' font-size='17' fill='#0f172a' {FONT}>{escape(text)}</text>")
            y += 8 if kind == 'sep' else 0
            continue
        a, b, label, dashed = s[1], s[2], s[3], kind == "ret"
        x1, x2 = LANES[a], LANES[b]
        d = 1 if x2 > x1 else -1
        color = "#334155"
        dash = " stroke-dasharray='8 6'" if dashed else ""
        body.append(f"<line x1='{x1+d*6}' y1='{y}' x2='{x2-d*14}' y2='{y}' stroke='{color}' stroke-width='2.5'{dash}/>")
        tip = x2 - d * 6
        body.append(f"<polygon points='{tip},{y} {tip-d*14},{y-7} {tip-d*14},{y+7}' fill='{color}'/>")
        lines = label.split("\n")
        mid = (x1 + x2) / 2
        for i, line in enumerate(lines):
            ly = y - 10 - (len(lines) - 1 - i) * 22
            weight = "bold" if i == 0 else "normal"
            mono = "font-family='DejaVu Sans Mono, monospace'" if line.startswith("`") else FONT
            line = line.strip("`")
            body.append(f"<text x='{mid}' y='{ly}' text-anchor='middle' font-size='17' font-weight='{weight}' fill='#0f172a' {mono}>{escape(line)}</text>")
    H = y + 40
    head = [f"<svg xmlns='http://www.w3.org/2000/svg' width='{W}' height='{H}' viewBox='0 0 {W} {H}'>",
            f"<rect width='{W}' height='{H}' rx='18' fill='#ffffff'/>",
            f"<text x='{W/2}' y='46' text-anchor='middle' font-size='26' font-weight='bold' fill='#0f172a' {FONT}>{escape(title)}</text>"]
    for k, x in LANES.items():
        head.append(f"<line x1='{x}' y1='{top}' x2='{x}' y2='{H-20}' stroke='{COLORS[k]}' stroke-width='3' stroke-opacity='0.35'/>")
        head.append(f"<rect x='{x-140}' y='{top-44}' width='280' height='44' rx='10' fill='{COLORS[k]}'/>")
        head.append(f"<text x='{x}' y='{top-15}' text-anchor='middle' font-size='19' font-weight='bold' fill='#ffffff' {FONT}>{escape(names[k])}</text>")
    return "\n".join(head + body + ["</svg>"])


static = build("Token statique (Laravel Sanctum)", [
    ("req", "client", "api", "1. POST /login (email + mot de passe)"),
    ("req", "api", "bdd", "2. createToken() : enregistre hash(token)"),
    ("ret", "api", "client", "3. token « 1|aB3x… » (affiché une seule fois)"),
    ("req", "client", "api", "4. GET /api/commandes\n`Authorization: Bearer 1|aB3x…"),
    ("req", "api", "bdd", "5. hash(token) existe ?"),
    ("ret", "bdd", "api", "6. oui : utilisateur n°42"),
    ("ret", "api", "client", "7. 200 + données"),
    ("sep", "Déconnexion ou fuite : tokens()->delete()"),
    ("req", "client", "api", "8. GET /api/commandes\n`Authorization: Bearer 1|aB3x…"),
    ("ret", "api", "client", "9. 401 : token révoqué"),
], api_name="API Laravel")

jwt = build("JWT : access token + refresh token", [
    ("req", "client", "api", "1. POST /login (email + mot de passe)"),
    ("req", "api", "bdd", "2. enregistre le refresh token"),
    ("ret", "api", "client", "3. access (15 min) + refresh (7 jours)"),
    ("req", "client", "api", "4. GET /api/commandes\n`Authorization: Bearer <access>"),
    ("note", "api", "vérifie la signature, sans BDD", "#fef3c7"),
    ("ret", "api", "client", "5. 200 + données"),
    ("sep", "… 15 minutes plus tard …"),
    ("req", "client", "api", "6. GET /api/commandes\n`Authorization: Bearer <access>"),
    ("ret", "api", "client", "7. 401 : access token expiré"),
    ("req", "client", "api", "8. POST /refresh + refresh token"),
    ("req", "api", "bdd", "9. refresh valide ? révoque l'ancien"),
    ("ret", "api", "client", "10. nouvel access + nouveau refresh"),
], api_name="API")


ROOT = Path(__file__).resolve().parents[2]
DESTS = [ROOT / "public/cours/sources/securite_applications/img", ROOT / "cheatsheets/owasp/res"]

with tempfile.TemporaryDirectory() as tmp:
    for name, svg in (("api-token-statique", static), ("api-jwt-refresh", jwt)):
        src = Path(tmp) / f"{name}.svg"
        src.write_text(svg, encoding="utf-8")
        for dest in DESTS:
            subprocess.run(["rsvg-convert", "-z", "1.25", str(src), "-o", str(dest / f"{name}.png")], check=True)
            print(dest / f"{name}.png")
