"""Run with the local API and optional Live Server. Uses Chrome's software renderer."""
import os

from playwright.sync_api import expect, sync_playwright

url = os.environ.get("FRAMESEARCH_URL", "http://127.0.0.1:8621")
with sync_playwright() as driver:
    for enabled in (True, False):
        args = ["--enable-unsafe-swiftshader"] if enabled else ["--disable-webgl"]
        browser = driver.chromium.launch(channel="chrome", args=args, headless=True)
        for width in (1280, 390):
            page = browser.new_page(viewport={"width":width, "height":800}, reduced_motion="reduce")
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(url, wait_until="domcontentloaded")
            expect(page.locator("article")).to_have_count(48)
            if enabled:
                model = page.locator("#stage canvas")
                expect(model).to_be_visible()
                image = model.screenshot()
                page.click('[data-ink="#ad3214"]')
                expect(page.locator('[data-ink="#ad3214"]')).to_have_attribute("aria-pressed","true")
                assert image != model.screenshot()
                model.press("ArrowLeft")
                page.locator(".open").first.click()
                page.click("#view3d")
                expect(page.locator("#model canvas")).to_be_visible()
                page.keyboard.press("Escape")
                expect(model).to_have_count(1)
            else:
                expect(page.locator("#fallback")).to_be_visible()
                expect(page.locator(".swatches")).to_be_hidden()
            page.click("#focus")
            expect(page.locator("#query")).to_be_focused()
            assert not errors, errors
            print(width, "WebGL" if enabled else "fallback", "OK")
            page.close()
        browser.close()
