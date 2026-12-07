# run-quest

App selfhosted para criar, administrar e acompanhar treinos de corrida, com rastreio de localizacao ao vivo e uma visualizacao animada, vista de cima (estilo MOBA, inspirada no Zwift Run), que mostra quanto ja foi e quanto falta do treino.

Regras gerais valem do AGENTS.md global (~/AGENTS.md) e do pessoal (~/armandonettox/AGENTS.md). Este arquivo so tem o que e especifico deste projeto.

## Decisoes

- **Formato:** PWA no celular, com GPS pelo navegador (Geolocation API). Painel de administracao no desktop usa o mesmo codigo. **Motivacao:** instala sem loja de apps, uma base so para celular e desktop, e o rastreio ao vivo ja entra no MVP.
- **Stack:** FastAPI (Python) + PostgreSQL + Vue 3 (TypeScript) + PixiJS, tudo em Docker Compose. **Motivacao:** mesma base do Endurain, entao o codigo dele serve de consulta; backend em Python (stack do Armando); PixiJS cuida da animacao 2D.
- **Strava:** integracao pela API REST direto com `httpx` (OAuth, importar atividades, enviar GPX), sem `stravalib`. Importacao manual de `.gpx` e `.fit` com `gpxpy` e `fitdecode` (`.tcx` ainda nao). **Motivacao:** a API do Strava e pequena, httpx evita depender da versao da biblioteca e deixa o fluxo todo visivel no codigo.
- **Progresso na pista:** o percurso animado e abstrato (gerado a partir da distancia da meta); o que move o corredor e a distancia real acumulada do GPS, nao o mapa. **Motivacao:** funciona para qualquer treino, sem depender de mapa ou de rota planejada.
- **Banco:** tabelas criadas no startup com `create_all`, sem Alembic. **Motivacao:** MVP mais rapido. Divida tecnica: adicionar Alembic antes de mudar o esquema com dados reais.
- **Testes locais:** SQLite (`DATABASE_URL`); producao e Docker usam PostgreSQL.
- **Visual:** canvas 2D com camera de cima, percurso como pista, avatar do corredor, barra "ja foi / falta" e, depois, fantasmas de treinos anteriores. **Motivacao:** nao existe projeto aberto com esse visual, e e o diferencial do app.
- **Nome:** `run-quest` (minusculo com hifen, regra 8 global).

## Referencias (so para consulta, nao copiar codigo)

- endurain-project/endurain (AGPL-3.0): arquitetura, Strava, importacao de arquivos
- stretch0/openRun (AGPL-3.0): log de corridas e sync com relogio
- trevordavies095/tempo (MIT): alternativa ao Strava, importacao de arquivos
- Bingerminger/cat-o-fit (AGPL-3.0): planos periodizados e carga de treino
- stravalib/stravalib (Apache-2.0): cliente da API v3 do Strava

**Licenca: AGPL-3.0** (decidida em 2026-12-06 pelo Armando). **Motivacao:** combina com as referencias AGPL e protege um app selfhosted de virar servico fechado. Mesmo assim, usar as referencias so como inspiracao de ideias e arquitetura, sem copiar trechos; so entra codigo de terceiros compativel com AGPL-3.0 (MIT e Apache-2.0 servem).

## Regras do projeto

- Nunca versionar tokens do Strava, client secret ou `.env`. Usar `.env.example` com valores falsos. **Motivacao:** o repositorio vai ser publico no GitHub pessoal.
- Dados de localizacao sao sensiveis: ficam so no servidor do usuario, sem envio a terceiros alem do Strava quando o usuario conectar. **Motivacao:** o ponto do app e privacidade e controle dos dados.
- E-mail do git neste repositorio e o pessoal (`git config user.email` local ja configurado). **Motivacao:** o git global do notebook usa o e-mail corporativo, e o hook de seguranca bloqueia a mistura.

## Status

MVP das 5 fatias pronto em 2026-12-06 (esqueleto, treinos, corrida ao vivo, animacao, Strava). Backend com 6 testes passando; front com type-check e build ok; fluxo ao vivo simulado e replay verificados no navegador. Commit inicial 5024255 enviado para github.com/armandonettox/run-quest (tornado PUBLICO em 2026-12-06, com licenca AGPL-3.0).

Pendente:
- Strava nunca foi testado com credenciais reais (so o caso "nao configurado")
- Docker Compose validado em 2026-12-06 (build, PostgreSQL, nginx na porta do `.env`, cadastro, treino, GPS, importacao GPX); o `.env` local de teste esta ignorado pelo git
- GPS real nao testado em celular (exige HTTPS)
- Paleta provisoria em `frontend/src/theme.ts`, aguardando aprovacao do Armando; depois registrar como regra aqui
- Ideias: fantasma de treino anterior real, pausa na corrida, `.tcx`, Alembic
