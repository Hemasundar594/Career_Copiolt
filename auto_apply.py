from pathlib import Path

from playwright.sync_api import sync_playwright

from config import AUTO_APPLY_HEADLESS


class AutoApplyAssistant:
    """
    Approval-first helper. It opens the application page and can pre-fill common fields,
    but intentionally stops before clicking final submit.
    """

    def run(self, url: str, resume_path: Path, profile: dict[str, str]) -> str:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=AUTO_APPLY_HEADLESS)
            page = browser.new_page()
            page.goto(url, wait_until="domcontentloaded")
            self._safe_fill(page, "input[name*=name i]", profile.get("name", ""))
            self._safe_fill(page, "input[type=email]", profile.get("email", ""))
            self._safe_fill(page, "input[name*=phone i]", profile.get("phone", ""))
            self._safe_upload(page, resume_path)
            page.pause()
            browser.close()
        return "Browser paused for manual review. Submit only after confirming all fields."

    @staticmethod
    def _safe_fill(page, selector: str, value: str) -> None:
        if value and page.locator(selector).count():
            page.locator(selector).first.fill(value)

    @staticmethod
    def _safe_upload(page, resume_path: Path) -> None:
        file_inputs = page.locator("input[type=file]")
        if file_inputs.count() and resume_path.exists():
            file_inputs.first.set_input_files(str(resume_path))
