# ipiranga-leads

Scraper de SMBs do bairro do Ipiranga (São Paulo) com diagnóstico de oportunidade gerado por Claude. Output: CSV local com leads bem avaliados no Google mas com presença digital fraca (sem site ou site morto).

**Caso de uso:** abrir o CSV no Excel/LibreOffice, ordenar por score, decidir manualmente para quem fazer outreach.

---

## Setup (4 passos)

### 1. Token OAuth do Claude (cota Max, custo zero)

```bash
claude setup-token
```

Cole o token no `.env` (passo 3).

### 2. Google Places API key

1. Acesse https://console.cloud.google.com
2. Crie um projeto (ou reaproveite um existente)
3. Em **APIs & Services → Library**, habilite a **Places API**
4. Em **APIs & Services → Credentials**, crie uma API key
5. (Opcional, recomendado) restrinja a key a Places API

### 3. Configurar `.env`

```bash
cp .env.example .env
```

Edite o `.env` e preencha:
- `CLAUDE_CODE_OAUTH_TOKEN` (passo 1)
- `GOOGLE_PLACES_API_KEY` (passo 2)

### 4. Instalar e rodar

```bash
python -m venv .venv
.venv\Scripts\activate         # Windows (PowerShell: .venv\Scripts\Activate.ps1)
# source .venv/bin/activate    # macOS/Linux
pip install -e .
python rodar.py --max-leads 30
```

CSV gerado em `data/ipiranga_leads_YYYY-MM-DD_HHMM.csv`.

---

## CLI

```
python rodar.py [--max-leads N] [--so-scraper] [--output-dir DIR]
```

- `--max-leads N` — quantos leads incluir no CSV (default 20). O scraper coleta tudo; o corte é feito após ordenar por score.
- `--so-scraper` — pula a etapa de diagnóstico IA. Útil para validar o scraper sem queimar tokens.
- `--output-dir DIR` — pasta de saída (default `data`).

Cada execução gera um CSV novo timestampado. Não há persistência entre rodadas — para deduplicar entre execuções, faz manualmente.

---

## Schema do CSV

```
place_id, nome, categoria, telefone, website, endereco, rating, total_reviews,
status_site, score, problema_principal, angulo_venda, tom_recomendado,
canal_recomendado, mensagem_sugerida, confianca_diagnostico, observacoes
```

Encoding UTF-8, separador `,`. Abre direto em LibreOffice. No Excel pode precisar de "Importar dados → UTF-8" no menu de abertura.

---

## Estrutura

```
find_leads/
├── rodar.py                  # entrypoint CLI
├── src/
│   ├── modelos.py            # Pydantic, CATEGORIAS_ICP, score
│   ├── scraper.py            # Google Places + filtros
│   ├── diagnostico.py        # Claude Agent SDK
│   └── csv_writer.py         # escrita do CSV
├── prompts/
│   └── diagnostico.md        # system prompt
└── data/                     # CSVs (gitignored)
```
