"""Verifica a interface no Chromium sem dados reais."""
import threading
from http.server import ThreadingHTTPServer

from playwright.sync_api import sync_playwright, expect
from app import Handler

server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
try:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("response", lambda r: errors.append(f"{r.status}: {r.url}") if r.status >= 400 else None)
        page.goto(f"http://127.0.0.1:{server.server_port}/")
        expect(page.get_by_role("heading", name="Especifique antes de construir.")).to_be_visible()
        page.get_by_role("button", name="Executar revisão").click()
        expect(page.get_by_role("heading", name="Acesso e autenticação")).to_be_visible()
        page.locator("#objetivo").fill("Reduzir tempo de resposta da API")
        page.locator("#criterios").fill("")
        page.get_by_role("button", name="Executar revisão").click()
        expect(page.get_by_role("heading", name="Desempenho")).to_be_visible()
        expect(page.get_by_text("Desempenho sem limite numérico", exact=False)).to_be_visible()
        for width in (320, 390, 768, 1440):
            page.set_viewport_size({"width": width, "height": 960})
            assert page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth"), width
        assert page.locator('footer img').evaluate("(img) => img.complete && img.naturalWidth > 0")
        assert not errors, errors
        browser.close()
        print("Navegação, classificação, critérios, recursos e quatro larguras: OK.")
finally:
    server.shutdown()
    server.server_close()
