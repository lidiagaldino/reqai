# Material de avaliação cega

`packet.json` reúne respostas concluídas, contexto sintético e referência B02. Não inclui estratégia, ID da execução ou latência. `pairs.jsonl` liga as respostas dos cinco pares completos por IDs cegos; a posição esquerda/direita foi embaralhada de forma determinística.

Cada avaliador deve trabalhar apenas em seu próprio `forms/reviewer-*.jsonl` e `forms/reviewer-*-pairs.jsonl`. Os campos começam vazios e `review_status` permanece `pending`; não há avaliação ou métrica preenchida. Para as avaliações individuais, registre matches um-a-um, itens não pareados, cobertura de regras, sustentação de critérios e contagens de afirmações factuais. Para os pares, compare os quatro blocos e registre justificativas. Use referências pseudônimas, sem nomes ou e-mails.

O arquivo de correspondência interna fica fora deste diretório em `research/evaluation/internal/` e não deve ser entregue aos avaliadores antes do encerramento da revisão cega.
