"""Optional UI review. Run after rebuilding the demo, with Playwright and Edge installed."""
from pathlib import Path
import subprocess
import sys
import tempfile

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
BOARD = ROOT / "skills/game-dashboard/scripts/board.py"
DEMO = ROOT / "docs/game-dashboard/index.html"


def review(page, source, width, empty):
    page.set_viewport_size({"width": width, "height": 860})
    page.goto(source.as_uri())
    page.wait_for_selector("#playGame")
    if width <= 1140:
        page.click("#sectionToggle")
        page.keyboard.press("Tab")
        page.keyboard.press("Escape")
        assert not page.is_visible("#sectionMenu")
        assert page.evaluate("document.activeElement.id === 'sectionToggle'")
    sections = page.locator("#rail [data-page]").evaluate_all("links=>links.map(x=>x.dataset.page)")
    assert "Board" in sections and "Test" in sections
    for key in sections:
        link = page.locator(f'[data-page="{key}"]')
        if not link.is_visible():
            page.click("#sectionToggle")
        link.click()
        assert link.get_attribute("aria-pressed") == "true"
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (key, width)
        assert page.evaluate("document.querySelector('#rail').scrollWidth<=document.querySelector('#rail').clientWidth")
        if empty and key != "Board":
            assert page.locator("#studio .devEmpty").inner_text().strip(), (key, width)
        if key == "Board":
            page.click("#new")
            assert page.inner_text("#hint") and not page.inner_text("#hint").startswith("Saved")
            page.click("#cancel")
            if not empty:
                page.get_by_text("Give feedback", exact=True).click()
                assert page.is_visible("#feedbackForm")
                page.click("#dismissThread")
    print(width, "empty" if empty else "demo", len(sections), "views checked")


def main():
    with tempfile.TemporaryDirectory() as project, sync_playwright() as pw:
        subprocess.run([sys.executable, "-B", BOARD, "--project", project, "--game", "init",
                        "--name", "UI review"], check=True)
        browser = pw.chromium.launch(channel="msedge")
        page = browser.new_page()
        page.set_default_timeout(10000)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        for width in (390, 880, 1280):
            review(page, DEMO, width, False)
            review(page, Path(project) / ".game-dashboard/index.html", width, True)
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    main()
