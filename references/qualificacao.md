# Identidade, evidência e decisão

Defina a unidade, critérios obrigatórios, vetos e desejáveis ligados à oferta. Cada requisito deve ter uma prova observável. Documente em technical/criterios.md a rubrica antes da amostra e o motivo de cada nota por ID. Sem evidência essencial marque conflito e mantenha em revisão. Desconhecido não equivale a ausente.

## Identidade

1. Compare grafias, nomes profissionais, marcas, endereços, cidade, domínios, contas e links recíprocos. Não una homônimos por nome isolado. Mapeie empresa → filial → profissional → canais em technical/identidades.json quando houver relações. Use IDs persistentes únicos (ORG-, LOC-, PER-, CHN- seguidos de UUID), preservando IDs importados. Não use número de linha.
2. Abra ao menos uma fonte primária e uma independente sobre a mesma identidade. Confirme autoria real. Perfis do titular, subdomínios, republicações e textos derivados da mesma assessoria não são confirmação independente. Diretórios sem procedência só auxiliam na descoberta. A comparação de domínio e editor do script é heurística, inclusive em sufixos nacionais ou plataformas compartilhadas.
3. Para cada fato registre URL final, editor, data de consulta e valor normalizado. Confirme nome, localização, vínculo do titular e cada canal. Confira se o e-mail foi publicado para contato profissional, sem adivinhar padrões ou alegar entregabilidade. Verifique formulários sem enviar. Prefira URL canônica de perfil a vídeo, publicação ou redirecionamento. Não converta IDs sensíveis a maiúsculas. Para Maps use o URL público expandido de lugar.
4. Compare histórico de recusas, nomes similares e domínios compartilhados. O script separa colisões. Só use filial_distinta para filial comprovada por endereço, responsável ou vínculo distinto, com justificativa escrita. Para excluir, informe IDs e todos os canais conhecidos. Em dúvida suspenda o registro. Para correções mantenha ID anterior, campo, antes/depois, data e fontes em technical/alteracoes.md e atualize cópia consolidada separada sem contar como novo.

## Rubrica

Aplique 0, 25, 50, 75 ou 100 para evidência de adequação ausente, fraca, parcial, forte ou direta. Use notas intermediárias só com justificativa. A falta de dado opcional não prova necessidade comercial. Atribua notas de segmento, oferta, necessidade, momento, atividade, geografia e acesso. Pesos padrão 20/20/20/10/10/10/10, ajustáveis antes do lote, soma 100. Critérios eliminatórios e restrições prevalecem.

- Fit é a média ponderada. Oportunidade é a média simples da evidência de necessidade e do momento.
- Identidade recebe índice 80 com nome corroborado e 100 se a região também for corroborada. Contato recebe 75 para canais primários e 100 se pelo menos um deles tiver confirmação independente. São indicadores de cobertura documental, não probabilidades ou garantias de entrega.
- Classe A exige Fit ≥80, oportunidade ≥60, identidade 100 e gancho ≥8. B exige Fit ≥60 fora de A. C reúne os demais elegíveis.

## Personalização

Registre experiência declarada separadamente de atividade observada desde a primeira evidência. Evite extrapolar anos de carreira. Acrescente campos factuais relevantes como Especialidade, Projeto, Evento, Produtos, Cargo e Comunidade. Cada extra precisa de fonte. Restrinja-se à atuação profissional.

Separe fato, motivo da classificação, hipótese de necessidade e gancho. Baseie o gancho em um campo real específico (base_gancho). Pontue de 0 a 2 cada dimensão, nesta ordem — especificidade, verificabilidade, atualidade, relevância e naturalidade. Revise o texto se algum aspecto valer zero. Não afirme que uma loja inexiste só porque não foi localizada. Não apresente inferências como falas do profissional.
