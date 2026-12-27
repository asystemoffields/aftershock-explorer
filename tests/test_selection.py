"""Offline browser regressions. Install playwright and its Chromium browser first."""
from pathlib import Path
import unittest

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1] / "web"
URL = "https://test.invalid/index.html"


class QuakeSelection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pw = sync_playwright().start()
        cls.addClassCleanup(pw.stop)
        cls.browser = pw.chromium.launch()
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        self.context = self.browser.new_context(service_workers="block")
        self.addCleanup(self.context.close)
        self.context.set_default_timeout(8000)
        self.context.route("**/*", self.route)

    def route(self, route):
        url = route.request.url
        if url.startswith("https://earthquake.usgs.gov/earthquakes/feed/"):
            features = [{"id": str(i), "properties": {
                "type": "earthquake", "mag": mag, "time": 1700000000000 - i * 1000,
                "place": place
            }} for i, (mag, place) in enumerate([(4.1, "First"), (6.3, "Selected")])]
            return route.fulfill(json={"features": features}, headers={"Access-Control-Allow-Origin": "*"})
        if url.startswith("https://test.invalid/"):
            path = ROOT / url.removeprefix("https://test.invalid/").split("?")[0]
            if path.is_file() and path.resolve().is_relative_to(ROOT.resolve()):
                return route.fulfill(path=path)
        route.abort()

    def open_page(self):
        page = self.context.new_page()
        page.goto(URL)
        return page

    def test_prompt_does_not_select_event_zero(self):
        page = self.open_page()
        events = page.locator("#quake")
        events.select_option("1")
        self.assertEqual(page.locator("#ms-mag").inner_text(), "M6.3")
        before = page.evaluate("window.__STATE")
        events.select_option("")
        self.assertEqual(page.locator("#ms-place").inner_text(), "Selected")
        self.assertEqual(page.evaluate("window.__STATE"), before)
        events.select_option("0")
        self.assertEqual(page.locator("#ms-mag").inner_text(), "M4.1")
        self.assertEqual(page.locator("#ms-place").inner_text(), "First")


if __name__ == "__main__":
    unittest.main(verbosity=2)
