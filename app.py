"""Interface HTTP local: nenhum requisito é gravado ou enviado à internet."""
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs
import argparse
import re
import secrets

from harness import CATEGORIAS, revisar

BASE = Path(__file__).parent
TOKEN = secrets.token_urlsafe(32)
EXEMPLO = "Restringir o acesso ao painel por perfil de usuário."
ACEITE = "Quando o perfil não possui autorização, o sistema bloqueia o acesso.\nQuando o perfil possui permissão, o sistema exibe o painel."


def lista(items):
    return "".join(f"<li>{escape(str(item))}</li>" for item in items)


def pagina(objetivo=EXEMPLO, criterios=ACEITE, resultado=None, erro=""):
    retorno = """
    <section class="placeholder" aria-label="Resultado da análise">
      <div class="empty-icon" aria-hidden="true">↗</div>
      <h2>Seu requisito, com mais clareza.</h2>
      <p>Execute a revisão para ver o encaminhamento do modelo local, os pontos de atenção e as perguntas de validação.</p>
    </section>"""
    if resultado:
        categoria = CATEGORIAS.get(resultado.categoria, "Categoria indefinida")
        score = f"{resultado.pontuacao:.0%}" if resultado.termos else "—"
        retorno = f"""
        <section class="result" aria-label="Resultado da análise" tabindex="-1" id="resultado">
          <div class="result-head"><div><p class="eyebrow">Triagem do modelo</p><h2>{escape(categoria)}</h2></div><span class="pill">Revisão humana</span></div>
          <p class="score">Pontuação relativa: <strong>{score}</strong></p>
          <p class="subtle">Termos reconhecidos: {escape(", ".join(resultado.termos) or "nenhum")}. Não é uma probabilidade calibrada.</p>
          <div class="result-block"><h3>Pontos de atenção</h3><ul>{lista(resultado.alertas)}</ul></div>
          <div class="result-block"><h3>Perguntas do especialista</h3><ul>{lista(resultado.perguntas)}</ul></div>
          <p class="small">O resultado é uma orientação de estudo. Nenhum requisito é aprovado automaticamente.</p>
        </section>"""
    aviso = f'<p class="error" role="alert">{escape(erro)}</p>' if erro else ""
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#112b40">
<meta name="description" content="Laboratório de revisão de requisitos com aprendizado de máquina e ferramentas controladas.">
<title>SpecPilot AI · Rafael Marques</title>
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/styles.css">
</head>
<body>
<a href="#principal" class="skip">Pular para o conteúdo</a>
<header class="top"><div class="wrap bar"><a class="brand" href="/"><span class="mark" aria-hidden="true">S</span> SpecPilot <span>AI</span></a><span class="local"><i></i> Modelo local · sem API externa</span></div></header>
<main class="wrap" id="principal">
<section class="hero">
  <p class="eyebrow">Desenvolvimento agêntico · IA aplicada</p>
  <h1>Especifique antes de construir.</h1>
  <p>Um laboratório para entender como um modelo de IA encaminha requisitos a ferramentas de revisão, com decisão final humana.</p>
</section>
<section class="steps" aria-label="Etapas do harness">
  <div><strong>01 · Triagem</strong><span>Classificador local</span></div>
  <div><strong>02 · Especialista</strong><span>Checklist pertinente</span></div>
  <div><strong>03 · Validação</strong><span>Regras controladas</span></div>
  <div><strong>04 · Revisão</strong><span>Decisão humana</span></div>
</section>
<div class="workspace">
  <section class="editor"><h2>Requisito a revisar</h2><p class="subtle">Edite o exemplo fictício ou descreva outro requisito.</p>
  <form method="post" action="/revisar">
    <input type="hidden" name="token" value="{TOKEN}">
    <label for="objetivo">Objetivo ou comportamento esperado</label><textarea id="objetivo" name="objetivo" rows="4" minlength="10" maxlength="500" required>{escape(objetivo)}</textarea>
    <label for="criterios">Critérios de aceite</label><textarea id="criterios" name="criterios" rows="6" maxlength="1200" placeholder="Uma condição verificável por linha">{escape(criterios)}</textarea>
    {aviso}
    <button>Executar revisão <span aria-hidden="true">→</span></button>
    <p class="small">Use apenas dados fictícios. O programa não armazena o texto.</p>
  </form></section>
  {retorno}
</div>
<section class="explain"><div><h2>O que está por trás?</h2><p>Um classificador Naive Bayes aprende com frases sintéticas e sugere uma categoria. O harness seleciona apenas funções cadastradas, executa regras e encaminha o resultado para revisão humana. Não utiliza LLM, não executa código recebido nem substitui um analista.</p></div><div><h2>Inspirado no Vibe Coding Sensato</h2><p>Estudo independente a partir do vídeo de Gustavo Guanabara sobre especificações, agentes e validação. <a href="https://www.youtube.com/watch?v=51Ywx_rT9Tc">Assistir à referência</a>.</p></div></section>
<footer><img src="/rm.webp" alt="Rafael Marques — Soluções em TI" width="94" height="94"><div><strong>Rafael Marques</strong><p>Projeto educacional · IA aplicada e automação</p><a href="https://github.com/Rafaelvsmarques/specpilot-ai">Código-fonte</a> · <a href="https://rafaelvsmarques.github.io/">Portfólio</a></div></footer>
</main>
</body></html>"""


class Handler(BaseHTTPRequestHandler):
    def responder(self, texto, status=200, tipo="text/html; charset=utf-8"):
        dados = texto.encode("utf-8") if isinstance(texto, str) else texto
        self.send_response(status)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(dados)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'self'; img-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(dados)

    def do_GET(self):
        if self.path == "/":
            self.responder(pagina())
            return
        recursos = {
            "/styles.css": ("styles.css", "text/css; charset=utf-8"),
            "/favicon.svg": ("favicon.svg", "image/svg+xml"),
            "/rm.webp": ("rm.webp", "image/webp"),
        }
        if self.path not in recursos:
            self.responder("Página não encontrada.", 404, "text/plain; charset=utf-8")
            return
        arquivo, tipo = recursos[self.path]
        self.responder((BASE / "assets" / arquivo).read_bytes(), tipo=tipo)

    def do_POST(self):
        if self.path != "/revisar":
            self.responder("Página não encontrada.", 404)
            return
        try:
            tamanho = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            tamanho = 0
        if not 0 < tamanho <= 16000:
            self.responder("Tamanho inválido.", 400)
            return
        if self.headers.get_content_type() != "application/x-www-form-urlencoded":
            self.responder("Formato inválido.", 415)
            return
        try:
            raw = self.rfile.read(tamanho)
            if len(raw) != tamanho:
                raise ValueError("Incomplete body")
            formulario = raw.decode("utf-8")
            # PT-BR: Rejeita escapes inválidos e bytes não UTF-8 sem substituí-los.
            # EN: Reject malformed escapes and invalid UTF-8 rather than silently replacing bytes.
            if re.search(r"%(?![0-9a-fA-F]{2})", formulario):
                raise ValueError("Malformed percent encoding")
            campos = parse_qs(formulario, keep_blank_values=True, strict_parsing=True,
                              errors="strict", max_num_fields=8)
        except (ValueError, UnicodeError):
            self.responder("Formulário inválido.", 400)
            return
        if campos.get("token") != [TOKEN]:
            self.responder("Formulário expirado. Volte à página inicial.", 403)
            return
        # PT-BR: Cada campo deve ter um único valor para evitar interpretações ambíguas.
        # EN: Require exactly one value per submitted field to prevent ambiguous interpretation.
        if ("objetivo" not in campos or not campos.keys() <= {"token", "objetivo", "criterios"}
                or any(len(valores) != 1 for valores in campos.values())):
            self.responder("Formulário inválido.", 400)
            return
        objetivo = campos["objetivo"][0]
        criterios = campos.get("criterios", [""])[0]
        try:
            resultado = revisar(objetivo, criterios)
        except ValueError as erro:
            self.responder(pagina(objetivo[:500], criterios[:1200], erro=str(erro)), 422)
            return
        self.responder(pagina(objetivo, criterios, resultado=resultado))

    def log_message(self, formato, *args):
        # A consulta pode ser sensível: não registrar corpos de requisições.
        pass


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Inicie o SpecPilot AI localmente.")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        print(f"Abra http://127.0.0.1:{server.server_port} no navegador.")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nServidor encerrado.")
