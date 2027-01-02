"""Optional UI review. Run after rebuilding the demo, with Playwright and Edge installed."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
BOARD = ROOT / "skills/game-dashboard/scripts/board.py"
DEMO = ROOT / "docs/game-dashboard/index.html"


def review_work_list(page, project):
    def task(key, kind, title, priority):
        subprocess.run([sys.executable, "-B", BOARD, "--project", project, "--game",
                        "set", key, "--kind", kind, "--title", title, "--priority", priority], check=True)

    task("jump", "bug", "Jump height", "critical")
    task("camera", "feature", "Follow the player", "low")
    page.goto((Path(project) / ".game-dashboard/index.html").as_uri())
    page.reload()
    assert page.locator(".compactRow").count() == 2
    assert not page.locator("#completedTasks").count()
    assert page.locator(".urgency").all_text_contents() == ["critical", "low"]
    assert page.locator(".urgency svg").count() == 1
    assert page.locator(".compactRow > svg").first.get_attribute("aria-label") == "bug"
    assert page.locator(".compactRow > svg").last.get_attribute("aria-label") == "feature"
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
    assert page.is_visible("#playGame.noBuild") == empty
    if empty:
        page.click("#playGame")
        assert page.locator('[data-page="Builds"]').get_attribute("aria-pressed") == "true"
    else:
        assert not page.is_visible("#assignments")
        top = page.locator(".compactRow").first.bounding_box()["y"]
        assert top < (530 if width <= 1140 else 410), (width, top)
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
                page.click("#mine > summary")
                page.get_by_text("Give feedback", exact=True).click()
                assert page.is_visible("#feedbackForm")
                box = page.locator("#discussion").bounding_box()
                outside = (2, box["y"] + 50)
                inside = (box["x"] + 4, outside[1])
                page.mouse.click(*inside)
                assert page.is_visible("#discussion")
                page.mouse.move(*inside)
                page.mouse.down()
                page.mouse.move(*outside)
                page.mouse.up()
                assert page.is_visible("#discussion")
                page.locator("#taskShots .shotStrip button").first.click()
                page.wait_for_selector("#caption", state="visible")
                page.keyboard.press("Escape")
                assert page.is_visible("#discussion")
                page.mouse.click(*outside)
                page.wait_for_selector("#discussion", state="hidden")
                page.wait_for_url(source.as_uri())
                page.get_by_text("Give feedback", exact=True).click()
                page.fill("#comment", "Keep this draft")
                page.once("dialog", lambda dialog: dialog.dismiss())
                page.mouse.click(*outside)
                assert page.is_visible("#discussion") and page.input_value("#comment") == "Keep this draft"
                page.once("dialog", lambda dialog: dialog.accept())
                page.mouse.click(*outside)
                assert not page.is_visible("#discussion")
    print(width, "empty" if empty else "demo", len(sections), "views checked")


def review_layout(page, source, width):
    page.goto(source.as_uri())
    def settings():
        if width <= 1140:
            page.click("#sectionToggle")
        page.focus("#customize")
        page.keyboard.press("Enter")
        assert page.locator("#layoutSettings").evaluate("el=>el.scrollWidth<=el.clientWidth")
    settings()
    page.keyboard.press("Escape")
    settings()
    for key in ("Issues", "Builds", "Play", "Gallery", "Changes", "Agents"):
        page.uncheck(f'#layoutSettings input[value="{key}"]')
    page.click("#layoutSettings .primary")
    for _ in range(2):
        assert not page.is_visible("#playGame")
        assert not page.is_visible("#original aside")
        assert page.locator('[data-page="Issues"]').evaluate("el=>el.hidden")
        assert page.is_visible("#new")
        page.reload()
    settings()
    page.get_by_role("button", name="Show all", exact=True).click()
    page.click("#layoutSettings .primary")
    assert page.is_visible("#playGame")
    assert page.is_visible("#original aside")


def review_assignment_counts(page):
    source = DEMO.read_text(encoding="utf8")
    before, data = source.split('<script type="application/json" id="data">', 1)
    raw, after = data.split("</script>", 1)
    board = json.loads(raw)
    threads = board["threads"]
    items = board["items"]
    def show(due, title, tests, issues):
        page.goto("about:blank")
        page.set_content(before + '<script type="application/json" id="data">' +
                         json.dumps(board) + "</script>" + after)
        assert page.inner_text("#due") == due
        assert page.inner_text("#nextAssignment") == title
        for key, count in [("Test", tests), ("Issues", issues)]:
            assert page.locator(f'[data-page="{key}"] .railCount').text_content() == (str(count) if count else "")
    threads["DR-02"] = [dict(author="dashboard", text="Looks good.", updated=board["updated"])]
    threads["DR-05"] = [dict(author="agent", state="done", text="Fixed.", updated=board["updated"])]
    items["DR-02"]["status"] = "done"
    show("1 waiting", items["DR-01"]["title"], 1, 1)
    threads["DR-01"][-1]["state"] = "working"
    items["DR-01"]["status"] = "active"
    show("1 open", items["DR-01"]["title"], 0, 1)
    items["DR-01"]["status"] = "done"
    show("0 open", "", 0, 1)
    assert page.locator("#assignments details .assignment").count() == 3
    assert page.locator("#completedTasks summary span").text_content() == "4"
    assert page.inner_text("#summary") == "4 of 6 done"
    items["DR-05"].update(status="review", updated="2026-03-01T12:00:00Z")
    show("1 waiting", items["DR-05"]["title"], 1, 1)
    print("Assignment archive, open work, playtests, issues, progress and reopening checked")


def review_agent_badges(page, project):
    source = (Path(project) / ".game-dashboard/index.html").read_text(encoding="utf8")
    before, data = source.split('<script type="application/json" id="data">', 1)
    raw, after = data.split("</script>", 1)
    board = json.loads(raw)
    item = board["items"]["jump"]
    item["t3Threads"] = [{"id": key, "started": item["updated"]} for key in ("first", "latest")]
    html = before + '<script type="application/json" id="data">' + json.dumps(board) + "</script>" + after
    html = html.replace('data-token=""', 'data-token="sample" data-installed="cursor"').replace(
        'id="readState"></script>', 'id="readState">{"seen":{}}</script>')
    runs = [dict(id=str(i), provider=provider, phase=phase, guid=item["guid"], updated=1000-i)
            for i, (provider, phase) in enumerate([("codex", "finished"), ("claude", "working"),
                                                   ("antigravity", "linked"), ("codex", "input"),
                                                   ("cursor", "working"), ("grok", "input")])]
    threads = {"first": {"phase": "input", "url": "t3code://threads/demo/first"},
               "latest": {"phase": "working", "url": "t3code://threads/demo/latest"}}

    def respond(route):
        path = route.request.url.removeprefix("http://board.invalid/")
        if not path:
            return route.fulfill(content_type="text/html", body=html)
        if path == "board":
            return route.fulfill(status=204)
        if path == "agents":
            body = route.request.post_data_json
            if body["action"] == "read":
                assert body["run"] == "3"
                return route.fulfill(json=dict(phase="input", messages=[], session="sample"))
            assert body["action"] == "status"
            return route.fulfill(json=dict(runs=runs, available={"cursor": True, "grok": False}))
        if path == "t3/threads":
            return route.fulfill(json=threads)
        return route.fulfill(json={})

    page.route("**/*", respond)
    try:
        page.goto("http://board.invalid/")
        row = page.locator(".compactRow").filter(has_text="Jump height")
        page.set_viewport_size({"width": 1280, "height": 844})
        page.wait_for_selector(".compactAgents button[data-phase=working]")
        assert row.locator(".threadBadge").all_inner_texts() == ["Cursor · Working"]
        html = html.replace('data-installed="cursor"', 'data-installed=""')
        page.reload()
        row.locator(".compactName").click()
        assert not page.locator("#agentDrawer").count()
        page.click("#dismissThread")
        page.wait_for_url("http://board.invalid/")
        html = html.replace('data-installed=""', 'data-installed="cursor"')
        page.reload()
        page.click("#customize")
        assert page.inner_text('#agentModes [name=cursor] option:checked') == "Auto · detected"
        assert page.inner_text('#agentModes [name=grok] option:checked') == "Auto · not found"
        page.select_option('#agentModes [name=cursor]',"hide")
        page.select_option('#agentModes [name=grok]',"show")
        page.click("#layoutSettings .primary")
        page.reload()
        page.wait_for_selector(".compactAgents button[data-phase=input]")
        assert row.locator(".threadBadge").all_inner_texts() == ["Grok Build · Waiting for you"]
        page.click("#customize")
        page.click("#agentModes button")
        page.click("#layoutSettings .primary")
        assert row.locator(".threadBadge").all_inner_texts() == ["Cursor · Working"]
        page.click("#customize")
        page.get_by_role("button", name="Show all", exact=True).click()
        page.click("#layoutSettings .primary")
        page.wait_for_selector(".compactAgents button[data-phase=input]")
        page.evaluate("refreshThreads()")
        assert row.locator(".threadBadge").count() == 6
        assert "T3 · Waiting for you" in row.inner_text()
        assert "Codex · Waiting for you" in row.inner_text()
        assert "Claude Code · Working" in row.inner_text()
        assert "Antigravity · Linked" in row.inner_text()
        assert "Cursor · Working" in row.inner_text()
        assert "Grok Build · Waiting for you" in row.inner_text()
        assert not page.locator(".compactRow").filter(has_text="Follow the player").locator(".threadBadge").count()
        for width in (1280, 390, 320):
            page.set_viewport_size({"width": width, "height": 844})
            assert row.evaluate("el => el.scrollWidth <= el.clientWidth")
        row.locator("button[data-phase=input]").filter(has_text="Codex").click()
        page.wait_for_selector("#agentView[open]")
        assert not page.is_visible("#discussion")
        page.click("#closeAgent")
        threads["first"]["phase"] = "finished"
        runs[3]["phase"] = "finished"
        page.evaluate("pollAgents(true)")
        page.evaluate("refreshThreads()")
        assert row.locator("a.threadBadge").get_attribute("href") == threads["latest"]["url"]
        assert "Codex · Finished" in row.inner_text()
        page.click("#compact")
        assert page.locator("#tasks article .threadBadge").count() == 6
        page.click("#compact")
        # Hiding a provider removes its controls, history and waiting count.
        page.set_viewport_size({"width": 1280, "height": 844})
        def choose_agents(*visible):
            page.click("#customize")
            for key in ("t3", "codex", "claude", "cursor", "grok", "antigravity"):
                page.select_option(f'#agentModes [name="{key}"]', "show" if key in visible else "hide")
            page.click("#layoutSettings .primary")

        choose_agents("cursor")
        page.reload()
        page.wait_for_selector(".compactAgents button[data-phase=working]")
        assert row.locator(".threadBadge").all_inner_texts() == ["Cursor · Working"]
        page.click("#compact")
        assert page.locator("#tasks article .threadBadge").all_inner_texts() == ["Cursor · Working"]
        page.click("#compact")
        row.locator(".compactName").click()
        page.click("#agentDrawer summary")
        assert page.inner_text("#agentSummary") == "1 working"
        assert page.locator(".localAgents option").all_text_contents() == ["Cursor"]
        assert page.locator(".agentHistory .threadBadge").count() == 1
        assert not page.locator(".t3Panel").count()
        page.click("#dismissThread")
        choose_agents("t3")
        assert row.locator(".threadBadge").count() == 1
        row.locator(".compactName").click()
        page.click("#agentDrawer summary")
        assert page.is_visible(".t3Panel") and not page.locator(".localAgents").count()
        page.click("#dismissThread")
        choose_agents()
        assert not row.locator(".threadBadge").count()
        row.locator(".compactName").click()
        assert not page.locator("#agentDrawer").count()
        page.click("#dismissThread")
        page.click("#customize")
        page.get_by_role("button", name="Show all", exact=True).click()
        page.click("#layoutSettings .primary")
        page.evaluate("pollAgents(true)")
        assert row.locator(".threadBadge").count() == 6
        # One linked agent should fit the same lines as an unlinked task.
        runs[:] = [dict(runs[0], guid=board["items"]["camera"]["guid"])]
        page.evaluate("pollAgents(true)")
        cli = page.locator(".compactRow").filter(has_text="Follow the player")
        for width in (1280, 390, 320):
            page.set_viewport_size({"width": width, "height": 844})
            for task in (row, cli):
                badge = task.locator(".threadBadge").bounding_box()
                status = task.locator(".compactStatus").bounding_box()
                assert badge["y"] <= status["y"] + status["height"]/2 <= badge["y"] + badge["height"]
                assert task.bounding_box()["height"] <= (44 if width == 1280 else 60)
        row.locator(".compactName").evaluate("el => el.textContent += ' at the edge of the moving platform'.repeat(4)")
        assert row.evaluate("el => el.scrollWidth <= el.clientWidth")
        row.locator(".compactName").click()
        assert page.inner_text("#taskTitle") == "Jump height"
        page.click("#dismissThread")
        page.locator(".compactName").filter(has_text="Jump height").click()
        page.click("#agentDrawer summary")
        for width in (390, 880, 1280):
            page.set_viewport_size({"width": width, "height": 844})
            page.select_option(".localAgents select", "cursor")
            assert page.is_enabled(".launchAgent")
            assert "may incur charges" in page.inner_text(".localAgents")
            page.select_option(".localAgents select", "grok")
            assert page.is_disabled(".launchAgent")
            assert "Install grok" in page.inner_text(".localAgents")
            assert page.locator("#discussion").evaluate("el => el.scrollWidth <= el.clientWidth")
        page.click("#dismissThread")
        print("Mixed CLI and T3 badges, live transitions, responsive widths and session links checked")
    finally:
        page.unroute("**/*", respond)


def review_themes(browser):
    source = DEMO.read_text(encoding="utf8")
    for style in ("default", "arcade", "cozy", "fantasy", "scifi", "summit1g", "xqc"):
        page = browser.new_page(viewport={"width": 390, "height": 844})
        page.set_content(source.replace("applyTheme(d.theme)", f"applyTheme({{style:'{style}'}})"))
        page.click("#mine > summary")
        ratio = page.evaluate("""() => {
            const search = document.querySelector('#workSearch')
            const css = getComputedStyle(search)
            const hint = getComputedStyle(search, '::placeholder')
            const ctx = document.createElement('canvas').getContext('2d')
            function luminance(color) {
                ctx.fillStyle = color
                ctx.fillRect(0,0,1,1)
                const [r,g,b] = Array.from(ctx.getImageData(0,0,1,1).data, n => n/255)
                    .map(x => x <= .04045 ? x/12.92 : ((x+.055)/1.055)**2.4)
                return .2126*r + .7152*g + .0722*b
            }
            const stripe = getComputedStyle(document.querySelector('.assignment')).borderLeftColor
            const accent = getComputedStyle(document.querySelector('#new')).backgroundColor
            if (stripe !== accent) throw Error('Missing assignment accent')
            if (getComputedStyle(document.querySelector('#ridge canvas')).objectFit !== 'cover')
                throw Error('Banner is stretched')
            if (getComputedStyle(document.querySelector('[data-status=review] .compactStatus')).color === accent)
                throw Error('Verification color matches action accent')
            return (luminance(hint.color)+.05)/(luminance(css.backgroundColor)+.05)
        }""")
        assert ratio >= 4.5, (style, ratio)
        print(style, "search contrast", round(ratio, 2))
        page.close()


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
            review_layout(page, Path(project) / ".game-dashboard/index.html", width)
        review_work_list(page, project)
        review_assignment_counts(page)
        review_agent_badges(page, project)
        review_themes(browser)
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    main()
