"""Builds the UI/UX flow map (flow-map.svg and flow-map.png) from the E-DB screenshots.

Run from this folder:  python3 flow_map.py
Each node is a real screenshot of a screen; each arrow is a tap that leads to the next screen.
"""
import base64, os, subprocess
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
PNG = os.path.join(HERE, "png")
TW, TH = 160, 346          # thumbnail size (390 x 844 scaled)
GX, GY = 120, 96           # gaps
X0, Y0 = 40, 116

# node id -> (png file, label, col, row)
NODES = {
    "01": ("SCR-01-welcome.png", "SCR-01 Welcome", 0, 0),
    "18": ("SCR-18-gate.png", "SCR-18 Connect Zoom gate", 1, 0),
    "20": ("SCR-20-zoom-signin.png", "SCR-20 Zoom sign-in (demo sheet)", 2, 0),
    "02": ("SCR-02-list-executive.png", "SCR-02 Meetings", 0, 1),
    "04": ("SCR-04-detail-ready-general-executive.png", "SCR-04 Meeting detail", 1, 1),
    "05": ("SCR-05-details-ready-general.png", "SCR-05 Processing details", 2, 1),
    "16": ("SCR-16-zoom-needs-reconnecting.png", "SCR-16 Zoom connection", 3, 1),
    "03": ("SCR-03-register-executive-filled.png", "SCR-03 Register a meeting (sheet)", 0, 2),
    "09": ("SCR-09-visibility-meeting-unchanged.png", "SCR-09 Who can see this (sheet)", 1, 2),
    "17": ("SCR-17-not-found.png", "SCR-17 Not found", 3, 2),
    "06": ("SCR-06-tasks-all-executive.png", "SCR-06 Tasks", 0, 3),
    "07": ("SCR-07-task-venue-executive.png", "SCR-07 Task detail", 1, 3),
    "08": ("SCR-08-history-executive-expanded.png", "SCR-08 History", 2, 3),
    "10": ("SCR-10-assign-steady.png", "SCR-10 Assign people (sheet)", 1, 4),
    "11": ("SCR-11-ask-answered-venue.png", "SCR-11 Ask", 0, 5),
    "12": ("SCR-12-source-venue-oct14-executive.png", "SCR-12 Source", 1, 5),
    "19": ("SCR-19-conversations-list.png", "SCR-19 Conversations (Stretch, sheet)", 0, 6),
    "13": ("SCR-13-org-executive.png", "SCR-13 Organization", 0, 7),
    "14": ("SCR-14-people-leader.png", "SCR-14 People", 1, 7),
    "15": ("SCR-15-person-leader-to-executive.png", "SCR-15 Person (sheet)", 2, 7),
}

# only taps between neighbouring boxes are drawn as arrows; the others are listed under the map
EDGES = [
    ("01", "02", "tap a demo user"),
    ("01", "18", "Zoom not connected"),
    ("18", "20", "Connect Zoom"),
    ("02", "04", "tap a meeting"),
    ("02", "03", "tap +"),
    ("04", "05", "Processing details"),
    ("04", "09", "Who can see this"),
    ("05", "16", "Reconnect Zoom"),
    ("06", "07", "tap a task"),
    ("07", "08", "History"),
    ("07", "10", "Assign"),
    ("11", "12", "tap a source"),
    ("11", "19", "Conversations (Stretch)"),
    ("13", "14", "People"),
    ("14", "15", "Manage"),
]
OTHER = [
    "SCR-20 Allow: opens the Meetings tab (SCR-02).",
    "SCR-02 or SCR-13 banner, SCR-13 Zoom connection, SCR-03 Connect Zoom (inside the sheet): push SCR-16.",
    "SCR-13 Register a meeting: opens SCR-03. SCR-13 Demo only, Switch user: returns to SCR-01.",
    "SCR-04 Tasks from this meeting: opens SCR-07. SCR-07 Where this came from: opens SCR-04. SCR-07 Who can see this: opens SCR-09.",
    "SCR-12 Open task: opens SCR-07 on the Ask tab. SCR-12 origin row: opens SCR-04.",
    "Any screen whose item is no longer available to the person shows SCR-17 in its place.",
]
TABS = [("Meetings", 1, 2), ("Tasks", 3, 4), ("Ask", 5, 6), ("Organization", 7, 7)]


def pos(col, row):
    return X0 + col * (TW + GX), Y0 + row * (TH + GY)


def data_uri(name):
    with open(os.path.join(PNG, name), "rb") as f:
        return "data:image/png;base64," + base64.b64encode(f.read()).decode()


def wrap(lab, n=13):
    words, lines, cur = lab.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > n and cur:
            lines.append(cur); cur = w
        else:
            cur = (cur + " " + w).strip()
    lines.append(cur)
    return lines


def build():
    W = X0 * 2 + 4 * TW + 3 * GX
    H = Y0 + 8 * (TH + GY) + 40 + 22 * len(OTHER)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="-apple-system, Helvetica, Arial, sans-serif">',
           '<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" fill="#007aff"/></marker></defs>',
           f'<rect width="{W}" height="{H}" fill="#f2f2f7"/>',
           f'<text x="{X0}" y="42" font-size="26" font-weight="700">Ingenious Meetings: UI/UX flow map</text>',
           f'<text x="{X0}" y="64" font-size="13.5" fill="#6c6c70">Each box is a screenshot from Exhibit E-DB. Arrows are taps. Sheets and Stretch screens are marked in their titles.</text>',
           f'<text x="{X0}" y="82" font-size="13.5" fill="#6c6c70">Taps between boxes that are not neighbours are listed under the map.</text>']
    for name, r1, r2 in TABS:
        _, y1 = pos(0, r1)
        _, y2 = pos(0, r2)
        mid = (y1 + y2 + TH) / 2
        out.append(f'<text x="22" y="{mid}" font-size="15" font-weight="700" fill="#6c6c70" transform="rotate(-90 22 {mid})" text-anchor="middle">{name} tab</text>')
    labels = []
    for a, b, lab in EDGES:
        ax, ay = (pos(NODES[a][2], NODES[a][3]))
        bx, by = (pos(NODES[b][2], NODES[b][3]))
        if ay == by:   # same row: right edge to left edge
            x1, x2, y1, y2 = (ax + TW, bx, ay + TH / 2, by + TH / 2) if bx > ax else (ax, bx + TW, ay + TH / 2, by + TH / 2)
            lx, ly = (x1 + x2) / 2, y1 - 6
        else:          # same column: bottom edge to top edge
            x1 = x2 = ax + TW / 2
            y1, y2 = ay + TH, by
            lx, ly = x1 + 8, (y1 + y2) / 2 - 24
        out.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#007aff" stroke-width="2.4" marker-end="url(#a)"/>')
        labels.append((lx, ly, lab, ay == by))
    for k, (png, label, c, r) in NODES.items():
        x, y = pos(c, r)
        out.append(f'<text x="{x}" y="{y-8}" font-size="12.5" font-weight="600">{escape(label)}</text>')
        out.append(f'<rect x="{x-1}" y="{y-1}" width="{TW+2}" height="{TH+2}" rx="10" fill="#fff" stroke="#8e8e93"/>')
        out.append(f'<image x="{x}" y="{y}" width="{TW}" height="{TH}" href="{data_uri(png)}"/>')
    for lx, ly, lab, horizontal in labels:
        lines = wrap(lab, 14 if horizontal else 30)
        w = 6.6 * max(len(l) for l in lines) + 12
        h = 15 * len(lines) + 6
        if horizontal:
            bx, by = lx - w / 2, ly - h + 4
        else:
            bx, by = lx, ly - h / 2
        out.append(f'<rect x="{bx}" y="{by}" width="{w}" height="{h}" rx="6" fill="#ffffff" stroke="#007aff"/>')
        for i, l in enumerate(lines):
            out.append(f'<text x="{bx + w/2}" y="{by + 15 + i*15}" font-size="11.5" text-anchor="middle" fill="#005bbb">{escape(l)}</text>')
    y = Y0 + 8 * (TH + GY) + 6
    out.append(f'<text x="{X0}" y="{y}" font-size="14" font-weight="700">Other taps</text>')
    for i, t in enumerate(OTHER):
        out.append(f'<text x="{X0}" y="{y + 22 + i*22}" font-size="12.5" fill="#3a3a3c">{escape(t)}</text>')
    out.append("</svg>")
    path = os.path.join(HERE, "flow-map.svg")
    open(path, "w", encoding="utf-8").write("\n".join(out))
    subprocess.run(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new", "--disable-gpu",
                    "--hide-scrollbars", f"--window-size={W},{H}", f"--screenshot={os.path.join(HERE,'flow-map.png')}",
                    "file://" + path], capture_output=True)
    print("flow map", W, "x", H)


if __name__ == "__main__":
    build()
