# Gestão de Repositórios - Hub Centralizado

Repositório central para monitoramento, inventário e saúde de todos os 15 repositórios configurados na conta **jeanrrf**.

## 📋 Visão Geral

Este repositório serve como hub de gestão para automatizar:
- **Inventário semanal** de todos os repositórios (branches, commits, issues, PRs)
- **Health checks** (status CI, Dependabot alerts, security advisories)
- **Status de deploys Vercel** (quando configurado)
- **Relatórios consolidados** semanais em Markdown/HTML
- **Dashboard estático** para visualização rápida

## 🏗️ Estrutura do Projeto

```
gestao-repos/
├── README.md                      # Esta documentação
├── .github/workflows/             # GitHub Actions
│   ├── inventory.yml              # Inventário semanal
│   ├── health-check.yml           # Health checks
│   ├── vercel-status.yml          # Status Vercel
│   └── scheduled-report.yml       # Relatório consolidado
├── scripts/                       # Scripts auxiliares (Python)
│   ├── collect_inventory.py       # Coleta dados via GitHub API
│   ├── check_health.py            # Verifica saúde dos repos
│   └── generate_dashboard.py      # Gera dashboard HTML/Markdown
├── dashboard/                     # Dashboard estático gerado
│   ├── index.html                 # Dashboard principal
│   └── style.css                  # Estilos
├── config/                        # Configurações
│   ├── repos.json                 # Lista dos 15 repos monitorados
│   └── vercel.json                # Config Vercel (projects, tokens)
└── docs/                          # Documentação
    ├── adding-repos.md            # Como adicionar/remover repos
    └── configuring-secrets.md     # Configurar secrets necessários
```

## 📦 Repositórios Monitorados

### Repositórios GitHub (jeanrrf/*)
| Repositório | Descrição | Branch Padrão |
|-------------|-----------|---------------|
| `PICFUN` | Projeto PICFUN | main |
| `BETA_ENGINE` | Beta Engine | main |
| `AINEX---FRONTIER-COMPLEX-` | AINEX Frontier Complex | main |
| `v0-aprendizado-de-maquina` | Aprendizado de Máquina v0 | main |
| `projeto_mana` | Projeto Mana | main |
| `PICFUNV` | PICFUN V | main |
| `New_SENTINNELL-_HUB` | New Sentinell Hub | main |

### Pastas Locais (não monitoradas via API)
- `v2` (D:\YDL\v2)
- `Tracks_wav_Rekordbox` (D:\Tracks_wav_Rekordbox)
- `laxtar` (D:\laxtar)
- `scripts` (D:\local\scripts)
- `attachments` (C:\Users\Jean\.copilot\attachments)
- `local` (D:\local)
- `Otmizador_sentinnell` (D:\Otmizador_sentinnell)

## ⚙️ Configuração

### Secrets Necessários

Configure os seguintes secrets no repositório `gestao-repos`:

| Secret | Obrigatório | Descrição |
|--------|-------------|-----------|
| `GH_TOKEN` | ✅ Sim | Personal Access Token com escopo `repo`, `read:org`, `read:user` |
| `VERCEL_TOKEN` | ❌ Não | Token Vercel para status de deploys |

### Como configurar GH_TOKEN:
1. Acesse [GitHub Settings > Developer settings > Personal access tokens](https://github.com/settings/tokens)
2. Gere um token (classic) com escopos: `repo`, `read:org`, `read:user`
3. Adicione como secret `GH_TOKEN` no repositório

### Como configurar VERCEL_TOKEN (opcional):
1. Acesse [Vercel Account Settings > Tokens](https://vercel.com/account/tokens)
2. Crie um token
3. Adicione como secret `VERCEL_TOKEN` no repositório
4. Configure `config/vercel.json` com os projects

## 🚀 Workflows

Todos os workflows rodam:
- **Schedule**: Semanalmente (segundas-feiras 09:00 UTC)
- **Manual**: Via `workflow_dispatch` na aba Actions

### Inventory (inventário.yml)
Coleta para cada repositório GitHub:
- Lista de branches
- Último commit (autor, data, mensagem)
- Issues abertas (contagem + detalhes)
- Pull Requests abertos (contagem + detalhes)
- Estatísticas gerais

### Health Check (health-check.yml)
Verifica:
- Status dos workflows CI (última execução)
- Dependabot alerts (abertos/fechados)
- Security advisories
- Branch protection status

### Vercel Status (vercel-status.yml)
Quando `VERCEL_TOKEN` configurado:
- Status dos deploys recentes
- Preview/Production deployments
- Build logs resumidos

### Scheduled Report (scheduled-report.yml)
Gera relatório consolidado:
- Markdown: `reports/weekly-report-YYYY-MM-DD.md`
- HTML: `dashboard/index.html` (atualizado)
- Commit automático no repositório

## 📊 Dashboard

O dashboard em `dashboard/index.html` mostra:
- Cards por repositório com status
- Último commit, issues/PRs abertos
- Health indicators (CI, Dependabot, Security)
- Links diretos para GitHub/Vercel
- Atualizado automaticamente pelo workflow

## 🛠️ Scripts Locais

### collect_inventory.py
```bash
python scripts/collect_inventory.py
# Gera: data/inventory-YYYY-MM-DD.json
```

### check_health.py
```bash
python scripts/check_health.py
# Gera: data/health-YYYY-MM-DD.json
```

### generate_dashboard.py
```bash
python scripts/generate_dashboard.py
# Gera: dashboard/index.html
```

## 📚 Documentação Adicional

- [Adicionar/Remover Repositórios](docs/adding-repos.md)
- [Configurar Secrets](docs/configuring-secrets.md)

## 🔧 Desenvolvimento

### Pré-requisitos
- Python 3.10+
- GitHub CLI (`gh`) instalado e autenticado
- (Opcional) Vercel CLI para testes locais

### Instalação
```bash
pip install -r requirements.txt  # Se houver
```

### Testes Locais
```bash
# Testar coleta de inventário
GH_TOKEN=seu_token python scripts/collect_inventory.py

# Testar health check
GH_TOKEN=seu_token python scripts/check_health.py

# Gerar dashboard
python scripts/generate_dashboard.py
```

## 📝 Licença

MIT License - Uso interno para gestão de repositórios pessoais.