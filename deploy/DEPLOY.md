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

## 4. Subir
```bash
docker compose up -d --build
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
