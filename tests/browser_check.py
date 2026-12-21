"""Anonymous browser check. Run after the app has been published to main."""
from playwright.sync_api import sync_playwright
from base64 import b64encode
from pathlib import Path
import shutil,sys

url = sys.argv[1] if len(sys.argv)>1 else "https://share.stlite.net/#https://github.com/Vagesh123/zippto-night-owl/blob/main/streamlit_app.py"
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=shutil.which('google-chrome') or shutil.which('chromium'),headless=True)
    page=browser.new_page(viewport={"width":1360,"height":1000},color_scheme="light")
    page.on("pageerror",lambda err:print("PAGE ERROR",str(err)[:250]))
    page.on("requestfailed", lambda req: print("Request failed",req.url.split('?')[0][:120],req.failure))
    page.on("console",lambda m: print(m.type,m.text[:300]) if m.type=="error" else None)
    def snap(label):
        pdf=page.screenshot(type='jpeg',quality=67)
        Path(label+'.jpg').write_bytes(pdf)
    try:
        page.goto(url,wait_until="domcontentloaded",timeout=60000)
        page.get_by_text("29,343",exact=True).first.wait_for(timeout=140000)
        page.wait_for_timeout(800)
        snap("desktop")
        print("FIRST LOAD",page.locator("body").inner_text()[:1250])
        page.get_by_test_id("stSelectbox").nth(0).click()
        page.get_by_role("option",name="Mumbai",exact=True).click()
        page.get_by_text("8,973",exact=True).first.wait_for(timeout=18000)
        page.get_by_test_id("stSelectbox").nth(4).click()
        page.get_by_role("option",name="SMUM02",exact=True).click()
        page.get_by_text("2,311",exact=True).first.wait_for(timeout=18000)
        print("Anonymous city and store checks passed.")
        page.get_by_text("Fee experiment",exact=True).first.click()
        page.get_by_text("More orders, less contribution",exact=True).first.wait_for(timeout=18000)
        print("Experiment view passed.")
        page.set_viewport_size({"width":390,"height":844})
        page.wait_for_timeout(700)
        snap("mobile")
        print("Body overflow",page.evaluate("document.documentElement.scrollWidth-window.innerWidth"))
    except Exception:
        print("BODY",page.locator("body").inner_text()[:2300])
        snap("failure")
        raise
    finally:
        browser.close()
