import json, pathlib, subprocess, sys, time, tempfile
from playwright.sync_api import sync_playwright
here = pathlib.Path(__file__).parent; ext = str(here.parent)
s1 = subprocess.Popen([sys.executable, "-m", "http.server", "5173", "--bind", "127.0.0.1"], cwd=here, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
s2 = subprocess.Popen([sys.executable, "-m", "http.server", "8765", "--bind", "127.0.0.1"], cwd=here, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
packet = json.loads((here / "packet.json").read_text())
try:
    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(tempfile.mkdtemp(), executable_path="/usr/bin/google-chrome", headless=False,
            args=["--headless=new", "--no-sandbox", f"--disable-extensions-except={ext}", f"--load-extension={ext}"])
        sw = ctx.service_workers[0] if ctx.service_workers else ctx.wait_for_event("serviceworker", timeout=10000)
        print("extension worker:", sw.url)
        pg = ctx.new_page(); pg.goto("http://127.0.0.1:5173/sonar.html"); pg.wait_for_timeout(800)
        print("page got:", pg.evaluate("window.__ext && window.__ext.map(x=>x.type)"))
        with ctx.expect_page() as newp:
            pg.evaluate("p => applyNow(p)", packet)
        co = newp.value; co.wait_for_load_state(); co.wait_for_timeout(1200)
        print("company tab:", co.url, "panel:", co.evaluate("!!document.getElementById('sonarhorin-apply')"))
        box = co.locator("#sonarhorin-apply").bounding_box(); print("panel box", box)
        co.screenshot(path=str(here / "panel_before.png"))
        # the Fill button sits under the header + job line
        co.mouse.click(box["x"] + box["width"] / 2, box["y"] + 78); co.wait_for_timeout(1200)
        print("values:", co.evaluate("[fn.value, ln.value, em.value, cv.files.length]"))
        co.screenshot(path=str(here / "panel_after.png"))
        co.click("#sub"); co.wait_for_timeout(1500)
        pg.wait_for_timeout(1000)
        print("page got:", pg.evaluate("window.__ext.map(x=>x.type+(x.ids?':'+x.ids:''))"))
        print("storage after ack:", sw.evaluate("chrome.storage.local.get('submitted')"))
        # embedded board in a cross-origin iframe (Greenhouse/Lever embeds)
        packet["apply_url"] = "http://127.0.0.1:8765/embed.html"; packet["application_id"] = 8
        with ctx.expect_page() as newp:
            pg.evaluate("p => applyNow(p)", packet)
        co = newp.value; co.wait_for_load_state(); co.wait_for_timeout(1500)
        box = co.locator("#sonarhorin-apply").bounding_box()
        co.mouse.click(box["x"] + box["width"] / 2, box["y"] + 78); co.wait_for_timeout(1500)
        fr = co.frame_locator("#gh")
        print("iframe values:", fr.locator("#fn").input_value(), fr.locator("#em").input_value())
        co.screenshot(path=str(here / "panel_iframe.png"))
        ctx.close()
finally:
    s1.kill(); s2.kill()
