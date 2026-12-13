import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread

import pytest
from playwright.sync_api import Error, expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def browser_page():
    handler = functools.partial(SimpleHTTPRequestHandler, directory=ROOT / "web")
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with sync_playwright() as driver:
            try:
                browser = driver.chromium.launch(
                    executable_path=os.getenv("KWALE_CHROME") or None,
                    args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"],
                )
            except Error as error:
                if "Executable doesn't exist" not in str(error):
                    raise
                pytest.skip("Install Playwright Chromium or provide KWALE_CHROME.")
            with browser:
                page = browser.new_page(viewport={"width": 1440, "height": 1000})
                yield page, f"http://127.0.0.1:{server.server_port}/"
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


def test_browser_twin_and_field_plot(browser_page):
    page, address = browser_page
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(address)
    page.wait_for_function("document.querySelector('#flow').textContent !== '—'")
    assert page.evaluate("THREE.REVISION") == "160"
    assert page.locator("#scene").evaluate("c => c.width > 0 && c.height > 0")
    base = float(page.locator("#flow").inner_text())
    assert 8.4 < base < 8.5
    page.locator("#play").click()
    phase = page.locator("#scrub").input_value()
    page.wait_for_timeout(150)
    assert page.locator("#scrub").input_value() == phase
    page.locator("#fault").select_option("seal")
    page.wait_for_function("Number(document.querySelector('#flow').textContent) < 5")
    page.locator("#view").select_option("inspect")
    page.locator("#component").select_option("Plunger and seals")
    page.locator("#lighting").select_option("night")
    page.locator("#scene").focus()
    page.keyboard.press("ArrowRight")
    page.locator("#reset").click()
    page.wait_for_function("Number(document.querySelector('#flow').textContent) > 8")
    assert page.locator("#view").input_value() == "cutaway"
    assert page.locator("#lighting").input_value() == "day"
    page.get_by_text("Simulated water level", exact=True).wait_for()
    page.locator("#view").select_option("terrain")
    page.get_by_text("Mabovo Mrima · measured elevation", exact=True).wait_for()
    assert not page.locator("#water-level").is_visible()
    assert page.locator("#terrain-location").inner_text().endswith("m at pump")
    assert "65 samples at 30 m spacing" in page.locator("#profile-summary").inner_text()
    page.locator("#terrain-site").select_option("A/01/12")
    page.get_by_text("Gazi Primary School · measured elevation", exact=True).wait_for()
    assert "19 m at pump" in page.locator("#terrain-location").inner_text()
    page.locator("#profile-axis").select_option("north")
    assert "South–north section" in page.locator("#profile-summary").inner_text()
    with page.expect_download() as downloaded:
        page.locator("#profile-download").click()
    path = downloaded.value.path()
    rows = path.read_text().splitlines()
    assert len(rows) == 66 and rows[33] == "0,0,0,18.8"
    page.locator("#field-view").select_option("availability")
    assert "reporting pumps" in page.locator("#field-caption").inner_text()
    assert not errors
    screenshot_dir = os.getenv("KWALE_SCREENSHOTS")
    if screenshot_dir:
        target = Path(screenshot_dir)
        target.mkdir(parents=True, exist_ok=True)
        page.locator("#terrain-site").select_option("B/63/14")
        page.evaluate("window.scrollTo(0,0)")
        page.screenshot(path=target / "twin-terrain.png", animations="disabled")
        page.locator("#profile").screenshot(path=target / "terrain-profile.png", animations="disabled")
        page.locator("#view").select_option("cutaway")
        page.evaluate("window.scrollTo(0,0)")
        page.screenshot(path=target / "twin-cutaway.png", animations="disabled")
        page.locator("#view").select_option("external")
        page.evaluate("window.scrollTo(0,0)")
        page.screenshot(path=target / "twin-exterior.png", animations="disabled")
    page.set_viewport_size({"width": 390, "height": 844})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def test_running_dashboard_browser(browser_page):
    address = os.getenv("KWALE_DASHBOARD_TEST_URL")
    if not address:
        pytest.skip("Set KWALE_DASHBOARD_TEST_URL to test a live dashboard.")
    page, _ = browser_page
    page.goto(address)
    page.get_by_role("heading", name="Executive overview").wait_for(timeout=45000)
    page.get_by_text("Reported weeks", exact=True).wait_for(timeout=45000)
    screenshot_dir = os.getenv("KWALE_SCREENSHOTS")
    if screenshot_dir:
        page.screenshot(path=Path(screenshot_dir) / "dashboard.png", animations="disabled")
    page.get_by_text("Interactive 3D twin", exact=False).first.click()
    frame = page.frame_locator("iframe[title*='Afridev']")
    frame.get_by_text("8.48", exact=True).wait_for(timeout=30000)
    frame.locator("#view").select_option("terrain")
    frame.get_by_text("Mabovo Mrima · measured elevation", exact=True).wait_for()
    page.get_by_role("button", name="Engineering assistant").click()
    page.get_by_label("Ask about this project").fill("What is an anomaly?")
    page.get_by_role("button", name="Ask", exact=True).click()
    page.get_by_text("Dashboard data mode:", exact=False).first.wait_for()


def test_dashboard_documentation_links(browser_page):
    address = os.getenv("KWALE_DASHBOARD_TEST_URL")
    if not address:
        pytest.skip("Set KWALE_DASHBOARD_TEST_URL to test a live dashboard.")
    page, _ = browser_page
    repository = "RichWOkello/kwale-water-pump-digital-twin"
    source = f"https://github.com/{repository}/blob/main"
    raw = f"https://raw.githubusercontent.com/{repository}/main"
    page.goto(address)
    page.get_by_text("Engineering documentation", exact=False).first.click(timeout=45000)
    page.get_by_role("combobox", name="Document").click()
    page.get_by_role("option", name="FUSION_SITE.md").click()
    expect(page.get_by_role("link", name="Download the native Fusion site archive")).to_have_attribute(
        "href", f"{raw}/fusion/kwale_mabovo_site.f3d"
    )
    expect(page.get_by_role("link", name="Terrain data and attribution")).to_have_attribute(
        "href", f"{source}/docs/TERRAIN.md"
    )
    expect(page.get_by_alt_text("Native Fusion outlet playback through one pump cycle")).to_have_attribute(
        "src", f"{raw}/docs/screenshots/fusion-site-cycle.gif"
    )
    with page.expect_download() as downloaded:
        page.get_by_role("button", name="Download document").click()
    original = (ROOT / "docs" / "FUSION_SITE.md").read_text(encoding="utf-8-sig")
    assert downloaded.value.path().read_text(encoding="utf-8") == original
