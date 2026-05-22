# Public Deployment Guide

This project is not limited to a laptop. It can run publicly on any Linux VPS with Docker installed.

## Option A: Deploy On A VPS With A Domain

Use this option for a clean public demo link.

### 1. Create A Server

Create an Ubuntu VPS on any provider:

- DigitalOcean
- Hetzner
- AWS Lightsail
- Render VPS equivalent
- Railway/Fly.io with Docker support

Recommended size:

```text
2 vCPU
4 GB RAM
40 GB disk
Ubuntu 22.04 or 24.04
```

### 2. Point DNS To The Server

Create two DNS records:

```text
your-domain.com      A     <server-ip>
api.your-domain.com  A     <server-ip>
```

Example:

```text
inferenceops.example.com      A     123.45.67.89
api.inferenceops.example.com  A     123.45.67.89
```

### 3. Install Docker On The Server

```bash
sudo apt update
sudo apt install -y ca-certificates curl git
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker $USER
```

Log out and log back in.

### 4. Clone The Repository

```bash
git clone <your-repo-url>
cd <your-repo-folder>
```

### 5. Create Production Env File

```bash
cp .env.production.example .env
```

Edit `.env`:

```bash
nano .env
```

Set:

```text
POSTGRES_PASSWORD=<long random password>
PUBLIC_FRONTEND_HOST=inferenceops.example.com
PUBLIC_API_HOST=api.inferenceops.example.com
PUBLIC_FRONTEND_URL=https://inferenceops.example.com
PUBLIC_API_URL=https://api.inferenceops.example.com
CORS_ORIGINS=https://inferenceops.example.com
OPENAI_API_KEY=<your key>
```

### 6. Start The Public App

```bash
docker compose -f docker-compose.prod.yml up --build -d
```

Caddy will automatically request HTTPS certificates.

### 7. Verify

Open:

```text
https://inferenceops.example.com
https://api.inferenceops.example.com/docs
```

## Option B: Deploy With Server IP Only

This works, but HTTPS certificates are usually easier with a real domain.

Set:

```text
PUBLIC_FRONTEND_HOST=:80
PUBLIC_API_HOST=:8080
PUBLIC_FRONTEND_URL=http://<server-ip>
PUBLIC_API_URL=http://<server-ip>:8080
CORS_ORIGINS=http://<server-ip>
```

Then expose ports `80` and `8080` in the server firewall.

## Useful Commands

View logs:

```bash
docker compose -f docker-compose.prod.yml logs -f
```

Restart:

```bash
docker compose -f docker-compose.prod.yml restart
```

Stop:

```bash
docker compose -f docker-compose.prod.yml down
```

Rebuild after code changes:

```bash
git pull
docker compose -f docker-compose.prod.yml up --build -d
```

## Public Demo Checklist

Before submitting:

- Open the public frontend URL from your phone on mobile data.
- Send at least three chat messages.
- Open the dashboard and confirm metrics changed.
- Open the conversation list and resume a conversation.
- Cancel one conversation.
- Open the public API docs URL.
