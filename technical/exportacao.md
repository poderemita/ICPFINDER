# Operação da campanha 2.0

Use Python 3.10+ com pydantic 2.10+ e openpyxl 3.1 (runtime Python do Codex se disponíveis). Execute da pasta da campanha, substituindo <skill> pela pasta instalada. Leia os esquemas JSON em schemas/ somente para detalhes. A implementação em py/modelos.py é a fonte dos contratos. Dados legados sem prova por campo exigem revalidação. Preserve planilhas anteriores. Não marque como verificado apenas por ter sido exportado em versão antiga.

## Planejar

Crie technical/briefing.json com pais, regiao e nicho. Para pontuar localidades inclua pesos_geo e indicadores. Exemplo ilustrativo com dados fictícios:

    {"pais":"Brasil","regiao":"Nacional","nicho":"Educação","pesos_geo":{"demanda":100},"indicadores":{"Recife":{"data":"2026-01-01","fontes":["https://dados.test"],"notas":{"demanda":70}}}}

Execute python -B "<skill>/technical/py/exportar.py" technical/briefing.json --planejar. Consulte briefing.plano.json. Use termos anteriores relevantes, fontes e amostras para ordenar a busca. O cache indica URLs recentemente consultadas, não atesta que um fato permanece válido. Confira mudanças antes de reutilizar. O script indexa recursivamente prospects.xlsx com aba Prospects e ID. Reconcilie manualmente demais arquivos, listas de exclusão e aliases antes de pesquisar. Resolva históricos ilegíveis antes de declarar ausência de duplicatas.

## Preparar o lote

Salve technical/L.json com nome único alfanumérico, hífen ou sublinhado. Um lote ativo por campanha. Faça a revisão antes de marcar Validado. O exemplo é sintético. Troque fontes, datas e todos os valores pelos observados. Use UTF-8 e strings de até 2000 caracteres sem quebras por campo.

    {
      "versao":"2.0","pais":"Brasil","regiao":"Recife","unidade":"empresa",
      "objetivo":"Parcerias com escolas","nicho":"Educação","meta":1,
      "analise":"Comparação regional, fontes, datas, amostras, limitações e decisão.",
      "requisitos":["oficinas"],"vetos":["encerrada"],"validade":90,
      "exclusoes":[],"correcoes":[],
      "consultas":{"q1":{"consulta":"escolas Recife","regiao":"Recife","fonte":"Associação","minutos":5,"candidatos":1,"rejeicoes":{},"data":"2026-01-01"}},
      "registros":[{
        "ID":"ORG-001","consulta":"q1","NaoContatar":false,"Validado":true,"conflito":false,
        "criterios":{"oficinas":true,"encerrada":false},
        "dados":{"Nome":"Escola Exemplo","Região":"Recife","Nicho":"Educação","Experiência":"Oficinas desde 2020","Website":"https://escola.test"},
        "fontes":[
          {"tipo":"primária","editor":"Escola Exemplo","data":"2026-01-01","url":"https://escola.test/equipe","fatos":{"Nome":"Escola Exemplo","Região":"Recife","Nicho":"Educação","Experiência":"Oficinas desde 2020","Website":"https://escola.test"}},
          {"tipo":"independente","editor":"Associação","data":"2026-01-01","url":"https://associacao.test/perfil","fatos":{"Nome":"Escola Exemplo","Região":"Recife"}}
        ],
        "notas":{"segmento":100,"oferta":75,"necessidade":50,"momento":75,"atividade":100,"geografia":100,"acesso":75},
        "motivo":"Realiza oficinas","hipotese":"Possível demanda por materiais",
        "gancho":"Oficinas iniciadas em 2020","base_gancho":"Experiência","qualidade":[2,2,1,2,2]
      }]
    }

Cada campo de dados precisa de valor idêntico em fatos. Use Nome, Região, Nicho, Experiência e ao menos um canal entre Email, Website, Formulário, Instagram, YouTube, LinkedIn, TikTok, Facebook e Maps. Omitir opcionais incertos. Inclua pares de notas e justificativas em technical/criterios.md. exclusoes recebe IDs, e-mails ou URLs. NaoContatar verdadeiro registra restrição persistente mesmo em revisão. Só use para recusa confirmada. Nunca remova uma restrição automaticamente. correcoes recebe aprendizados curtos aprovados. validade é o máximo de dias desde a consulta, ajustável de 1 a 365.

## Revisar e publicar

1. Execute python -B "<skill>/technical/py/exportar.py" technical/L.json. A saída é o identificador de revisão. Confira L.auditoria.json e registre pendências em technical/pendencias.md. Corrija o JSON e repita se necessário. O identificador vincula o lote à revisão, sem autenticar a veracidade dos fatos.
2. Após a auditoria execute python -B "<skill>/technical/py/exportar.py" technical/L.json --publicar HASH usando o último identificador. Não é necessário pedir ao usuário que execute esses comandos. O script grava e reabre o XLSX em pasta temporária. Somente após conferência publica output/L com prospects.xlsx, decisao.md e controle.json. As abas derivadas são retratos do lote. A aba Prospects é a base principal.
3. Em interrupção rode novamente o mesmo comando. Checkpoints SQLite a cada 50 registros. Alterar entrada, histórico, exclusões ou dia invalida a revisão. Não edite o banco manualmente nem execute dois escritores simultâneos. Se a pasta já foi publicada, confira o manifesto antes de qualquer nova tentativa. Não sobreponha lotes. O estado fica em technical/database/icpfinder.sqlite3. Não divulgue banco, conteúdo bruto ou registros técnicos.
