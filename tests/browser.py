"""Run against a locally started server. Uses real browser interactions and adds demo traces."""

import io
import os
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

url = os.getenv("MAINTAINIQ_URL", "http://127.0.0.1:8741")
folder = Path(".local")
frames = []


def capture(page):
    raw = page.screenshot()
    frames.append(Image.open(io.BytesIO(raw)).resize((960, 640), Image.Resampling.LANCZOS))


with sync_playwright() as playwright:
    browser = playwright.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page(viewport={"width": 1200, "height": 800})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(url)
    page.wait_for_selector(".connected")
    page.screenshot(path=folder / "home.png")
    capture(page)
    page.select_option("#asset", "D-12")
    page.fill("textarea", "What fixed weak suction last time?")
    capture(page)
    page.click("button[type=submit]")
    page.wait_for_selector(".warning")
    assert "Cleared duct restriction" in page.inner_text("#page")
    page.click("[data-order='WO-0500']")
    page.wait_for_selector("#dialog[open]")
    assert "Duct obstruction" in page.inner_text("#dialog")
    page.click("#close")
    page.click("[data-vote='1']")
    page.wait_for_selector("[data-vote='1'][aria-pressed=true]")
    page.click("summary")
    assert "get_work_order_history" in page.inner_text("details")
    page.click("a[href='#activity']")
    page.wait_for_selector(".metric")
    capture(page)
    page.click(".entry")
    page.wait_for_selector("[data-vote='1'][aria-pressed=true]")
    page.click("#new")
    page.click(".card")
    page.wait_for_selector(".warning")
    page.wait_for_selector("#allOrders")
    page.screenshot(path=folder / "answer.png", full_page=True)
    link = page.locator(".warning a").get_attribute("href")
    assert link.endswith("#page=38")
    assert page.request.get(url + link).headers["content-type"] == "application/pdf"
    page.click("a[href='#equipment']")
    page.wait_for_selector("[data-ask='B-07']")
    capture(page)
    page.fill("#lookup input", "P0844075V3")
    page.click("#lookup button")
    page.wait_for_selector("#matches a")
    assert "P0844075V3" in page.inner_text("#matches")
    page.click("[data-ask='B-07']")
    page.fill("textarea", "G0844 has a noisy spindle")
    page.click("button[type=submit]")
    page.get_by_text("Unable to verify an answer").wait_for()
    page.set_viewport_size({"width": 390, "height": 844})
    page.click("[data-ask]")
    page.wait_for_selector("#cards")
    page.screenshot(path=folder / "mobile.png", full_page=True)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    for i in (1, 2):
        page.click(f"[data-example='{i}']")
        page.wait_for_selector(".warning")
        assert "Unable to verify" not in page.inner_text("#page")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.click("[data-ask]")
    assert not errors, errors
    browser.close()
# No manufacturer pages or manual excerpts in the public walkthrough.
frames[0].save(
    folder / "demo.gif",
    save_all=True,
    append_images=frames[1:],
    duration=[2400, 2200, 2400, 2400],
    loop=0,
)
print("Browser checks passed")
