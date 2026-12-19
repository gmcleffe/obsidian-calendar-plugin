#!/usr/bin/env python3
"""YouTube -> NotebookLM -> deck McKinsey (.pptx + .pdf).

Uso:
  python yt_deck.py <url> [<url> ...] --out ./Decks
  python yt_deck.py --playlist <url_playlist> --out ./Decks   # pula já processados
  python yt_deck.py --file links.txt --merge --out ./Decks    # 1 deck comparativo

Requer: notebooklm-py (autenticado com `notebooklm login`), yt-dlp (só para playlist).
Estado idempotente em <out>/state.json.
"""
import argparse, datetime as dt, json, re, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROMPT = HERE.parent / "references" / "mckinsey_prompt.md"
YT_ID = re.compile(r"(?:v=|youtu\.be/|shorts/|live/)([\w-]{11})")


def sh(args, check=True, timeout=1800):
    r = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    if check and r.returncode != 0:
        raise RuntimeError(f"{' '.join(args[:3])}... -> {r.stderr.strip() or r.stdout.strip()}")
    return r.stdout


def nlm(*args, **kw):
    return sh(["notebooklm", *args], **kw)


def find_id(obj):
    """Acha o primeiro campo 'id' em um JSON do CLI (formas variam entre versões)."""
    if isinstance(obj, dict):
        if isinstance(obj.get("id"), str):
            return obj["id"]
        for v in obj.values():
            if (i := find_id(v)):
                return i
    if isinstance(obj, list):
        for v in obj:
            if (i := find_id(v)):
                return i
    return None


def expand_playlist(url, browser=None):
    ck = ["--cookies-from-browser", browser] if browser else []
    out = sh(["yt-dlp", *ck, "--flat-playlist", "--print", "%(id)s\t%(title)s", url])
    return [f"https://www.youtube.com/watch?v={l.split(chr(9))[0]}" for l in out.splitlines() if l.strip()]


def video_title(url):
    try:
        return sh(["yt-dlp", "--skip-download", "--print", "%(title)s", url], timeout=120).strip()
    except Exception:
        return YT_ID.search(url).group(1) if YT_ID.search(url) else "video"


def slug(s, n=60):
    return re.sub(r"[^\w\- ]", "", s).strip()[:n].strip()


def build(urls, title, out, lang, fmt, cleanup):
    nb = find_id(json.loads(nlm("create", f"YT | {title}", "--json")))
    for u in urls:
        src = find_id(json.loads(nlm("source", "add", u, "--type", "youtube", "-n", nb, "--json")))
        nlm("source", "wait", src, "-n", nb, "--timeout", "600")
    nlm("generate", "slide-deck", "-n", nb, "--prompt-file", str(PROMPT),
        "--format", fmt, "--language", lang, "--wait", "--timeout", "1500", "--retry", "3")
    base = out / f"{dt.date.today():%Y-%m-%d} - {slug(title)}"
    nlm("download", "slide-deck", str(base) + ".pptx", "-n", nb, "--format", "pptx")
    nlm("download", "slide-deck", str(base) + ".pdf", "-n", nb, check=False)
    if cleanup:
        nlm("delete", "-n", nb, "-y", check=False)
    return nb, str(base) + ".pptx"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("urls", nargs="*")
    ap.add_argument("--playlist")
    ap.add_argument("--file")
    ap.add_argument("--cookies-browser", help="ex.: chrome (playlist privada)")
    ap.add_argument("--out", default="./Decks")
    ap.add_argument("--lang", default="pt_BR")
    ap.add_argument("--format", default="detailed", choices=["detailed", "presenter"])
    ap.add_argument("--merge", action="store_true", help="1 notebook/deck para todos os vídeos")
    ap.add_argument("--limit", type=int, default=5, help="máx. de vídeos por execução (rate limit)")
    ap.add_argument("--cleanup", action="store_true", help="apaga o notebook após baixar")
    a = ap.parse_args()

    out = Path(a.out).expanduser(); out.mkdir(parents=True, exist_ok=True)
    state_f = out / "state.json"
    state = json.loads(state_f.read_text()) if state_f.exists() else {}

    urls = list(a.urls)
    if a.file:
        urls += [l.strip() for l in Path(a.file).read_text().splitlines() if l.strip() and not l.startswith("#")]
    if a.playlist:
        urls += expand_playlist(a.playlist, a.cookies_browser)
    if not urls:
        sys.exit("Nenhum vídeo informado.")

    if nlm("status", check=False).find("uthenticated") < 0:
        sys.exit("NotebookLM não autenticado: rode `notebooklm login`.")

    vid = lambda u: (YT_ID.search(u).group(1) if YT_ID.search(u) else u)
    todo = [u for u in urls if state.get(vid(u), {}).get("status") != "done"][: a.limit]
    if not todo:
        print("Nada novo para processar."); return

    jobs = [(todo, f"Síntese de {len(todo)} vídeos")] if a.merge else [([u], video_title(u)) for u in todo]
    for group, title in jobs:
        key = "+".join(vid(u) for u in group)
        try:
            nb, path = build(group, title, out, a.lang, a.format, a.cleanup)
            rec = {"status": "done", "title": title, "deck": path, "notebook": nb, "at": time.strftime("%F %T")}
            print(f"OK  {title} -> {path}")
        except Exception as e:  # rate limit / falha: tenta na próxima execução
            rec = {"status": "pending", "title": title, "error": str(e)[:300], "at": time.strftime("%F %T")}
            print(f"ERR {title}: {e}", file=sys.stderr)
        for u in group:
            state[vid(u)] = rec
        state_f.write_text(json.dumps(state, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
