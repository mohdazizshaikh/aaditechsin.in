"""Offline browser checks against the real public webroot. Never executes PHP."""
import contextlib
import functools
import http.server
import os
from pathlib import Path
import threading
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

WEB = Path(__file__).resolve().parents[1] / "public_html"
SERVICES = (
    "it-infrastructure", "software-web-development", "it-amc", "cloud-modern-it",
    "security-compliance", "data-management-backup", "it-asset-procurement",
    "smart-office-solutions", "it-special-projects", "video-conferencing-solutions",
    "auditorium-av-solutions", "professional-sound-systems",
    "av-installation-maintenance", "data-recovery",
)


class StaticOnly(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass

    def do_GET(self):
        # A static test server must not expose PHP source or execute the app.
        path = urlsplit(self.path).path.lower()
        if path.endswith(".php") or path.startswith(("/api/", "/portal/", "/track/")):
            self.send_error(404)
            return
        super().do_GET()


@contextlib.contextmanager
def website():
    serve = functools.partial(StaticOnly, directory=str(WEB))
    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), serve) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            thread.join()


def check_layout(page, viewport, route):
    h1 = page.locator("h1")
    expect(h1).to_have_count(1)
    expect(h1).to_be_visible()
    sizes = page.evaluate(
        "() => [document.documentElement.scrollWidth, document.documentElement.clientWidth]"
    )
    if sizes[0] > sizes[1] + 1:
        overflowing = page.evaluate("""() => Array.from(document.querySelectorAll('body *'))
            .map(el => ({name: el.id || el.getAttribute('class') || el.tagName,
                         right: Math.round(el.getBoundingClientRect().right)}))
            .filter(el => el.right > document.documentElement.clientWidth + 1)
            .sort((a, b) => b.right - a.right).slice(0, 8)""")
        raise AssertionError((route, viewport, "horizontal overflow", sizes, overflowing))


def check_home_enquiry(browser, origin):
    # The request is fulfilled in the browser, never sent to a PHP/server endpoint.
    context = browser.new_context(viewport={"width": 390, "height": 844}, service_workers="block")
    config = (WEB / "assets/site-config.js").read_text(encoding="utf-8")
    assert config.count("leadSubmission: false") == 1
    mock_config = config.replace("leadSubmission: false", "leadSubmission: true")
    received, errors = [], []

    def intercept(route):
        req = route.request
        if req.url == origin + "/assets/site-config.js":
            route.fulfill(content_type="application/javascript", body=mock_config)
        elif req.url == origin + "/api/lead.php" and req.method == "POST":
            received.append(req.post_data_json)
            if len(received) == 1:
                route.fulfill(status=503, json={"error": "Synthetic unavailable"})
            else:
                route.fulfill(status=201, json={"ok": True, "reference": "ATL-CI-ONLY"})
        elif req.url.startswith(origin + "/") and req.method in ("GET", "HEAD"):
            route.continue_()
        else:
            route.abort()

    context.route("**/*", intercept)
    page = context.new_page()
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(origin + "/", wait_until="load")
    form = page.locator("#contactForm")
    expect(page.locator(".demo-banner")).to_be_hidden()
    expect(form.get_by_role("link", name="privacy notice")).to_have_attribute("href", "/privacy/")
    form.locator("#fullName").fill("Synthetic Contact Test")
    form.locator("#email").fill("homepage-test@example.invalid")
    form.locator("#service").select_option(label="Data Recovery")
    form.locator("#message").fill("Synthetic enquiry to validate the website form.")
    submit = form.get_by_role("button", name="Send Inquiry")
    submit.click()
    assert not received, "Enquiry accepted without consent"
    form.get_by_role("checkbox").check()
    submit.click()
    status = form.get_by_role("status")
    expect(status).to_contain_text("We could not submit")
    expect(form.locator("#email")).to_have_value("homepage-test@example.invalid")
    submit.click()
    expect(status).to_contain_text("ATL-CI-ONLY")
    expect(form.locator("#email")).to_have_value("")
    assert len(received) == 2 and received[0] == received[1]
    assert received[0]["contactConsent"] == "yes" and received[0]["service"] == "Data Recovery"
    assert not errors, errors
    context.close()


def run():
    with website() as origin, sync_playwright() as playwright:
        options = {"headless": True}
        if executable := os.getenv("CHROMIUM_PATH"):
            options["executable_path"] = executable
        browser = playwright.chromium.launch(**options)
        page_errors, writes = [], []
        context = browser.new_context(viewport={"width": 1366, "height": 900}, service_workers="block")

        def isolate(route):
            request = route.request
            path = urlsplit(request.url).path
            if request.method not in ("GET", "HEAD"):
                writes.append((request.method, path))
                route.abort()
            elif request.url.startswith(origin + "/"):
                route.continue_()
            else:
                route.abort()

        context.route("**/*", isolate)
        page = context.new_page()
        page.on("pageerror", lambda error: page_errors.append(str(error)))

        def browse(path):
            response = page.goto(origin + path, wait_until="load")
            assert response is not None and response.ok, (path, response and response.status)

        browse("/")
        assert page.locator(".av-feature-grid a").count() == 3
        home = page.locator("#contactForm")
        home.locator("#fullName").fill("Synthetic Demo Test")
        home.locator("#email").fill("static-test@example.invalid")
        home.locator("#service").select_option(label="Data Recovery")
        home.locator("#message").fill("Synthetic demo only.")
        home.get_by_role("button", name="Preview Inquiry Submission").click()
        expect(home.get_by_role("status")).to_contain_text("NOT sent or saved")
        page.get_by_role("button", name="Audio Visual & Collaboration").click()
        expect(page.locator("#services .service-card:visible")).to_have_count(4)
        page.get_by_role("button", name="All services").click()
        expect(page.locator("#services .service-card:visible")).to_have_count(14)
        page.get_by_role("button", name="Aaditechs Smart Guide").click()
        page.get_by_role("button", name="Audio Visual / Conferencing").click()
        for answer in ("Conference room", "25 people", "Mumbai hybrid Teams room"):
            page.locator(".chat-input-row input").fill(answer)
            page.locator(".chat-input-row button").click()
        expect(page.locator(".chat-log")).to_contain_text("Your assessment summary is ready")
        page.get_by_role("button", name="Submit inquiry").click()
        page.locator(".chat-contact-form input[name=fullName]").fill("Synthetic Browser Tester")
        page.locator(".chat-contact-form input[name=email]").fill("test@example.invalid")
        page.locator(".chat-contact-form input[name=contactConsent]").check()
        page.locator(".chat-contact-form button[type=submit]").click()
        expect(page.locator(".chat-form-status")).to_contain_text("Demo mode")

        browse("/av-project-planner/")
        page.locator("#projectType").select_option(label="Video Conferencing")
        page.locator("#capacity").select_option(label="11–25")
        page.locator("#siteCity").fill("Mumbai")
        page.locator("#siteStage").select_option(label="New installation")
        page.locator('input[value="Microphones"]').check()
        page.get_by_role("button", name="Preview scope").click()
        expect(page.locator("#scopePreview")).to_contain_text("Microphones")
        page.locator("#fullName").fill("Synthetic Browser Tester")
        page.locator("#email").fill("test@example.invalid")
        page.locator("[name=contactConsent]").check()
        page.get_by_role("button", name="Prepare AV inquiry").click()
        expect(page.locator("#plannerStatus")).to_contain_text("nothing has been sent or saved")
        browse("/privacy/")
        expect(page.locator("main")).to_contain_text("owner review", ignore_case=True)

        for width in (320, 390, 768, 1366):
            page.set_viewport_size({"width": width, "height": 900})
            for path in ("/", *(f"/{slug}/" for slug in SERVICES)):
                browse(path)
                check_layout(page, width, path)
                if path != "/":
                    expect(page.locator("link[rel=canonical]")).to_have_attribute(
                        "href", "https://aaditechs.in" + path
                    )

        # Stress the mobile homepage as fonts and scrollbar widths vary by platform.
        page.set_viewport_size({"width": 304, "height": 900})
        browse("/")
        check_layout(page, 304, "/")
        expect(page.locator(".google-review-heading")).to_be_visible()

        page.set_viewport_size({"width": 390, "height": 844})
        browse("/")
        menu = page.get_by_role("button", name="Toggle menu")
        expect(menu).to_have_attribute("aria-expanded", "false")
        menu.click()
        expect(menu).to_have_attribute("aria-expanded", "true")
        page.locator("#navLinks").get_by_role("link", name="Services", exact=True).click()
        expect(menu).to_have_attribute("aria-expanded", "false")
        assert urlsplit(page.url).fragment == "services"

        assert not page_errors, page_errors
        assert not writes, writes
        context.close()
        check_home_enquiry(browser, origin)
        browser.close()
    print("Browser smoke: 60 route/viewport checks plus narrow homepage, mobile menu, filters, chat, AV planner and home enquiry PASS; zero network submissions")


if __name__ == "__main__":
    run()
