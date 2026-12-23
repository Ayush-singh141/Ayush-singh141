"""Builds dark_mode.svg and light_mode.svg with live GitHub stats."""
import json, os, re, subprocess, tempfile, urllib.request
from datetime import date
from html import escape
from pathlib import Path

USER = "Ayush-singh141"
AUTHOR = re.compile(r"ayush|ezydebug", re.I)   # matches your commit name/email
CODE = (".js", ".jsx", ".ts", ".tsx", ".py", ".java", ".cpp", ".c", ".h",
        ".php", ".html", ".css", ".ejs", ".sql", ".ps1", ".sh")
SKIP = re.compile(r"(node_modules|vendor|dist|build|venv|\.next)/|\.min\.")
W = 60  # width of the info column, in characters

def api(path):
    headers = {"User-Agent": USER}
    if os.getenv("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    req = urllib.request.Request("https://api.github.com" + path, headers=headers)
    return json.load(urllib.request.urlopen(req))

def stats():
    user = api(f"/users/{USER}")
    repos = api(f"/users/{USER}/repos?per_page=100&type=owner")
    commits = added = deleted = 0
    for r in repos:
        if r["fork"] or r["name"] == USER:
            continue
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(["git", "clone", "-q", "--bare", r["clone_url"], tmp], check=True)
            log = subprocess.run(
                ["git", "-C", tmp, "log", "--no-merges", "--numstat", "--format=@%an %ae"],
                capture_output=True, text=True, errors="replace").stdout
        mine = False
        for line in log.splitlines():
            if line.startswith("@"):
                mine = bool(AUTHOR.search(line))
                commits += mine
            elif mine and line:
                a, d, path = line.split("\t", 2)
                if a != "-" and path.endswith(CODE) and not SKIP.search(path):
                    added += int(a)
                    deleted += int(d)
    return dict(repos=user["public_repos"], followers=user["followers"],
                stars=sum(r["stargazers_count"] for r in repos),
                commits=commits, added=added, deleted=deleted,
                since=user["created_at"][:10])

def ascii_art():
    photo = next((p for p in ("photo.jpg", "photo.png") if Path(p).exists()), None)
    if not photo:
        return Path("ascii.txt").read_text().splitlines()
    from PIL import Image, ImageOps
    img = ImageOps.exif_transpose(Image.open(photo)).convert("L")
    img = ImageOps.autocontrast(ImageOps.fit(img, (380, 500)), 1).resize((38, 25))
    ramp = " .:-=+*#%@"
    return ["".join(ramp[img.getpixel((x, y)) * 9 // 255] for x in range(38))
            for y in range(25)]

def uptime(since):
    a, b = date.fromisoformat(since), date.today()
    m = (b.year - a.year) * 12 + b.month - a.month - (b.day < a.day)
    y0, m0 = divmod(a.month - 1 + m, 12)
    anchor = date(a.year + y0, m0 + 1, min(a.day, 28))
    return f"{m // 12} years, {m % 12} months, {(b - anchor).days} days"

def row(key, value):
    dots = "." * max(2, W - len(key) - len(value) - 5)
    return [(". ", "d"), (key, "k"), (": ", "t"), (dots + " ", "d"), (value, "v")]

def head(title):
    return [(title + " ", "t"), ("─" * (W - len(title) - 1), "d")]

def info(s):
    return [
        head("ayush@singh"),
        row("OS", "Windows, Linux"),
        row("On GitHub", uptime(s["since"])),
        row("Host", "SharkOps Technologies"),
        row("Role", "Artificial Intelligence Engineer"),
        row("IDE", "VS Code"),
        [],
        row("Languages.Programming", "Python, JavaScript, Java, C++"),
        row("Languages.Markup", "HTML, CSS, JSON, YAML"),
        row("Languages.Real", "English, Hindi"),
        [],
        row("Stack.Web", "React, Next.js, Node.js, FastAPI"),
        row("Stack.AI", "LangChain, Groq API"),
        row("Stack.DevOps", "Azure, Docker, Jenkins"),
        [],
        head("- Contact"),
        row("Email", "ayushsinghgaur2100@gmail.com"),
        row("LinkedIn", "ayush-singh-a619622a9"),
        row("npm", "express-autotemplates"),
        [],
        head("- GitHub Stats"),
        row("Repos", f"{s['repos']}  |  Stars: {s['stars']}"),
        row("Commits", f"{s['commits']:,}  |  Followers: {s['followers']}"),
        row("Lines of Code", f"{s['added'] - s['deleted']:,}"),
        [(". ", "d"), ("  ( ", "t"), (f"{s['added']:,}++", "a"), (", ", "t"),
         (f"{s['deleted']:,}--", "r"), (" )", "t")],
    ]

def svg(art, lines, c):
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="990" height="540" viewBox="0 0 990 540" font-family="Consolas, Menlo, monospace" font-size="16">',
           "<style>"
           + "".join(f".{n}{{fill:{c[n]}}}" for n in "tdkvar")
           + "text{white-space:pre}.l{animation:in .4s ease both}"
             "@keyframes in{from{opacity:0;transform:translateX(-6px)}}"
             ".cur{animation:blink 1s steps(1) infinite}@keyframes blink{50%{opacity:0}}"
             "@media(prefers-reduced-motion:reduce){.l,.cur{animation:none}}</style>",
           f'<rect width="990" height="540" rx="12" fill="{c["bg"]}"/>']
    for i, line in enumerate(art):
        if line.strip():
            out.append(f'<text xml:space="preserve" x="18" y="{40 + i * 19}" class="t l" style="animation-delay:{i * .04:.2f}s" textLength="{len(line) * 9:.0f}" lengthAdjust="spacingAndGlyphs">{escape(line)}</text>')
    for i, parts in enumerate(lines):
        if parts:
            spans = "".join(f'<tspan class="{k}">{escape(t)}</tspan>' for t, k in parts)
            n = sum(len(t) for t, _ in parts)
            out.append(f'<text xml:space="preserve" x="394" y="{40 + i * 19}" class="l" style="animation-delay:{.3 + i * .08:.2f}s" textLength="{n * 9.6:.0f}" lengthAdjust="spacingAndGlyphs">{spans}</text>')
    out.append('<rect class="t cur" x="394" y="508" width="10" height="17"/></svg>')
    return "\n".join(out)

THEMES = {
    "dark_mode.svg": dict(bg="#161b22", t="#c9d1d9", d="#616e7f", k="#ffa657", v="#a5d6ff", a="#3fb950", r="#f85149"),
    "light_mode.svg": dict(bg="#f6f8fa", t="#24292f", d="#8c959f", k="#953800", v="#0a3069", a="#1a7f37", r="#cf222e"),
}

if __name__ == "__main__":
    s, art = stats(), ascii_art()
    print(s)
    for name, colors in THEMES.items():
        Path(name).write_text(svg(art, info(s), colors), encoding="utf-8")
