# run-quest

App selfhosted para criar, administrar e acompanhar treinos de corrida. Mostra a corrida numa pista animada, vista de cima (estilo MOBA, inspirada no Zwift Run), com quanto ja foi e quanto falta. Integra com o Strava.

## O que tem

- Treinos com etapas (aquecimento, tiros, trote, desaquecimento) e modelos prontos
- Corrida ao vivo com o GPS do celular (PWA), arena animada, ritmo, tempo e fantasma
- Replay animado de qualquer corrida
- Importacao de arquivos .gpx e .fit
- Strava: importar corridas e enviar as feitas aqui
- Tudo no seu servidor: PostgreSQL, sem telemetria

## Rodar com Docker

```bash
cp .env.example .env     # edite POSTGRES_PASSWORD e SECRET_KEY
docker compose up -d --build
```

Abra `http://localhost:8080`. O primeiro cadastro vira administrador; depois o cadastro fecha (ligue `ALLOW_REGISTRATION=true` para convidar mais gente).

### GPS no celular exige HTTPS

O navegador so libera o GPS em HTTPS (ou localhost). Para usar no celular, coloque o app atras de um proxy com certificado (Caddy, Traefik, Nginx Proxy Manager) e ajuste `PUBLIC_URL`. Sem HTTPS, use a opcao "Testar sem GPS" para ver o app funcionando.

### Strava

1. Crie um app em https://www.strava.com/settings/api
2. Em "Authorization Callback Domain" coloque o host do `PUBLIC_URL`
3. Preencha `STRAVA_CLIENT_ID` e `STRAVA_CLIENT_SECRET` no `.env` e reinicie

## Desenvolvimento

```bash
# backend (Python 3.12+)
cd backend && python -m venv .venv && .venv/Scripts/pip install -r requirements.txt
DATABASE_URL=sqlite:///./dev.db SECRET_KEY=chave-local .venv/Scripts/python -m uvicorn app.main:app --port 8000
.venv/Scripts/python -m pytest

# frontend
cd frontend && npm install && npm run dev
```

A demo animada sem login fica em `/demo`.

## Estrutura

- `backend/` FastAPI, SQLAlchemy, auth JWT, importacao e Strava (httpx)
- `frontend/` Vue 3, TypeScript, PixiJS, PWA
- `docker-compose.yml` banco, API e front com nginx

## Licenca

AGPL-3.0, veja o arquivo [LICENSE](LICENSE). Se voce modificar o run-quest e oferecer o servico a outras pessoas pela rede, precisa publicar o codigo modificado sob a mesma licenca.
