"""Testes da classificação, regras do harness e interface HTTP."""
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from app import Handler, TOKEN, pagina
from harness import revisar, CHECKLISTS
from modelo import Classificador, tokens


class TestModelo(unittest.TestCase):
    def setUp(self):
        self.modelo = Classificador()

    def test_normalizacao(self):
        self.assertEqual(tokens("Acesso à API"), ["acesso", "api"])

    def test_classes_em_frases_novas(self):
        casos = [
            ("Negar login a usuarios sem permissao", "acesso"),
            ("Medir latencia da API sob carga concorrente", "desempenho"),
            ("Importar registros e validar duplicatas da tabela", "dados"),
            ("Cadastrar item no catalogo de produto", "funcional"),
        ]
        for texto, categoria in casos:
            with self.subTest(texto=texto):
                self.assertEqual(self.modelo.prever(texto).categoria, categoria)

    def test_abster_sem_termos(self):
        self.assertIsNone(self.modelo.prever("Nebulosa roxa galactica").categoria)

    def test_abster_com_um_termo(self):
        self.assertIsNone(self.modelo.prever("login").categoria)

    def test_previsao_deterministica(self):
        texto = "restringir acesso perfil"
        previsao = self.modelo.prever(texto)
        self.assertEqual(previsao.categoria, "acesso")
        self.assertEqual(previsao.termos, ("restringir", "acesso", "perfil"))
        self.assertEqual(previsao, Classificador().prever(texto))

    def test_pontuacao_limitada(self):
        self.assertTrue(0 < self.modelo.prever("validar formato de dados").pontuacao <= 1)


class TestHarness(unittest.TestCase):
    def test_seleciona_ferramenta(self):
        r = revisar("Reduzir tempo de resposta da API", "")
        self.assertEqual(r.perguntas, CHECKLISTS["desempenho"])
        self.assertTrue(any("numérico" in a for a in r.alertas))

    def test_tem_limites_de_entrada(self):
        for objetivo, criterios in [("", ""), ("a" * 501, ""), ("Validar dados", "x" * 1201)]:
            with self.subTest(objetivo=objetivo[:10]):
                with self.assertRaises(ValueError):
                    revisar(objetivo, criterios)

    def test_requisito_vago(self):
        r = revisar("O sistema deve ser rápido e eficiente", "Funciona")
        self.assertTrue(any("subjetivos" in a for a in r.alertas))

    def test_criterio_ausente(self):
        self.assertTrue(any("não há critérios" in a for a in revisar("Cadastrar novo produto", "").alertas))

    def test_categorias_desconhecidas_sao_encaminhadas(self):
        r = revisar("A nebulosa é roxa", "Um teste")
        self.assertIsNone(r.categoria)
        self.assertIn("revisão humana", r.passos[-1].lower())

    def test_html_e_textos_nao_viram_codigo(self):
        self.assertIn("&lt;script&gt;", pagina("<script>alert(1)</script>", ""))
        self.assertNotIn("<script>alert(1)</script>", pagina("<script>alert(1)</script>", ""))


class TestHTTP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.worker = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.worker.start()
        cls.url = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def post(self, objetivo, criterios, token=TOKEN):
        request = Request(self.url + "/revisar", data=urlencode({
            "objetivo": objetivo, "criterios": criterios, "token": token,
        }).encode())
        return urlopen(request, timeout=5)

    def test_pagina_e_recursos(self):
        with urlopen(self.url, timeout=5) as r:
            self.assertIn("SpecPilot AI", r.read().decode())
            self.assertIn("no-store", r.headers["Cache-Control"])
            self.assertIn("frame-ancestors 'none'", r.headers["Content-Security-Policy"])
        for path, tipo in [("/styles.css", "text/css"), ("/rm.webp", "image/webp"), ("/favicon.svg", "image/svg+xml")]:
            with urlopen(self.url + path, timeout=5) as r:
                self.assertTrue(r.headers["Content-Type"].startswith(tipo))

    def test_revisao_http(self):
        with self.post("Reduzir tempo de resposta da API", "Quando sob carga, retorna em 200 ms.") as r:
            texto = r.read().decode()
            self.assertIn("Desempenho", texto)
            self.assertIn("Revisão humana", texto)

    def test_rejeita_token_incorreto(self):
        with self.assertRaises(HTTPError) as ctx:
            self.post("Cadastrar novo produto", "", token="incorreto")
        self.assertEqual(ctx.exception.code, 403)

    def test_formulario_ambiguo_rejeitado(self):
        valido = [("token", TOKEN), ("objetivo", "Cadastrar novo produto"), ("criterios", "")]
        for campo in [("objetivo", "outro requisito"), ("criterios", "outro critério"), ("extra", "x")]:
            with self.subTest(campo=campo[0]):
                request = Request(self.url + "/revisar", data=urlencode(valido + [campo]).encode())
                with self.assertRaises(HTTPError) as ctx:
                    urlopen(request, timeout=5)
                self.assertEqual(ctx.exception.code, 400)

    def test_codificacao_invalida_rejeitada(self):
        base = urlencode({"token": TOKEN, "objetivo": "Cadastrar novo produto"})
        for criterio in ("%FF", "%", "%GG"):
            with self.subTest(criterio=criterio):
                request = Request(self.url + "/revisar", data=(base + "&criterios=" + criterio).encode())
                with self.assertRaises(HTTPError) as ctx:
                    urlopen(request, timeout=5)
                self.assertEqual(ctx.exception.code, 400)

    def test_422_entrada_invalida(self):
        with self.assertRaises(HTTPError) as ctx:
            self.post("abc", "")
        self.assertEqual(ctx.exception.code, 422)

    def test_caminhos_fora_da_lista(self):
        with self.assertRaises(HTTPError) as ctx:
            urlopen(self.url + "/modelo.py", timeout=5)
        self.assertEqual(ctx.exception.code, 404)


if __name__ == "__main__":
    unittest.main()
