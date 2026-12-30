<p align="center">
  <img src="assets/ICPFINDER.png" alt="ICPFINDER" width="480">
</p>

# ICPFINDER

**Skill para o OpenAI Codex que ajuda a encontrar, verificar e priorizar potenciais clientes.** A partir do perfil de cliente ideal (ICP), da região e do objetivo comercial, a ICPFINDER pesquisa fontes públicas e organiza os resultados em uma planilha Excel e um relatório em Markdown.

## Por que usar?

Uma lista de nomes ainda deixa três perguntas em aberto. Quem tem o perfil certo? Que evidências sustentam essa escolha? Como iniciar uma conversa relevante?

A ICPFINDER reúne as fontes de cada informação, separa fatos de hipóteses comerciais e sugere um ponto de partida para a abordagem. O histórico local ajuda a identificar duplicatas e respeitar pedidos de não contato.

## Para quem é útil?

| Público | Aplicação |
| --- | --- |
| Marketing e growth | Comparar regiões e identificar segmentos promissores para campanhas. |
| Vendas e pré-vendas (SDR/BDR) | Priorizar contas, conferir canais profissionais e personalizar a prospecção. |
| Agências e consultorias | Preparar pesquisas por cliente, nicho e oferta. |
| Parcerias e marketing de influência | Encontrar criadores, especialistas e organizações com afinidade com a marca. |
| Fundadores e equipes de expansão | Explorar novos mercados e testar hipóteses de público. |

## Como começar

Clone o repositório na pasta de skills do Codex. O processamento local usa Python 3.10 ou superior, Pydantic 2 e openpyxl 3.1.

```sh
git clone https://github.com/poderemita/ICPFINDER.git "$HOME/.codex/skills/icpfinder"
python -m pip install "pydantic>=2.10,<3" "openpyxl>=3.1,<4"
```

Em uma nova conversa no Codex, abra o projeto da campanha e experimente este pedido.

> Use $icpfinder para encontrar 10 estúdios de yoga no Brasil interessados em parcerias. Compare regiões, priorize estúdios com retiros recentes e indique uma evidência pública para cada recomendação.

## O que você recebe

- **Excel com oito abas** para consultar prioridades, canais, personalização, evidências e desempenho por região.
- **Relatório de decisão** com os principais achados, limitações e oportunidades.
- **Google Sheets**, quando solicitado e com acesso ao conector.

As pontuações orientam a triagem. Elas não garantem intenção de compra ou entrega de e-mails. A pesquisa depende das fontes e ferramentas disponíveis. A skill não envia mensagens sem autorização.

[Fluxo da skill](SKILL.md) · [Critérios de qualificação](references/qualificacao.md) · [Operação local](technical/exportacao.md) · [Auditoria](references/auditoria.md)
