"""Génère les diagrammes de séquence MCP de la série agentique (tp/agentic/res/mcp_*.svg).

Usage : python3 scripts/schemas-mcp/generate.py (depuis la racine du repo, aucune dépendance).
Même principe que scripts/schemas-api/generate.py, mais en SVG (comme les autres schémas
de tp/agentic/res/), avec trois couloirs : le modèle, l'agent (client MCP) et un serveur MCP.
Vérification : rsvg-convert <fichier>.svg -o /tmp/x.png, puis regarder qu'aucun texte ne chevauche.
"""
from html import escape
from pathlib import Path

W = 1200
FONT = "font-family=\"system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif\""
MONO = "font-family=\"ui-monospace, 'DejaVu Sans Mono', monospace\""
OUT = Path(__file__).resolve().parents[2] / "tp" / "agentic" / "res"


def build(title, lanes, steps):
    """lanes : [(clé, nom, couleur, x)] ; steps : ("req"|"ret", de, vers, texte) | ("sep", texte) | ("note", clé, texte, fond)."""
    xs = {k: x for k, _, _, x in lanes}
    top, row = 120, 50
    y = top
    body = []
    for s in steps:
        kind = s[0]
        extra = (len(s[3].split("\n")) - 1) * 21 if kind in ("req", "ret") else 0
        y += row + extra
        if kind == "sep":
            y += 6
            body.append(f"<line x1='30' y1='{y}' x2='{W-30}' y2='{y}' stroke='#94a3b8' stroke-dasharray='6 6'/>")
            body.append(f"<rect x='{W/2-260}' y='{y-15}' width='520' height='30' rx='15' fill='#f1f5f9' stroke='#94a3b8'/>")
            body.append(f"<text x='{W/2}' y='{y+5}' text-anchor='middle' font-size='15' font-style='italic' fill='#475569' {FONT}>{escape(s[1])}</text>")
            y += 6
            continue
        if kind == "note":
            x, text, fill = xs[s[1]], s[2], s[3]
            lines = text.split("\n")
            h = 16 + 20 * len(lines)
            body.append(f"<rect x='{x-170}' y='{y-20}' width='340' height='{h}' rx='8' fill='{fill}' stroke='#64748b'/>")
            for i, line in enumerate(lines):
                body.append(f"<text x='{x}' y='{y+i*20}' text-anchor='middle' font-size='14' fill='#0f172a' {FONT}>{escape(line)}</text>")
            y += h - 30
            continue
        a, b, label = s[1], s[2], s[3]
        x1, x2 = xs[a], xs[b]
        d = 1 if x2 > x1 else -1
        dash = " stroke-dasharray='8 6'" if kind == "ret" else ""
        body.append(f"<line x1='{x1+d*6}' y1='{y}' x2='{x2-d*14}' y2='{y}' stroke='#334155' stroke-width='2.2'{dash}/>")
        tip = x2 - d * 6
        body.append(f"<polygon points='{tip},{y} {tip-d*13},{y-6} {tip-d*13},{y+6}' fill='#334155'/>")
        lines = label.split("\n")
        mid = (x1 + x2) / 2
        for i, line in enumerate(lines):
            ly = y - 9 - (len(lines) - 1 - i) * 21
            mono = line.startswith("`")
            line = line.strip("`")
            weight = "bold" if i == 0 and not mono else "normal"
            body.append(f"<text x='{mid}' y='{ly}' text-anchor='middle' font-size='{14 if mono else 15}' font-weight='{weight}' fill='#0f172a' {MONO if mono else FONT}>{escape(line)}</text>")
    H = y + 36
    head = [
        f"<svg xmlns='http://www.w3.org/2000/svg' style='font-variant-ligatures:none' width='{W}' height='{H}' viewBox='0 0 {W} {H}'>",
        f"<rect width='{W}' height='{H}' rx='16' fill='#ffffff'/>",
        f"<text x='{W/2}' y='40' text-anchor='middle' font-size='22' font-weight='bold' fill='#0f172a' {FONT}>{escape(title)}</text>",
    ]
    for _, name, color, x in lanes:
        head.append(f"<line x1='{x}' y1='{top}' x2='{x}' y2='{H-16}' stroke='{color}' stroke-width='3' stroke-opacity='0.35'/>")
        head.append(f"<rect x='{x-150}' y='{top-44}' width='300' height='44' rx='10' fill='{color}'/>")
        head.append(f"<text x='{x}' y='{top-16}' text-anchor='middle' font-size='17' font-weight='bold' fill='#ffffff' {FONT}>{escape(name)}</text>")
    return "\n".join(head + body + ["</svg>"]) + "\n"


LANES = [
    ("modele", "Le modèle", "#475569", 190),
    ("agent", "L'agent (client MCP)", "#2563eb", 600),
    ("serveur", "sio-bdd (serveur MCP)", "#16a34a", 1010),
]

echanges = build("Une demande, du début à la fin", LANES, [
    ("sep", "Au démarrage de l'agent"),
    ("req", "agent", "serveur", "1. initialize\n`Authorization: Bearer siobdd_…"),
    ("ret", "serveur", "agent", "2. nom, version, instructions"),
    ("req", "agent", "serveur", "3. tools/list"),
    ("ret", "serveur", "agent", "4. 8 outils : nom, description, paramètres"),
    ("sep", "Vous : « Crée-moi une base tp_mcp »"),
    ("req", "agent", "modele", "5. votre demande + la description des outils"),
    ("ret", "modele", "agent", "6. appelle create_database\n`{ \"name\": \"tp_mcp\" }"),
    ("req", "agent", "serveur", "7. tools/call create_database"),
    ("note", "serveur", "jeton → eleve1, préfixe imposé,\nmêmes contrôles que le site", "#dcfce7"),
    ("ret", "serveur", "agent", "8. { \"database\": \"eleve1_tp_mcp\" }"),
    ("req", "agent", "modele", "9. le résultat de l'outil"),
    ("ret", "modele", "agent", "10. « Base eleve1_tp_mcp créée. »"),
])

if __name__ == "__main__":
    (OUT / "mcp_echanges.svg").write_text(echanges, encoding="utf-8")
    print(OUT / "mcp_echanges.svg")
