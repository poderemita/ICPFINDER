# Descoberta e regiões

## Planejamento adaptativo

Use o plano local para obter sementes, histórico e cache. Compare somente termos de mesma finalidade, período, idioma e unidade. Comece por variantes locais e sinônimos da profissão ou serviço. Se a região for fixa, não amplie sem autorização. Em cobertura nacional distribua amostras por sub-regiões e declare lacunas. Para enriquecimento, priorize as URLs e IDs conhecidos.

Se a ancoragem regional for escolhida, procure fontes datadas de concentração do segmento, demanda, infraestrutura e eventos. Em educação use instituições e público atendido, em fitness academias e campeonatos, em B2B associações e empresas. Escolha indicadores pertinentes, cite origem, ano, valor, denominador, cobertura e limitações em technical/geografia.md. Normalize a mesma unidade entre áreas. Por exemplo, compare estabelecimentos por 100 mil habitantes e converta para escala de 0 a 100 por mínimo e máximo entre localidades. Inverta indicadores negativos. Remova constantes e redistribua pesos explicitamente. Informação ausente nunca vale zero. Sem comparabilidade use comparação qualitativa. Os pesos iniciais podem ser concentração 40, demanda 35 e infraestrutura 25. Justifique adaptações. Preencha indicadores no briefing para o cálculo local.

Teste regiões promissoras e uma área de controle com volume e consultas equivalentes. Compare elegíveis únicos por candidato e por hora. Com poucas observações, mantenha diversidade e indique incerteza. Distribua a próxima busca entre termos eficazes e alternativas pouco testadas. A taxa de aprovação de uma amostra não estima intenção de compra. Explique no relatório o que mudou entre hipótese e achados.

## Consultas

- Google Search e operadores públicos — site:instagram.com "nicho" "cidade" -inurl:reel -inurl:stories
- YouTube — site:youtube.com/@ "especialidade" "região"
- Site oficial — "nome" "cidade" ("contato" OR "parcerias") -site:instagram.com
- Google Maps — categoria por bairro, endereço, atividade recente e site. Diferencie sede, unidade e área de atendimento.
- Explore associações, conferências, entrevistas, mídia e diretórios profissionais para corroboração.

Combine fontes disponíveis. Se uma página bloquear acesso, recorra a outra fonte pública legítima. Respeite limites e controle de acesso. Não declare uso de Google ou Maps quando só houver busca web genérica. Uma página indisponível não prova inatividade.

## Controle de esforço

Registre em technical/consultas.csv um ID por consulta, termo, região, origem, data, duração observada, candidatos e motivos de descarte prévio. Use escritor CSV com escape de fórmulas. Atribua cada candidato à primeira consulta que o descobriu. Registre redescobertas separadamente, sem inflar denominadores. Salve o JSON de trabalho incrementalmente. Em technical/progresso.json registre o último cursor, próxima ação e estado por ID (descoberto, identificado, enriquecido, verificado ou pendente). Não grave cookies nem tokens de sessão.

Filtre vetos antes do enriquecimento. Pare na meta de novos aprovados ou após duas rodadas diversificadas sem avanço. Diferencie saturação de indisponibilidade técnica. Em falhas transitórias tente novamente uma vez após a espera indicada pela fonte. Depois mude de fonte, registre lacuna e siga com o restante. Não preencha déficit com candidatos inferiores.
