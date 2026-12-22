"""Open the portfolio as local files and verify the published entry points in Chrome."""
import csv
from hashlib import sha256
from urllib.parse import parse_qs, urlsplit
import json
from pathlib import Path
import shutil

from playwright.sync_api import sync_playwright, expect

HOME = (Path(__file__).resolve().parents[1] / "index.html").as_uri()


def check_detector_example(page, width):
    expect(page.locator("#copyLab")).to_be_visible()
    expect(page.locator("#fileOrder option")).to_have_count(24)
    expect(page.locator("#importedCounts b")).to_have_text(["40,230", "150", "220", "39,094"])
    expect(page.locator("#matchTotal")).to_have_text("12 of 24 orders match")
    page.click("#reversePair")
    expect(page.locator("#importedCounts b")).to_have_text(["150", "40,230", "220", "39,094"])
    expect(page.locator("#collisionExample")).to_have_attribute(
        "href", "https://andrsbv.github.io/six-state-boundary/detectors.html?mode=duplicate&swap=1")
    page.locator("#trialStrip i").first.click()
    expect(page.locator("#importedCounts .changed")).to_have_count(0)
    page.select_option("#recipient", "VV")
    expect(page.locator("#matchTotal")).to_have_text("0 of 24 orders match")
    page.select_option("#fileOrder", "23")
    expect(page.locator("#importedCounts b")).to_have_text(["39,094", "40,230", "150", "220"])
    if width == 1366:
        # Count every directed copy once. Only neighboring columns can tie
        # without forcing a reordering, and then only in half the orders.
        labels = ["HH", "HV", "VH", "VV"]
        matches = 0
        for i, source in enumerate(labels):
            page.select_option("#donor", source)
            options = page.locator("#recipient option").all_text_contents()
            assert options == [s for s in labels if s != source]
            for target in options:
                page.select_option("#recipient", target)
                count = page.locator("#trialStrip .same").count()
                assert count == (12 if abs(i - labels.index(target)) == 1 else 0)
                matches += count
        assert matches == 72
    page.select_option("#donor", "HH")
    page.select_option("#recipient", "HV")
    page.select_option("#fileOrder", "0")
    expect(page.locator("#collisionExample")).to_have_attribute(
        "href", "https://andrsbv.github.io/six-state-boundary/detectors.html?mode=duplicate")


def exercise(browser, width):
    page = browser.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("request", lambda r: errors.append(r.url) if r.url.startswith(("http:", "https:")) else None)
    page.set_default_timeout(5000)

    def fits():
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), (width, page.url)
        assert not errors, errors

    def open_demo(name):
        page.goto(HOME)
        page.locator('.index a[href="#six"]').click()
        expect(page.locator("article .experiment")).to_have_count(5)
        expect(page.locator("#probe .lens")).to_be_visible()
        expect(page.locator("#six .try")).to_have_attribute(
            "href", "https://andrsbv.github.io/six-state-boundary/?avg=28&shift=0")
        for selector in ['#six', '#bitcoin', '#actions', '#boundary', '#triage', '#about']:
            assert page.locator(selector).count() == 1
        for link in page.locator('a[href]').all():
            href = link.get_attribute('href')
            if href.startswith('#'):
                assert page.locator(href).count() == 1
        for url in page.locator('a[href], img[src]').evaluate_all(
                "(els) => els.map(el => el.getAttribute('href') || el.getAttribute('src'))"):
            parts = urlsplit(url)
            if not parts.scheme and parts.path:
                asset = Path(__file__).resolve().parents[1] / parts.path
                assert asset.is_file(), url
                assert parse_qs(parts.query)["v"] == [sha256(asset.read_bytes()).hexdigest()[:10]], url
        assert page.evaluate("document.fonts.check('700 30px Jost')")
        fits()
        page.locator(f'.index a[href="#{name}"]').click()
        expect(page.locator("article:visible")).to_have_count(1)
        expect(page.locator("#" + name)).to_be_visible()
        fits()
        page.locator("#" + name + " .try").click()
        page.wait_for_load_state()

    page.goto(HOME)
    expect(page.locator("#probe")).to_be_visible()
    expect(page.locator("#compareAB")).to_have_attribute(
        "href", "https://andrsbv.github.io/six-state-boundary/atlas.html?pin=0.23,0.28,0.33&seed=8")
    expect(page.locator("#xyPair")).to_have_attribute(
        "href", "https://andrsbv.github.io/six-state-boundary/crossbasis.html?source=xy&h=3921&k=1.05095")
    expect(page.locator("#ownCounts")).to_have_attribute(
        "href", "https://andrsbv.github.io/six-state-boundary/crossbasis.html?source=local")
    expect(page.locator("#otherBases")).to_have_attribute(
        "href", "https://andrsbv.github.io/six-state-boundary/crossbasis.html?source=toronto")
    expect(page.locator("#note")).to_have_attribute(
        "href", "https://andrsbv.github.io/six-state-boundary/basis-checks.pdf")
    expect(page.locator("#optical")).to_have_attribute(
        "href", "https://andrsbv.github.io/six-state-boundary/coincidences.html")
    expect(page.locator("#pinValue")).to_have_text("D = −0.00800")
    page.press("#slide", "End")
    expect(page.locator("#pinValue")).to_have_text("D = +0.01900")
    expect(page.locator("#six .try")).to_have_attribute(
        "href", "https://andrsbv.github.io/six-state-boundary/?avg=28&shift=5")
    lens = page.locator("#probe .lens")
    box = lens.bounding_box()
    lens.click(position={"x": box["width"] / 2, "y": box["height"] / 2})
    expect(page.locator("#pinValue")).to_have_text("D = −0.00800")
    lens.click(position={"x": box["width"] * 290 / 380, "y": box["height"] / 2})
    expect(page.locator("#pinValue")).to_have_text("D = +0.01900")
    page.click("#boundaryPoint")
    expect(page.locator("#six .try")).to_have_attribute(
        "href", "https://andrsbv.github.io/six-state-boundary/?avg=28&shift=edge")
    expect(page.locator("#detectorExample")).to_have_attribute(
        "href", "https://andrsbv.github.io/six-state-boundary/detectors.html?order=0231")
    expect(page.locator("#contributions .statusline")).to_have_count(3)
    for element, number in [("duplicatePR", 91), ("numpyPR", 90)]:
        expect(page.locator("#"+element)).to_have_attribute(
            "href", f"https://github.com/KwiatLab/Quantum-Tomography/pull/{number}")
    expect(page.locator("#residualExample")).to_have_attribute(
        "href", "https://andrsbv.github.io/six-state-boundary/residuals.html?source=toronto&omit=ZY")
    assert page.locator(".detectorFigure img").evaluate("el => el.complete && el.naturalWidth === 960")
    check_detector_example(page, width)
    fits()
    expect(page.locator("#marginalExample")).to_have_attribute(
        "href", "https://andrsbv.github.io/six-state-boundary/crossbasis.html?source=toronto&lang=en#marginals")
    expect(page.locator("#precisionExample")).to_have_attribute(
        "href", "https://andrsbv.github.io/six-state-boundary/?avg=28&shift=1.69&tol=0.005#precision")
    expect(page.locator("#pinValue")).to_have_text("D = 0")
    target = urlsplit(page.locator("#sensitivity").get_attribute("href"))
    assert target.fragment == "sensitivity"
    query = parse_qs(target.query)
    assert float(query["m"][0]) == .28
    rates = [.42*(1-float(v)) for v in query["w"][0].split(",")]
    assert abs(sum(rates)-.84)<1e-12
    assert abs(max((1-sum(rates)+v)**2-v*(1-v) for v in rates))<1e-12
    page.press("#slide", "ArrowRight")
    expect(page.locator("#slide")).to_have_value("1.69")
    expect(page.locator("#pinValue")).to_have_text("D = +0.00001")
    page.press("#slide", "Home")
    expect(page.locator("#pinValue")).to_have_text("D = −0.00800")
    fits()

    page.press('.index a[href="#six"]', "ArrowDown")
    expect(page.locator("#bitcoin")).to_be_visible()
    expect(page.locator('.index a[aria-current]')).to_have_attribute("href", "#bitcoin")
    expect(page.locator("#distance")).to_contain_text("5 of 8 bits differ in byte 3")
    expect(page.locator("#binary .different")).to_have_count(10)
    page.locator("#octets button").last.click()
    assert parse_qs(urlsplit(page.locator("#bitcoin .try").get_attribute("href")).query)["byte"] == ["20"]
    page.press('.index a[href="#bitcoin"]', "End")
    expect(page.locator("#triage")).to_be_visible()
    fits()
    page.go_back()
    expect(page.locator("#bitcoin")).to_be_visible()
    page.reload()
    expect(page.locator("#bitcoin")).to_be_visible()
    page.click('.index a[href="#six"]')
    page.click("#six summary")
    expect(page.locator("#ownCounts")).to_be_visible()
    fits()

    page.click('.index a[href="#triage"]')
    page.locator("#parts button").nth(1).click()
    expect(page.locator("#sample .spot")).to_have_text("[credentials-redacted]@")
    page.locator("#parts button").last.click()
    expect(page.locator("#sample .spot")).to_have_text("/[path-redacted]")
    fits()
    page.click('.index a[href="#actions"]')
    page.click('[data-file="review"]')
    assert page.locator("#actions .try").get_attribute("href").endswith("#review/diff")
    page.click("#actions .try")
    expect(page.locator("#route [aria-current] small")).to_have_text("L19")
    expect(page.locator("#outgoing")).to_have_text("relay / title")
    page.goto(HOME + "#boundary")
    expect(page.locator("#four")).to_have_text("99.7%")
    expect(page.locator("#many")).to_have_text("54.7%")
    page.click("#largest")
    expect(page.locator("#four")).to_have_text("98.3%")
    expect(page.locator("#many")).to_have_text("5.9%")
    fits()
    order_target = urlsplit(page.locator("#orderExample").get_attribute("href"))
    assert order_target.fragment == "order" and parse_qs(order_target.query)["us"] == ["10000"]
    page.click("#boundary .try")
    expect(page.locator("#ms")).to_have_value("3.2")
    expect(page.locator("#live0")).to_have_text("98.3%")
    expect(page.locator("#live1")).to_have_text("5.9%")
    page.click("#readingLink")
    expect(page.locator("#ms")).to_have_value("3.2")

    page.click("#orderReset")
    expect(page.locator("#orderTime")).to_have_text("10 ms")
    expect(page.locator("#orderStats")).to_contain_text("0.3340%")
    with page.expect_download() as order_file:
        page.click("#orderDownload")
    orders = json.loads(Path(order_file.value.path()).read_text())
    assert [row["first_start"] for row in orders] == [2, 157]
    assert [row["longest"] for row in orders] == [1, 15]
    share = orders[1]["reference"]
    assert abs(int(share["at_least"]) / int(share["all"]) - .00334022316272) < 1e-13
    assert [row["bursts"] for row in orders] == [3, 224]
    fixed = orders[1]["fixed_bursts"]
    assert abs(int(fixed["at_least"]) / int(fixed["all"]) - 0.0133789624984) < 1e-13
    expect(page.locator("#pairs button")).to_have_count(7)
    for pair, longest in ((3, 14), (6, 7)):
        page.locator("#pairs button").nth(pair).click()
        expect(page.locator("#lane1 button")).to_contain_text(str(longest))
        link = page.locator("#readingLink").get_attribute("href")
        assert parse_qs(urlsplit(link).query)["pair"] == [str(pair)]
        page.goto(link)
        expect(page.locator("#pairs [aria-pressed=true]")).to_contain_text(f"Pair {pair}")
        fits()
    page.click("#reset")
    expect(page.locator("#orderStats")).to_contain_text("1.3379%")
    page.press("#orderSlider", "Home")
    expect(page.locator("#ms")).to_have_value("0")
    expect(page.locator("#orderStats")).to_contain_text("100%")
    fits()

    open_demo("triage")
    expect(page.locator("details[open] strong")).to_have_text("70")
    assert not page.locator("a").count()
    page.click("#order")
    assert page.locator("details").evaluate_all("(els) => els.map(e => +e.dataset.score)") == [70, 5, 0, 0]
    page.click("#hosts")
    expect(page.locator("main.focus-host details[open] [data-host]")).to_have_text("192[.]0[.]2[.]1")
    fits()
    fits()
    page.click("[data-filter=needs_review]")
    expect(page.locator("details:visible")).to_have_count(1)
    page.select_option("select", "embedded_url")
    expect(page.locator("#empty")).to_be_visible()
    page.click("[data-filter=all]")
    expect(page.locator("details:visible")).to_have_count(1)
    page.click("details:visible summary")
    expect(page.locator(".inside:visible")).to_contain_text("Redirect behavior")
    fits()

    open_demo("bitcoin")
    expect(page.locator("#count")).to_contain_text("3 new")
    expect(page.locator("#segments button")).to_have_count(20)
    expect(page.locator("#offset")).to_have_value("3")
    expect(page.locator(".distance").filter(has_text="79 of 160")).to_have_count(1)
    page.locator("#segments button").last.click()
    page.locator(".distance button").first.click()
    expect(page.locator("#offset")).to_have_value("3")
    page.locator("#segments button").last.click()
    expect(page.locator("#offset")).to_have_value("20")
    expect(page.locator("#fieldNote")).to_contain_text("Script offset 22 ")
    fits()
    open_demo("actions")
    expect(page.locator(".add")).to_have_count(3)
    expect(page.locator("#incoming")).to_have_text("inputs.title")
    expect(page.locator("#outgoing")).to_contain_text("TITLE in the environment")
    page.click("[data-mode=split]")
    expect(page.locator(".add")).to_have_count(3)
    expect(page.locator(".spacer")).to_have_count(2)
    fits()
    page.click("#next")
    expect(page.locator("#route [aria-current] small")).to_have_text("L8")
    fits()
    page.click('a[href="composite-risky.html"]')
    expect(page.locator("article")).to_have_count(1)
    fits()
    page.goto(HOME)
    page.click('.index a[href="#actions"]')
    page.click('a[href^="demos/workflow-trust-auditor.html?"]')
    expect(page.locator("article")).to_have_count(7)
    expect(page.locator("#files button")).to_have_count(3)
    page.locator("#files button").filter(has_text="relay.yml").click()
    expect(page.locator("article:visible")).to_have_count(1)
    page.click("#nextPending")
    expect(page.locator("article:visible")).to_be_focused()
    fits()

    open_demo("boundary")
    a, b = page.locator("#run0"), page.locator("#run1")
    expect(a).to_contain_text("3 / 1,000")
    expect(b).to_contain_text("453 / 1,000")
    fits()
    expect(page.locator("#legend0")).to_contain_text("4 clients")
    expect(page.locator("#legend1")).to_contain_text("24 clients")
    page.click("[data-floor='99']")
    expect(page.locator(".ticks span").last).to_have_text("99%")
    expect(page.locator("#dot1")).to_be_hidden()
    expect(page.locator("#dot0")).to_be_visible()
    expect(page.locator("#scaleInfo")).to_have_text("B below 99%")
    expect(page.locator("#ms")).to_have_value("10")
    page.click("#nextSample")
    assert float(page.locator("#ms").input_value()) > 10
    page.click("#prevSample")
    assert float(page.locator("#ms").input_value()) <= 10
    page.click("[data-floor='95']")
    expect(page.locator(".ticks span").last).to_have_text("95%")
    fits()
    page.click("#reset")
    expect(page.locator(".ticks span").last).to_have_text("0%")
    expect(page.locator("#solution")).to_have_text("20.518 ms")
    page.click("#useLimit")
    expect(page.locator("#ms")).to_have_value("20.518")
    expect(page.locator("#outcome")).to_contain_text("Within limit")
    page.click("#under")
    expect(page.locator("#ms")).to_have_value("20.517")
    expect(page.locator("#lane1 output")).to_contain_text("#164")
    expect(page.locator("#outcome")).to_contain_text("Limit exceeded")
    page.fill("#streakLimit", "0")
    page.press("#streakLimit", "Tab")
    page.click("#useLimit")
    expect(page.locator("#ms")).to_have_value("59.793")
    page.fill("#streakLimit", "1000")
    page.press("#streakLimit", "Tab")
    expect(page.locator("#under")).to_be_disabled()
    fits()
    page.click("#reset")
    expect(page.locator("#lane1 button")).to_contain_text("15")
    page.click("#lane1 button")
    expect(page.locator("#lane1 output")).to_contain_text("#157")
    page.press("#lane1 canvas", "ArrowRight")
    expect(page.locator("#lane1 output")).to_contain_text("#158")
    page.press("#lane1 canvas", "End")
    expect(page.locator("#lane1 output")).to_contain_text("#1,000")
    page.click("[data-cover=p95]")
    expect(page.locator("#ms")).to_have_value("21.51")
    page.click("[data-cover=p99]")
    expect(page.locator("#ms")).to_have_value("30.32")
    expect(page.locator("#full")).to_be_checked()
    page.click("#reset")
    page.fill("#ms", "5")
    page.press("#ms", "Tab")
    expect(a).to_contain_text("10 / 1,000")
    expect(b).to_contain_text("841 / 1,000")
    page.check("#full")
    page.press("#budget", "End")
    expect(b).to_contain_text("0 / 1,000")
    expect(a).to_contain_text("0 / 1,000")
    page.click("#reset")
    page.locator("#plot").click(position={"x": 10, "y": 20})
    assert 0 < float(page.locator("#ms").input_value()) < 10
    page.click("#reset")
    with page.expect_download() as download:
        page.click("#export")
    with Path(download.value.path()).open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 2000
    assert all((int(r["latency_us"]) > 10000) == bool(int(r["over_budget"])) for r in rows)
    assert sum(int(r["over_budget"]) for r in rows) == 456

    def load(recording):
        with page.expect_file_chooser() as chooser:
            page.click("#run0 button")
        chooser.value.set_files({"name": "local.json", "mimeType": "application/json",
                                 "buffer": json.dumps(recording).encode()})

    load({"requests": 3, "concurrency": 1, "payload_bytes": 1024,
          "samples": {"schema": "boundary-latency-v1", "unit": "us", "order": "submission",
                      "values": [10000, 0, 10001]}})
    expect(a).to_contain_text("1 / 3")
    expect(page.locator("#orderStats .orderRow").first).to_contain_text("1 / 3")
    expect(page.locator("#readingLink")).to_be_hidden()
    assert page.locator("#readingLink").get_attribute("href") is None
    page.click("#lane0 button")
    expect(page.locator("#lane0 output")).to_contain_text("#3 · 10.001 ms over")
    expect(page.locator("#warning")).to_contain_text("Payload sizes differ")
    load({"samples": None})
    expect(page.locator("#error")).to_contain_text("unchanged")
    expect(a).to_contain_text("1 / 3")
    page.click("#reset")
    expect(a).to_contain_text("3 / 1,000")
    page.locator("summary").first.click()
    fits()
    page.close()
    print("Portfolio entry points and latency explorer OK", width)


if __name__ == "__main__":
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=shutil.which("google-chrome") or shutil.which("chromium"))
        for width in (1366, 768, 390, 320):
            exercise(browser, width)
        browser.close()
