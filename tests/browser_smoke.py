"""Open a real result, exercise the lookup and check the first visit on a phone."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import re
import threading
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass


def main():
    server = ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(ROOT)))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    try:
        out=ROOT/"browser-checks"
        out.mkdir(exist_ok=True)
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
            page=browser.new_page(viewport={"width":390,"height":844})
            errors=[]
            page.on("pageerror",lambda error: errors.append(str(error)))
            url=f"http://127.0.0.1:{server.server_port}/dist/"
            page.goto(url)
            expect(page.locator("#search")).to_be_enabled()
            assert page.locator('h1').inner_text() == "LMIA Trail"
            assert not page.locator("#matches article").count()
            assert page.locator("#terms").bounding_box()["y"] < 844
            page.screenshot(path=str(out/"phone.png"))
            for width in (390,1200):
                page.set_viewport_size({"width":width,"height":844})
                for example in page.locator(".examples a").all():
                    example.click()
                    expect(page.locator("#status")).to_contain_text("approved positions")
                    assert page.locator("#quarter").input_value()=="all"
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    page.go_back()
                    expect(page.locator("#matches article")).to_have_count(0)
            page.set_viewport_size({"width":390,"height":844})
            page.locator("#terms").fill("cooks")
            page.locator("#province").select_option("Ontario")
            page.locator("#search").click()
            expect(page.locator("#status")).to_contain_text("approved positions")
            assert 1 <= page.locator("#matches article").count() <= 25
            first=page.locator("#matches article").first
            expect(first).to_contain_text("Ontario")
            expect(first).to_contain_text("Cooks")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.locator("#terms").fill("<img src=x onerror=alert(1)>")
            page.locator("#search").click()
            expect(page.locator("#status")).to_contain_text("No matching")
            assert not page.locator('#matches img').count()
            page.set_viewport_size({"width":1200,"height":900})
            page.goto(url+"places/noc-63200/")
            page.get_by_role("link",name="Open these rows in the employer lookup").click()
            expect(page.locator("#status")).to_contain_text("all available quarters")
            expect(page.locator("#terms")).to_have_value("63200")
            expect(page.locator("#matches article").first).to_contain_text("NOC 63200")
            expect(page.locator("#more")).to_be_visible()
            page.locator("#more").click()
            assert page.locator("#matches article").count()==50
            page.screenshot(path=str(out/"desktop.png"))
            assert not errors, errors
            page.goto(f"http://127.0.0.1:{server.server_port}/dist/compliance/")
            expect(page.locator("#matches article")).to_have_count(20)
            page.locator("#query").fill("Winnipeg")
            page.locator("#find button").click()
            expect(page.locator("#matches article").first).to_contain_text("Winnipeg", ignore_case=True)
            page.locator("#query").fill("no-such-business-xyz-zzz")
            page.locator("#find button").click()
            expect(page.locator("#status")).to_contain_text("No matching decision")
            browser.close()
    finally:
        server.shutdown()


if __name__ == "__main__":
    main()
