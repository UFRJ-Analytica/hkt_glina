# Deploy Profissional na AWS EC2 (Free Tier) — Docker Compose + Caddy HTTPS

Arquitetura de produção em uma única instância **AWS EC2 Free Tier** (Ubuntu 24.04 LTS), com isolamento de rede interno e HTTPS automático via **Caddy (Let's Encrypt)**:

```mermaid
flowchart LR
  Internet["Avaliadores / Navegador (HTTPS :443)"] --> Caddy["Caddy 2.9\nTLS automático + Headers de segurança"]
  Caddy -->|/api/v1/* e /healthz| API["FastAPI (apps/api)\nAlembic + Auto-seed + Claude"]
  Caddy -->|/*| Web["Next.js 16 (apps/web)\nnpm ci sem Sharp/LGPL"]
  API --> PG[("PostgreSQL 16\n(container interno ou AWS RDS)")]
```

- **Apenas Caddy expõe portas públicas (`80` e `443`).** FastAPI (`8000`), Next.js (`3000`) e PostgreSQL (`5432`) ficam restritos à rede interna Docker.
- **Mesma origem (`https://demo.seudominio.com`):** todos os 5 cookies isolados (`HttpOnly`, `Secure`, `SameSite=Strict`) funcionam sem CORS.
- **Pré-população automática (`DEMO_AUTO_SEED=1`):** no primeiro boot, a API cria idempotentemente a **Família A** (com 3 evidências, 1 fallback real em `/operacao` e 1/3 guardião em `/guardiao`) e a **Família B** (Helena Duarte, 2/3 guardiões, pendente de revisão e menor em `/analista`).

---

## 1. Provisionar a EC2 na AWS

1. Crie uma instância **EC2**:
   - **AMI:** Ubuntu Server 24.04 LTS (64-bit x86 ou ARM).
   - **Tipo:** `t3.micro` ou `t2.micro` (elegível ao Free Tier; 20 GB gp3 de disco).
   - **Elastic IP (recomendado):** associe um Elastic IP para o IP público não mudar após reinício.
2. Configure o **Security Group** abrindo somente:
   - `TCP 22` (SSH — restrito ao seu IP pessoal).
   - `TCP 80` (HTTP — `0.0.0.0/0`, necessário para desafio ACME / redirecionamento HTTPS do Caddy).
   - `TCP 443` (HTTPS — `0.0.0.0/0`).
   - **Não abra** `5432`, `8000` nem `3000`.
3. No seu provedor de DNS, aponte um registro **`A`** (ex.: `demo.seudominio.com`) para o IP público da EC2.

---

## 2. Preparar a instância Ubuntu (Docker + Swap para build)

Conecte via SSH na EC2 e execute:

```bash
# 1. Criar swap de 2 GB (essencial para o build do Next.js em t3.micro/t2.micro de 1 GB RAM)
sudo fallocate -l 2G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab

# 2. Instalar Docker Engine + Docker Compose Plugin oficial
sudo apt-get update
sudo apt-get install -y ca-certificates curl git
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo usermod -aG docker $USER
newgrp docker
```

---

## 3. Clonar, configurar `.env.prod` e subir a stack

```bash
git clone https://github.com/UFRJ-Analytica/hkt_glina.git continuum
cd continuum

cp .env.prod.example .env.prod
chmod 600 .env.prod
nano .env.prod
```

Em `.env.prod`, preencha:
- `APP_DOMAIN=demo.seudominio.com` (ou `:80` temporariamente se ainda não tiver domínio; nesse caso temporário defina `DEMO_COOKIE_SECURE=0`).
- `POSTGRES_PASSWORD=<senha-forte-gerada>` (ex.: `openssl rand -hex 24`).
- `ANTHROPIC_API_KEY=<sua-nova-chave-anthropic>` (ou deixe vazio para modo fixture).
- `DEMO_AUTO_SEED=1`.

Suba a stack completa com build limpo:

```bash
docker compose -f docker-compose.prod.yml --env-file .env.prod up -d --build
```

Verifique saúde dos serviços:

```bash
docker compose -f docker-compose.prod.yml --env-file .env.prod ps
curl -sS https://demo.seudominio.com/healthz
```

Resposta esperada: `{"status":"ok"}`.

---

## 4. Opcional: usar AWS RDS PostgreSQL 16 (Free Tier)

Se preferir banco gerenciado fora do container:
1. Crie uma instância **RDS PostgreSQL 16** (`db.t4g.micro` ou `db.t3.micro`, acesso público **desativado**, na mesma VPC, Security Group liberando `5432` apenas a partir do Security Group da EC2).
2. Defina `DATABASE_URL=postgresql+pg8000://usuario:senha@endpoint.rds.amazonaws.com:5432/continuum_demo` em `.env.prod`.
3. Suba apenas `api`, `web` e `caddy` (`docker compose -f docker-compose.prod.yml --env-file .env.prod up -d --build --no-deps api web caddy`).

---

## 5. Operação diária (atualizar, ver logs e resetar demo)

```bash
# Ver logs em tempo real
docker compose -f docker-compose.prod.yml --env-file .env.prod logs -f api caddy

# Atualizar após novo commit
git pull
docker compose -f docker-compose.prod.yml --env-file .env.prod up -d --build

# Reset completo dos dados sintéticos da demo (recria banco e reaplica migrações + auto-seed)
docker compose -f docker-compose.prod.yml --env-file .env.prod down -v
docker compose -f docker-compose.prod.yml --env-file .env.prod up -d
```

> **Lembrete de custos na AWS:** configure um **AWS Budget Alert** (ex.: US$ 1) no Billing Console para receber aviso imediato caso qualquer recurso saia da camada gratuita.
