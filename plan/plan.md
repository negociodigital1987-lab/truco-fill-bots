# Filler de Truco para o TrucoOnline

## O que é
Um sistema para preencher mesas de TrucoOnline com jogadores automatizados que jogam partidas de Truco Paulista e Mineiro.
O usuário entra com login Google, joga uma mão contra os fillers e pode escolher mesa grátis ou mesa paga com dinheiro real.

## Para quem é
Para jogadores do trucoonline.app.br que querem encontrar uma mesa rapidamente, praticar contra adversários disponíveis e participar de partidas pagas quando elegíveis.

## Funcionalidades e experiência principais
- Seleção entre Truco Paulista e Truco Mineiro, com regras claramente apresentadas antes da partida.
- Entrada em mesa grátis ou mesa paga, com valores, taxa, prêmio potencial e condições visíveis antes da confirmação.
- Filler com perfis distintos de risco, tempo de resposta variável, decisões coerentes, reações ao aumento do truco e mensagens contextuais.
- Cartões de mesa povoados com jogadores reais e fillers juntos, mostrando uma ocupação convincente por faixa de valor.
- Mesas configuradas para R$0,25, R$1, R$2, R$5, R$10, R$25, R$50, R$100, R$200 e R$500.000, com limites próprios de fillers.
- Distribuição automática que prioriza mesas com poucos jogadores, respeita os limites configurados e varia a ocupação ao longo do dia.
- Partida jogável pelo usuário: cartas, rodada, pontuação, pedidos de truco, aceitação, recusa, corrida e encerramento da mão.
- Comunicação dos fillers por mensagens pré-definidas e moderadas, sem fingir que são pessoas reais; a presença de jogadores automatizados deve ser identificada.
- Login Google integrado ao acesso já existente do site, preservando a conta e o saldo do jogador.
- Pagamentos confirmados antes de liberar a participação em mesas pagas, histórico de entradas e resultado da partida.
- Proteções para mesas pagas: confirmação de idade e jurisdição, limites, cancelamento, reembolso, prevenção contra abuso e avisos de responsabilidade conforme as regras aplicáveis.

## Fase 1: o que será construído agora
- Adicionar o motor de fillers às mesas existentes do TrucoOnline, incluindo perfis de comportamento, pausas, conversas e decisões de jogo.
- Fazer os fillers ocuparem lugares reais nas mesas grátis e pagas, aparecerem nos cartões junto com usuários reais e entrarem na partida quando o usuário selecionar uma mesa.
- Criar o balanceamento automático por valor de mesa, com prioridade para mesas pouco povoadas, limites por faixa e variação controlada durante o dia.
- Disponibilizar a experiência completa de uma mão jogável pelo usuário nos modos Paulista e Mineiro.
- Conectar a entrada em mesas grátis e a carteira/fluxo de pagamento para mesas pagas, usando Stripe como provedor inicial e confirmação por webhook antes de creditar valores.
- Integrar o login Google ao fluxo de entrada e associar partida, saldo, entrada e resultado à conta do usuário.
- Incluir telas de confirmação, regras, saldo, resultado, histórico básico e mensagens claras quando uma mesa paga não puder ser iniciada.
- Manter a simulação transparente: fillers serão identificados como automatizados, mesmo que tenham comportamento natural.