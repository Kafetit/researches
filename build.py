"""Build the portfolio site into docs/.

Usage:
    python build.py            # build docs/
    python build.py --serve    # build, then preview at http://localhost:8000
    python build.py --serve 9000
"""
from __future__ import annotations

import functools
import http.server
import sys
from pathlib import Path

from portfolio.config import ConfigError
from portfolio.site import build_site

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "docs"


def main(argv: list[str]) -> int:
    try:
        build_site(ROOT, OUT)
    except ConfigError as e:
        print(f"Build failed: {e}", file=sys.stderr)
        print("Nothing was changed in docs/.", file=sys.stderr)
        return 1
    pages = len(list(OUT.rglob("*.html")))
    print(f"Built {pages} pages into {OUT}")

    if argv and argv[0] == "--serve":
        port = int(argv[1]) if len(argv) > 1 else 8000
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(OUT))
        print(f"Serving at http://localhost:{port}  (Ctrl+C to stop)")
        with http.server.ThreadingHTTPServer(("127.0.0.1", port), handler) as httpd:
            try:
                httpd.serve_forever()
            except KeyboardInterrupt:
                pass
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
