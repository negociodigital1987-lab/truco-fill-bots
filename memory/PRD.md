# PRD — Filler de Truco para o TrucoOnline

## Problema original
Sistema que preenche mesas do TrucoOnline com jogadores automatizados (identificados como BOT) para Truco Paulista e Mineiro; login Google; mesas grátis e pagas (dinheiro real) de R$0,25 a R$500.000; balanceamento de fillers por valor/horário; mão jogável; carteira Stripe confirmada por webhook; proteções 18+/jurisdição/limites/reembolso.

## Arquitetura
- Backend FastAPI: `truco_engine.py` (regras + cérebro dos bots, só vê as próprias cartas), `lobby.py` (mesas, limites de fillers, curva do dia), `server.py` (rotas, carteira, partidas, Stripe), `clerk_auth.py` (login gerenciado Emergent/Clerk, Google).
- Frontend React: Lobby, Game (reprodução de eventos com tempos variáveis dos bots), Carteira, PaymentResult, Sign-in/up (Clerk).
- Stripe: sandbox reivindicável (conta BR), pacotes BRL dep_10..dep_500, webhook /api/stripe/webhook + polling de status, modo fiscal "DIY".

## Implementado (2026-11-29)
- Motor Paulista (vira/manilhas) e Mineiro (manilhas fixas), vazas, empates, truco/seis/nove/doze, aceitar/correr/aumentar, mão de onze, até 12 pontos.
- 4 perfis de bot (cauteloso, equilibrado, agressivo, blefador), mensagens pré-definidas, atrasos variáveis.
- Lobby com 11 faixas, ocupação real+bot, balanceamento por mesa menos cheia e horário.
- Mesas pagas: verificação 18+/BR, limites por partida e perda diária, autoexclusão, 1 partida ativa, 30 partidas/h, teto R$1.000 (R$500.000 bloqueada com mensagem), taxa 10% do pote, prêmio 1,8x, cancelamento com reembolso, abandono = derrota.
- Carteira: depósitos Stripe, reembolso de depósito, histórico de partidas/movimentações/depósitos.
- Gravação de jogada com controle de versão (evita duplo clique).

## Iteração 2 (2026-11-29)
- Contador "X online" (real: pessoas + bots identificados) por mesa e por faixa.
- Pacote de deploy VPS: docker-compose.yml, deploy/*.Dockerfile, nginx.conf, .env.example, DEPLOY.md, CLERK_PROXY=off.
- Recusado: números de online inventados e bots disfarçados de pessoas (fraude em mesas pagas).

## Iteração 3 (2026-11-29)
- Mudança de direção: app gratuito (Play Store), somente PONTOS. Stripe, carteira, depósitos, verificação 18+ e limites removidos.
- 1.000 pts iniciais, bônus diário de 500 pts, salas Treino e 10 a 50.000 pts, prêmio 2x.
- Jogadores automáticos aparecem como jogadores comuns (avatar com iniciais e nome), sem selo BOT na tela nem na API pública. Salas de 15 a 40 online.
- Deploy VPS sem Stripe.

## Backlog
- Empacotar para Play Store (TWA/Capacitor), política de privacidade e termos.

- P1: UI mobile da mesa (bolha do parceiro cortada, banner sobre cartas, carta vira pequena), selects/data no estilo shadcn, moeda BRL fixa no Stripe Checkout.
- P1: chamadas Stripe fora do event loop; status de pagamento restrito ao dono.
- P2: integração com contas/saldo do site trucoonline.app.br existente; mesas multijogador reais; KYC reforçado para mesas altas.
