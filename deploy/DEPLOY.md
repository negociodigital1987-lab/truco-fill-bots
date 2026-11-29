# Deploy na sua VPS (Docker)

Requisitos: VPS Ubuntu 22.04+ com 2 GB de RAM, domínio apontando para o IP da VPS.

## 1. Instalar Docker
```bash
curl -fsSL https://get.docker.com | sh
```

## 2. Enviar o código
Baixe o código (botão "Download" ou GitHub) e copie para a VPS, por exemplo em `/opt/truco`.

## 3. Configurar chaves
```bash
cd /opt/truco
cp deploy/.env.example deploy/.env
nano deploy/.env
echo "PUBLIC_URL=https://seudominio.com.br" > .env
```
- **Clerk (login Google):** crie um app em https://dashboard.clerk.com, ative Google, use as chaves de produção e cadastre seu domínio.
- **Stripe:** use as chaves da sua conta em https://dashboard.stripe.com/apikeys.
- **Webhook Stripe:** em Developers → Webhooks, crie o endpoint `https://seudominio.com.br/api/stripe/webhook` com os eventos `checkout.session.completed`, `checkout.session.async_payment_succeeded`, `checkout.session.async_payment_failed`, `checkout.session.expired`. Copie o `whsec_...` para `STRIPE_WEBHOOK_SECRET`.

## 4. Subir
```bash
docker compose up -d --build
docker compose exec backend python setup_stripe.py   # cria os pacotes de depósito em BRL
```

## 5. HTTPS (recomendado)
Coloque o Caddy na frente (troque `HTTP_PORT=8080` no `.env` da raiz):
```bash
sudo apt install -y caddy
echo 'seudominio.com.br { reverse_proxy localhost:8080 }' | sudo tee /etc/caddy/Caddyfile
sudo systemctl restart caddy
```

## Atualizar
```bash
git pull && docker compose up -d --build
```

## Logs
```bash
docker compose logs -f backend
```
