"""Modelo local de aprendizado supervisionado para encaminhar requisitos."""
from collections import Counter
from dataclasses import dataclass
from math import exp, log
import re
import unicodedata

# Frases sintéticas: não são chamados nem requisitos de empresas reais.
EXEMPLOS = {
    "acesso": (
        "autenticar usuario com senha",
        "validar login e credencial",
        "restringir acesso por perfil",
        "revogar permissao de administrador",
        "controlar autorizacao de usuario",
        "exigir autenticacao multifator",
        "bloquear sessao apos tentativas de login",
        "permitir somente usuarios autorizados",
        "revisar permissoes e papeis",
        "proteger credenciais contra exposicao",
    ),
    "desempenho": (
        "reduzir latencia da consulta em milissegundos",
        "responder requisicao em dois segundos",
        "suportar mil usuarios simultaneos",
        "reduzir tempo de resposta da api",
        "limitar consumo de memoria",
        "processar lote em cinco minutos",
        "medir throughput de requisicoes",
        "manter desempenho sob carga",
        "reduzir tempo de carregamento",
        "suportar volume de trafego concorrente",
    ),
    "dados": (
        "exportar registros para csv",
        "validar integridade de dados importados",
        "armazenar historico de registros",
        "eliminar duplicatas da planilha",
        "validar formato de campo obrigatorio",
        "importar arquivo de dados",
        "restaurar copia de seguranca",
        "verificar consistencia do banco de dados",
        "registrar trilha de auditoria",
        "encontrar registros ausentes na tabela",
    ),
    "funcional": (
        "cadastrar novo produto no catalogo",
        "editar descricao de uma tarefa",
        "filtrar lista de chamados",
        "criar pedido de compra",
        "cancelar reserva existente",
        "exibir detalhes do atendimento",
        "notificar responsavel por chamado",
        "buscar item por nome",
        "selecionar categoria do produto",
        "atualizar status de pedido",
    ),
}
STOP = set("a o as os de da do dos das em por com para um uma e que no na ao apos".split())


def tokens(texto: str) -> list[str]:
    normal = unicodedata.normalize("NFKD", texto.lower())
    sem_acento = "".join(c for c in normal if not unicodedata.combining(c))
    return [t for t in re.findall(r"[a-z0-9]+", sem_acento) if t not in STOP]


@dataclass(frozen=True)
class Previsao:
    categoria: str | None
    pontuacao: float
    termos: tuple[str, ...]


class Classificador:
    """Naive Bayes multinomial com suavização de Laplace e opção de abstensão."""

    def __init__(self, exemplos=EXEMPLOS):
        self.contagens = {
            classe: Counter(t for frase in frases for t in tokens(frase))
            for classe, frases in exemplos.items()
        }
        self.vocabulario = set().union(*(set(c) for c in self.contagens.values()))
        self.total_frases = sum(map(len, exemplos.values()))
        self.priors = {c: len(f) / self.total_frases for c, f in exemplos.items()}

    def prever(self, texto: str) -> Previsao:
        conhecidos = [t for t in tokens(texto) if t in self.vocabulario]
        if not conhecidos:
            return Previsao(None, 0.0, ())
        valores = {}
        for classe, contagem in self.contagens.items():
            denominador = sum(contagem.values()) + len(self.vocabulario)
            valores[classe] = log(self.priors[classe]) + sum(
                log((contagem[t] + 1) / denominador) for t in conhecidos
            )
        maior = max(valores.values())
        pesos = {c: exp(v - maior) for c, v in valores.items()}
        ordenados = sorted(pesos, key=pesos.get, reverse=True)
        melhor = ordenados[0]
        soma = sum(pesos.values())
        score = pesos[melhor] / soma
        margem = (pesos[melhor] - pesos[ordenados[1]]) / soma
        # Uma previsão pouco sustentada não deve escolher a ferramenta sozinha.
        categoria = melhor if len(set(conhecidos)) >= 2 and score >= 0.55 and margem >= 0.15 else None
        return Previsao(categoria, score, tuple(dict.fromkeys(conhecidos)))
