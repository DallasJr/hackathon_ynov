"""Tests frontend statiques — fichiers devweb et structure HTML."""

from __future__ import annotations

from pathlib import Path

from bs4 import BeautifulSoup

DEVWEB = Path(__file__).resolve().parents[2] / "rendu" / "devweb"

REQUIRED_JS = ("js/app.js", "js/api.js", "js/chat.js", "js/config.js")
REQUIRED_CSS = ("css/app.css",)
REQUIRED_HTML_IDS = (
    "app",
    "messages",
    "message-input",
    "composer-form",
    "btn-send",
    "status-badge",
    "btn-new-chat",
)


class TestStaticAssetsExist:
    def test_index_html_exists(self):
        assert (DEVWEB / "index.html").is_file()

    def test_js_modules_exist(self):
        for rel in REQUIRED_JS:
            assert (DEVWEB / rel).is_file(), f"Missing {rel}"

    def test_css_exists(self):
        for rel in REQUIRED_CSS:
            assert (DEVWEB / rel).is_file()


class TestIndexHtmlStructure:
    def test_required_elements(self):
        html = (DEVWEB / "index.html").read_text(encoding="utf-8")
        soup = BeautifulSoup(html, "html.parser")
        for elem_id in REQUIRED_HTML_IDS:
            assert soup.find(id=elem_id) is not None, f"Missing #{elem_id}"

    def test_lang_french(self):
        html = (DEVWEB / "index.html").read_text(encoding="utf-8")
        soup = BeautifulSoup(html, "html.parser")
        assert soup.html.get("lang") == "fr"

    def test_app_js_module_script(self):
        html = (DEVWEB / "index.html").read_text(encoding="utf-8")
        soup = BeautifulSoup(html, "html.parser")
        script = soup.find("script", src="js/app.js")
        assert script is not None
        assert script.get("type") == "module"

    def test_composer_form_has_textarea(self):
        html = (DEVWEB / "index.html").read_text(encoding="utf-8")
        soup = BeautifulSoup(html, "html.parser")
        form = soup.find("form", id="composer-form")
        assert form is not None
        assert form.find("textarea", id="message-input") is not None


class TestConfigJsContent:
    def test_default_api_url(self):
        content = (DEVWEB / "js" / "config.js").read_text(encoding="utf-8")
        assert "localhost:8080" in content
        assert "getApiBaseUrl" in content

class TestApiJsContent:
    def test_chat_endpoint_reference(self):
        content = (DEVWEB / "js" / "api.js").read_text(encoding="utf-8")
        assert "/chat" in content
