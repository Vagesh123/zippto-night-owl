"""Anonymous browser check. Run after the app has been published to main."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import shutil,sys,time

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
        for part in ["https://github.com/Vagesh123/zippto-night-owl","https://github.com/Vagesh123/zippto-night-owl/blob/main/results/Night-Owl.pdf","https://raw.githubusercontent.com/Vagesh123/zippto-night-owl/main/results/Night-Owl.pdf"]:
            response=page.request.get(part,timeout=40000)
            if response.status==429:
                seconds=response.headers.get("retry-after","60")
                delay=max(30,int(seconds)) if seconds.isdigit() else 60
                print("Shared runner rate limit, retrying after",delay,"seconds")
                if delay<=120:
                    time.sleep(delay)
                    response=page.request.get(part,timeout=40000)
            assert response.status==200,(part,response.status)
            if "raw." in part: assert response.body().startswith(b"%PDF-")
            print("Public",response.status,part,response.headers.get("content-type"))
        # Check Google in a fresh browser context, without a Google session.
        public = browser.new_page(viewport={"width":1360,"height":1080}, locale="en-US")
        public.goto("https://datastudio.google.com/reporting/502d93da-29ef-4fb5-84f6-00e368e94a76/page/hRtFG",wait_until="domcontentloaded",timeout=60000)
        try:
            for value in ["29,343","85.72%","80.31%","8,973","-24.36"]:
                public.get_by_text(value,exact=True).first.wait_for(timeout=45000)
            print("Anonymous Google Data Studio launch KPIs passed.")
        except Exception:
            print("Google report response",public.locator("body").inner_text()[:1250])
            raise
        finally:
            public.close()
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
        page.get_by_test_id("stSelectbox").nth(3).click()
        page.get_by_role("option",name="Control",exact=True).click()
        page.get_by_test_id("stSelectbox").nth(2).click()
        page.get_by_role("option",name="Before · W1–8",exact=True).click()
        page.get_by_text("No deliveries match",exact=False).first.wait_for(timeout=18000)
        page.get_by_test_id("stSelectbox").nth(1).click()
        page.get_by_role("option",name="All hours",exact=True).click()
        page.get_by_text("Inspect the numbers",exact=True).first.wait_for(timeout=18000)
        print("Anonymous arm, study period and hour-band checks passed.")
        page.get_by_text("Fee experiment",exact=True).first.click()
        page.get_by_text("More orders, less contribution",exact=True).first.wait_for(timeout=18000)
        print("Experiment view passed.")
        page.get_by_text("Ask the data",exact=True).first.click()
        page.get_by_role("button",name="Margin per order in Mumbai at night").click(timeout=20000)
        page.get_by_text("CM per order =",exact=False).first.wait_for(timeout=18000)
        print("Live data chat passed.")
        page.get_by_text("Evidence",exact=True).first.click()
        page.get_by_text("From order log to decision",exact=True).first.wait_for(timeout=20000)
        page.get_by_text("On-time percentage against each promise",exact=False).first.click()
        page.get_by_text("on_time_pct=80.3122",exact=False).first.wait_for(timeout=20000)
        print("Answer table verified.")
        page.get_by_text("Explore",exact=True).first.click()
        page.wait_for_timeout(1000)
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
