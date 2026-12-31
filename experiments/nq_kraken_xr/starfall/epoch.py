"""Build a private standalone simulation with the Starfall Earth geography."""
import argparse
import json
import os
from pathlib import Path
import tempfile
import webbrowser
from park_globe import PORTS, RINGS


def build():
    html = Path(__file__).with_name("epoch.html").read_text(encoding="utf-8")
    data = json.dumps([PORTS, RINGS], separators=(",", ":")).replace("<", r"\u003c")
    code = "\n".join(Path(__file__).with_name(name).read_text(encoding="utf-8") for name in ("jet.js", "roam.js"))
    html = html.replace("/*ROAM*/", code)
    return html.replace("/*GEOGRAPHY*/null", data)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--no-open", action="store_true")
    cli.add_argument("--richmond", action="store_true", help="Start local map server and request Richmond imagery, elevation and streets")
    args = cli.parse_args()
    if args.richmond:
        from relief import run
        run(build())
        raise SystemExit
    folder = Path.home()/".local/share/starfall-park"
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    output = folder/"XUNIA-6600.html"
    with tempfile.NamedTemporaryFile(dir=folder, mode="w", encoding="utf-8", delete=False) as tmp:
        tmp.write(build())
    os.replace(tmp.name, output)
    print(output)
    if not args.no_open:
        webbrowser.open(output.as_uri())
