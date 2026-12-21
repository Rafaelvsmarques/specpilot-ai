"""A execução é limitada a ferramentas de revisão cadastradas."""
from dataclasses import dataclass
import re
from modelo import Classificador

CATEGORIAS = {
    "acesso": "Acesso e autenticação",
    "desempenho": "Desempenho",
    "dados": "Dados e integridade",
    "funcional": "Comportamento funcional",
}
CHECKLISTS = {
    "acesso": (
        "Qual papel e permissão são esperados?",
        "O que ocorre com credenciais inválidas ou sem autorização?",
        "O teste verifica que um usuário não autorizado é bloqueado?",
    ),
    "desempenho": (
        "Qual é o limite mensurável de latência, volume ou consumo?",
        "Em qual ambiente e sob qual carga o resultado será medido?",
        "O que acontece quando o limite é ultrapassado?",
    ),
    "dados": (
        "Qual formato, origem e regra de integridade dos dados?",
        "Como tratar erros, registros repetidos ou dados ausentes?",
        "Como validar a saída sem expor informações confidenciais?",
    ),
    "funcional": (
        "Qual ator realiza qual ação e com qual resultado esperado?",
        "Qual cenário alternativo ou falha deve ser contemplado?",
        "O critério descreve uma saída observável?",
    ),
}
GERAL = (
    "Identifique o ator, a ação e o resultado esperado.",
    "Defina uma entrada, uma saída e pelo menos um cenário de erro.",
    "Revise a categoria manualmente antes de escolher testes específicos.",
)
VAGOS = re.compile(r"\b(rápid[oa]|melhor|adequad[oa]|fácil|eficiente|otimizad[oa]|segur[oa])\b", re.I)
MODELO = Classificador()


@dataclass(frozen=True)
class Revisao:
    categoria: str | None
    pontuacao: float
    termos: tuple[str, ...]
    alertas: tuple[str, ...]
    perguntas: tuple[str, ...]
    passos: tuple[str, ...]


def revisar(objetivo: str, criterios: str) -> Revisao:
    if not isinstance(objetivo, str) or not isinstance(criterios, str):
        raise ValueError("Informe o requisito e os critérios como texto.")
    objetivo, criterios = objetivo.strip(), criterios.strip()
    if not 10 <= len(objetivo) <= 500:
        raise ValueError("O requisito deve ter de 10 a 500 caracteres.")
    if len(criterios) > 1200:
        raise ValueError("Os critérios devem ter até 1.200 caracteres.")
    previsao = MODELO.prever(objetivo)
    alertas = []
    linhas = [l.strip() for l in criterios.splitlines() if l.strip()]
    if not linhas:
        alertas.append("Ainda não há critérios de aceite. Defina pelo menos um resultado verificável.")
    if len(linhas) == 1:
        alertas.append("Há apenas um critério; considere um cenário de falha ou alternativa.")
    termos_vagos = list(dict.fromkeys(VAGOS.findall(objetivo + " " + criterios)))
    if termos_vagos:
        alertas.append("Termos subjetivos encontrados: " + ", ".join(termos_vagos) + ". Troque por condições observáveis.")
    if criterios and not re.search(r"\d|\b(quando|então|retorna|exibe|rejeita|bloqueia|nega|gera|valida)\b", criterios, re.I):
        alertas.append("Não foi identificado um resultado observável explícito. Descreva o comportamento esperado.")
    if previsao.categoria == "desempenho" and not re.search(r"\d", criterios):
        alertas.append("Desempenho sem limite numérico nos critérios; especifique uma medida.")
    if previsao.categoria is None:
        alertas.append("O classificador não tem evidência suficiente para escolher uma categoria.")
    if not alertas:
        alertas.append("Nenhum alerta das regras simples. Isso não significa que o requisito esteja completo.")
    return Revisao(
        previsao.categoria, previsao.pontuacao, previsao.termos, tuple(alertas),
        CHECKLISTS.get(previsao.categoria, GERAL),
        ("Triagem: classificação local", "Especialista: checklist selecionado", "Validação: regras objetivas", "Decisão: revisão humana obrigatória"),
    )
