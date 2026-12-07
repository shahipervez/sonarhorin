"""Real Sonarhorin (Vite :5173 + Django :8000) + the real extension: apply to a portal job end to end."""
import pathlib, tempfile
from playwright.sync_api import sync_playwright
here = pathlib.Path(__file__).parent; ext = str(here.parent)
with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(tempfile.mkdtemp(), executable_path="/usr/bin/google-chrome", headless=False,
        viewport={"width": 1280, "height": 860},
        args=["--headless=new", "--no-sandbox", f"--disable-extensions-except={ext}", f"--load-extension={ext}"])
    pg = ctx.new_page()
    pg.goto("http://127.0.0.1:5173/")
    r = pg.evaluate("""async () => { const r = await fetch('/api/auth/login/', {method:'POST', credentials:'include',
        headers:{'Content-Type':'application/json'}, body: JSON.stringify({email:'demo@prothom.dev', password:'Prothom@2026'})});
        return r.status; }""")
    print("login status", r)
    pg.goto("http://127.0.0.1:5173/me"); pg.wait_for_timeout(2500)
    print("after login:", pg.url)
    pg.goto("http://127.0.0.1:5173/apply-extension"); pg.wait_for_timeout(1200)
    print("badge:", pg.locator(".ext-badge").inner_text())
    pg.screenshot(path=str(here / "site_install.png"))
    pg.goto("http://127.0.0.1:5173/jobs/1"); pg.wait_for_timeout(2000)
    pg.click(".jd-go"); pg.wait_for_timeout(2000)
    btn = pg.locator(".apply-modal .btn-lime").first
    print("modal button:", btn.inner_text())
    pg.screenshot(path=str(here / "site_modal.png"))
    with ctx.expect_page() as newp:
        btn.click()
    co = newp.value; co.wait_for_load_state(); co.wait_for_timeout(1500)
    print("company tab:", co.url)
    box = co.locator("#sonarhorin-apply").bounding_box()
    co.mouse.click(box["x"] + box["width"] / 2, box["y"] + 78); co.wait_for_timeout(1200)
    print("filled:", co.evaluate("[fn.value, ln.value, em.value, cv.files[0] && cv.files[0].name]"))
    co.screenshot(path=str(here / "site_company.png"))
    co.click("#sub"); co.wait_for_timeout(1500)
    pg.bring_to_front(); pg.wait_for_timeout(2500)
    print("modal now:", pg.locator(".apply-modal .cert-note").all_inner_texts())
    pg.screenshot(path=str(here / "site_done.png"))
    ctx.close()
