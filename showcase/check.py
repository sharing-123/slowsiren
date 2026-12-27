"""Opens the page as a reader would, at two sizes, with less motion and without WebGL, and reports errors and frame rate."""

import functools
import http.server
import sys
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright
from record import ARGS, Quiet

OUT = Path(__file__).resolve().parent.parent / ".cache"
URL = sys.argv[1] if len(sys.argv) > 1 else None
if not URL:
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=OUT.parent / "docs"))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    URL = f"http://127.0.0.1:{server.server_address[1]}/"
with sync_playwright() as p:
    for name, size, motion, extra in (("desktop", (1440, 900), None, []), ("phone", (390, 844), None, []), ("still", (1440, 900), "reduce", []), ("nogl", (1440, 900), None, ["--disable-gpu", "--disable-3d-apis"])):
        b = p.chromium.launch(channel="chrome", args=extra or ARGS)
        page = b.new_page(viewport={"width": size[0], "height": size[1]}, reduced_motion=motion)
        bad = []
        page.on("console", lambda m, bad=bad: m.type == "error" and bad.append(m.text[:200]))
        page.on("pageerror", lambda e, bad=bad: bad.append(str(e)[:200]))
        page.on("requestfailed", lambda r, bad=bad: bad.append(r.url))
        page.goto(URL)
        page.wait_for_function("window.ready", timeout=60_000)
        page.wait_for_timeout(1500)
        fps = page.evaluate("new Promise(d => { let n = 0; const t = performance.now(), f = () => { n++; performance.now() - t < 2000 ? requestAnimationFrame(f) : d(n / 2) }; f() })")
        wide = page.evaluate("document.documentElement.scrollWidth - innerWidth")
        text = ""
        if name == "desktop":
            page.locator("#rail button").nth(3).click()
            page.wait_for_timeout(4000)
            page.locator("#find").fill("11201")
            text = page.locator("#panel output").inner_text()
            page.mouse.move(430, 520)
            page.wait_for_timeout(500)
            text += " | " + page.locator("#tip").inner_text()
        if name == "still":
            page.evaluate("scrollTo(0, document.documentElement.scrollHeight)")
            page.wait_for_timeout(1500)
            text = page.locator("h2").inner_text()
        if name == "nogl":
            text = f"{page.locator('section').count()} sections as text"
        page.screenshot(path=OUT / f"check-{name}.png")
        print(name, "errors", bad, "fps", fps, "sideways", wide, text)
        b.close()
