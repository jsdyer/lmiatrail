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
            for width in (320, 390):
                page.set_viewport_size({"width":width, "height":844})
                expect(page.locator("#another")).to_be_in_viewport()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.screenshot(path=str(out/"phone.png"))
            page.goto(url+"#pair=sea&when=2026Q2")
            expect(page.locator("#job-bars strong")).to_have_text(["36", "471"])
            page.locator("#switch-count").press("Enter")
            expect(page.locator("#job-bars strong")).to_have_text(["25", "25"])
            page.locator("#switch-count").press("Space")
            page.locator(".job-line").last.press("Enter")
            expect(page.locator("#status")).to_contain_text("23 matching rows · 471 approved positions")
            expect(page.locator("#applied p")).to_have_text("Fish and seafood plant workers (NOC 94142)")
            expect(page.locator("#matches a[href$='.xlsx']").first).to_be_visible()
            page.locator("#applied").get_by_text("Compare occupations").click()
            expect(page.locator("#job-bars strong")).to_have_text(["36", "471"])
            page.locator("#another").click()
            expect(page.locator("#job-bars strong")).to_have_text(["9", "133"])
            page.locator("#choose-jobs summary").click()
            page.select_option("#job-one","63200")
            page.select_option("#when","2025Q3")
            assert "pair=63200-95107&when=2025Q3" in page.url
            expect(page.locator("#job-one option[value='95107']")).to_have_js_property("disabled", True)
            page.reload()
            expect(page.locator("#job-bars strong")).to_have_text(["1,281", "278"])
            page.locator(".job-line").first.click()
            expect(page.locator("#status")).to_contain_text("1,281 approved positions")
            page.go_back()
            expect(page.locator("#job-bars strong")).to_have_text(["1,281", "278"])
            static = browser.new_page(java_script_enabled=False, viewport={"width":320, "height":844})
            static.goto(url)
            expect(static.locator("#job-bars strong")).to_have_count(2)
            expect(static.locator("#job-bars strong").last).to_be_in_viewport()
            static.goto(url+"places/noc-94142/")
            expect(static.locator("dl dd")).to_have_count(2)
            expect(static.locator(".open-rows a")).to_be_in_viewport()
            static.close()
            page.set_viewport_size({"width":320,"height":820})
            page.goto(url+"places/trends/")
            check=page.locator("#job-offer")
            expect(check.locator("summary")).to_contain_text("can’t verify a job offer")
            check.locator("summary").press("Enter")
            expect(check.get_by_text("Find the employer’s official website", exact=False)).to_be_visible()
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.locator(".pair").first.click()
            expect(page.locator("#trend .pair")).to_have_count(1)
            page.get_by_text("Compare all available quarters").click()
            expect(page.locator("#trend .pair").nth(1)).to_be_visible()
            page.select_option("#dimension","employer")
            expect(page.locator("#ranked .rank")).to_have_count(10)
            page.locator("#expand").click()
            assert page.locator("#ranked .rank").count()==20
            first_group=page.locator("#ranked .rank").first
            employer=first_group.locator("span").first.inner_text()
            first_group.click()
            expect(page.locator("#matches h3").first).to_have_text(employer)
            expect(check.locator("summary")).to_be_in_viewport()
            check.locator("summary").click()
            expect(check.get_by_text("Never pay for a job", exact=False)).to_be_visible()
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.reload()
            expect(page.locator("#matches h3").first).to_have_text(employer)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.locator('#applied a').first.click()
            expect(page.locator("#ranked .rank")).to_have_count(10)
            unavailable=browser.new_page()
            unavailable.route("**/data/*Q*.json*",lambda route:route.abort())
            unavailable.goto(url+"#quarter=all")
            expect(unavailable.locator("#status")).to_contain_text("could not be loaded")
            expect(unavailable.locator("#analysis")).to_be_hidden()
            expect(unavailable.locator("#national")).to_be_hidden()
            unavailable.close()
            page.goto(url+"#quarter=1900Q1")
            expect(page.locator("#status")).to_contain_text("unavailable")
            expect(page.locator("#trend")).to_be_hidden()
            page.goto(url)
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
            page.locator("#filters summary").click()
            page.locator("#province").select_option("Ontario")
            page.locator("#search").click()
            expect(page.locator("#status")).to_contain_text("approved positions")
            assert 1 <= page.locator("#matches article").count() <= 25
            first=page.locator("#matches article").first
            expect(first).to_contain_text("Ontario")
            expect(first).to_contain_text("Cooks")
            page.select_option('#order','quarter')
            assert 'order=quarter' in page.url
            name=first.locator('h3').inner_text()
            first.locator('h3 a').click()
            expect(page.locator('#applied p')).to_contain_text(name)
            assert 'only-employer=' in page.url and page.input_value('#quarter')=='all'
            assert all(text==name for text in page.locator('#matches h3').all_inner_texts())
            page.go_back()
            expect(page.locator('#terms')).to_have_value('cooks')
            expect(page.locator('#order')).to_have_value('quarter')
            expect(page.locator('#province')).to_have_value('Ontario')
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.locator("#terms").fill("<img src=x onerror=alert(1)>")
            page.locator("#search").click()
            expect(page.locator("#status")).to_contain_text("No matching")
            assert not page.locator('#matches img').count()
            expect(page.locator('#trend')).to_be_hidden()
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
