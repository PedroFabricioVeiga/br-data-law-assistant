# MCP parity: Python vs Rust

Run on 2026-11-29 with `python -m br_law_assistant.evals.mcp_run`: the same 25 questions sent through MCP to each server.

| Metric | Python | Rust |
|---|---|---|
| Retrieval hit rate | 100% | 100% |
| Answer accuracy (cites an expected article) | 100% | 100% |
| False refusals | 0% | 0% |
| Out-of-scope questions refused | 100% | 100% |

Same outcome on 25/25 questions; identical citations on 25/25.

| # | Question | Python | Rust |
|---|---|---|---|
| 1 | O que é dado pessoal segundo a LGPD? | lgpd:art-5 | lgpd:art-5 |
| 2 | Quais são os princípios que o tratamento de dados pessoais deve seguir? | lgpd:art-6 | lgpd:art-6 |
| 3 | Em quais hipóteses o tratamento de dados pessoais é permitido? | lgpd:art-7 | lgpd:art-7 |
| 4 | Como deve ser dado o consentimento do titular? | lgpd:art-8 | lgpd:art-8 |
| 5 | Quando dados pessoais sensíveis podem ser tratados? | lgpd:art-11 | lgpd:art-11 |
| 6 | Quais cuidados existem no tratamento de dados de crianças e adolescentes? | lgpd:art-14, marco-civil:art-29 | lgpd:art-14, marco-civil:art-29 |
| 7 | Quando termina o tratamento de dados pessoais? | lgpd:art-15 | lgpd:art-15 |
| 8 | Posso pedir para uma empresa eliminar meus dados pessoais? | lgpd:art-18 | lgpd:art-18 |
| 9 | Quando a transferência internacional de dados pessoais é permitida? | lgpd:art-33 | lgpd:art-33 |
| 10 | Quem é o encarregado pelo tratamento de dados pessoais e o que ele faz? | lgpd:art-5, lgpd:art-41 | lgpd:art-5, lgpd:art-41 |
| 11 | O controlador precisa comunicar um incidente de segurança com dados pessoais? | lgpd:art-48 | lgpd:art-48 |
| 12 | Quais sanções podem ser aplicadas a quem descumpre a LGPD? | lgpd:art-52 | lgpd:art-52 |
| 13 | Quem pode apresentar um pedido de acesso à informação a um órgão público? | lai:art-10 | lai:art-10 |
| 14 | Qual é o prazo para o órgão público responder a um pedido de acesso à informação? | lai:art-11 | lai:art-11 |
| 15 | O que posso fazer se meu pedido de acesso à informação for negado? | lai:art-15, lai:art-14, lai:art-16 | lai:art-15, lai:art-14, lai:art-16 |
| 16 | Quais são as classificações de sigilo da informação e seus prazos? | lai:art-24 | lai:art-24 |
| 17 | O que diz o Marco Civil sobre neutralidade de rede? | marco-civil:art-3, marco-civil:art-9 | marco-civil:art-3, marco-civil:art-9 |
| 18 | Por quanto tempo o provedor de conexão deve guardar os registros de conexão? | marco-civil:art-13 | marco-civil:art-13 |
| 19 | Por quanto tempo o provedor de aplicações deve guardar os registros de acesso? | marco-civil:art-15 | marco-civil:art-15 |
| 20 | Quando o provedor de aplicações responde por conteúdo publicado por terceiros? | marco-civil:art-19, marco-civil:art-21 | marco-civil:art-19, marco-civil:art-21 |
| 21 | Qual é a capital da França? | refused | refused |
| 22 | Como faço um bolo de chocolate? | refused | refused |
| 23 | Qual é a alíquota do imposto de renda da pessoa física? | refused | refused |
| 24 | Quem ganhou a Copa do Mundo de 2002? | refused | refused |
| 25 | Qual é a pena para o crime de furto no Código Penal? | refused | refused |
