# SpecPilot AI

[Executar](#executar-no-computador) · [Arquitetura](#como-funciona) · [Testes](#testes) · [English](#english)

Um laboratório de revisão de requisitos com IA aplicada e desenvolvimento agêntico, inspirado no [vídeo de Gustavo Guanabara — Por que o Vibe Coding comum FALHA](https://www.youtube.com/watch?v=51Ywx_rT9Tc).

O objetivo é experimentar uma ideia apresentada no vídeo: especificar o problema com clareza antes de implementar e combinar um modelo com ferramentas controladas. A extensão original deste projeto é um harness pequeno, em Python, para revisar requisitos técnicos.

## Como funciona

1. O usuário descreve um requisito e seus critérios de aceite.
2. Um classificador Naive Bayes multinomial, treinado em 40 frases sintéticas, sugere uma categoria (acesso, desempenho, dados ou funcional).
3. O harness escolhe apenas um checklist predefinido. Se não houver evidência suficiente, usa um checklist geral.
4. Regras determinísticas apontam problemas básicos: ausência de critérios, linguagem subjetiva, resultado não observável e desempenho sem medidas.
5. Uma pessoa revisa a sugestão. O sistema não aprova requisitos.

```mermaid
flowchart LR
  R[Requisito e aceite] --> C[Naive Bayes]
  C --> T[Checklist específico ou geral]
  T --> V[Regras determinísticas]
  V --> H[Revisão humana]
```

O classificador é aprendizado de máquina supervisionado, não um LLM. O número exibido é uma pontuação relativa do modelo, não confiança calibrada; os exemplos e testes são de estudo, não um conjunto de avaliação representativo. O harness não é um sistema de agentes autônomos generalistas. Não há chamadas externas, execução de comandos recebidos, contas de usuários ou armazenamento de requisitos.

## Executar no computador

Requisitos: Python 3.10 ou mais recente. A aplicação usa somente a biblioteca padrão.

```bash
python app.py
```

Abra http://127.0.0.1:8000 no navegador. Para sair, pressione Ctrl+C no terminal. Caso a porta esteja em uso:

```bash
python app.py --port 8080
```

A interface é local; não há backend publicado no GitHub Pages. Use apenas textos fictícios.

## Experimente

- Acesso: "Restringir o acesso ao painel por perfil de usuário."
- Desempenho: "Reduzir tempo de resposta da API", sem limite numérico no aceite.
- Abstensão: "Observar nebulosas e estrelas", fora do vocabulário do treino.

O resultado oferece perguntas para melhorar a especificação, sem afirmar que ela está correta.

## Testes

```bash
python -m unittest discover -s tests -p 'test_*.py' -v
```

O teste de navegação opcional usa Playwright:

```bash
python -m pip install playwright==1.62.0
python -m playwright install chromium
python -m tests.browser_smoke
```

## Estrutura

- `modelo.py` — treinamento e previsão com Naive Bayes.
- `harness.py` — roteamento entre ferramentas e limites de revisão.
- `app.py` — interface local, validação e HTTP.
- `assets/` — estilo, favicon e identidade visual.
- `tests/` — classificação, regras, HTTP e navegador.

## Referências

- [Curso em Vídeo: Vibe Coding Sensato](https://www.youtube.com/watch?v=51Ywx_rT9Tc).
- [Urdume — projeto de referência](https://github.com/vibecodersensato/site-urdume). A metodologia foi aplicada com Codex; não há dependência nem instalação do scaffold.
- [Python: collections.Counter](https://docs.python.org/3/library/collections.html#collections.Counter).

Projeto educacional desenvolvido com assistência de IA, no contexto dos estudos de Rafael Marques. A marca RM é de uso autorizado neste projeto e não integra a licença de reutilização do código.

## English

Local educational AI requirement-review harness. A small supervised Naive Bayes classifier routes to constrained checklist tools; deterministic checks flag common gaps and humans remain responsible for acceptance. No LLM, external API, or production-grade claim.

Run `python app.py` from the repository with Python 3.10+. Open `http://127.0.0.1:8000`. Run the [automated tests](#testes) to reproduce the checks; use fictional requirements only.

[Portfólio](https://rafaelvsmarques.github.io/) · [LinkedIn](https://www.linkedin.com/in/rafaelvsmarques33/)
