"""Optional UI review. Run after rebuilding the demo, with Playwright and Edge installed."""
from pathlib import Path
import subprocess
import sys
import tempfile

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
BOARD = ROOT / "skills/game-dashboard/scripts/board.py"
DEMO = ROOT / "docs/game-dashboard/index.html"


def review_work_list(page, project):
    def task(key, kind, title):
        subprocess.run([sys.executable, "-B", BOARD, "--project", project, "--game",
                        "set", key, "--kind", kind, "--title", title], check=True)

    task("jump", "bug", "Jump height")
    task("camera", "feature", "Follow the player")
    page.goto((Path(project) / ".game-dashboard/index.html").as_uri())
    page.reload()
    assert page.locator(".compactRow").count() == 2
    assert not page.locator("#completedTasks").count()
    page.click("#compact")
    page.reload()
    assert page.locator("#tasks article").count() == 2
    page.click("#compact")
    page.reload()
    assert page.locator("#compact").get_attribute("aria-pressed") == "true"
    assert page.locator(".compactRow").count() == 2
    page.select_option("#workType", "Bug")
    assert page.locator(".compactRow").count() == 1
    page.fill("#workSearch", "camera")
    assert page.locator(".compactRow").count() == 0
    page.click("#clear")
    assert page.input_value("#updateMode") == "notify"
    assert page.locator(".compactRow").count() == 2
    page.locator(".compactRow").filter(has_text="Jump height").click()
    assert page.inner_text("#taskTitle") == "Jump height"
    page.click("#dismissThread")
    page.click("#compact")
    assert page.locator("#tasks article").count() == 2
    print("Work list refresh, compact preference, filters and task links checked")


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
                toggle = page.get_by_role("button", name="Compact view", exact=True)
                assert not toggle.inner_text().strip()
                toggle.hover()
                assert "detailed cards" in toggle.get_attribute("title")
                order = ["In progress", "To verify", "Blocked", "Planned"]
                assert page.locator("#tasks > .compactRow .compactStatus").all_text_contents() == order
                assert page.inner_text("#completedTasks summary span") == "2"
                assert not page.is_visible("#completedTasks .compactRow")
                page.click("#completedTasks summary")
                assert page.locator("#completedTasks .compactRow:visible").count() == 2
                page.click("#compact")
                assert "one row" in toggle.get_attribute("title")
                assert page.locator("#tasks > article .workStates i").all_text_contents() == order
                assert page.locator("#completedTasks article:visible").count() == 2
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                page.click("#compact")
                page.click("#completedTasks summary")
                page.click('nav [data-key="done"]')
                assert page.locator("#tasks .compactRow:visible").count() == 2
                page.click("#clear")
                page.fill("#workSearch", "DR-06")
                assert page.locator("#completedTasks .compactRow:visible").count() == 1
                page.click("#clear")
                assert not page.is_visible("#completedTasks .compactRow")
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
        review_work_list(page, project)
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    main()
