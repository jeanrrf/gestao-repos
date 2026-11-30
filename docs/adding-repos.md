# Adicionando/Removendo Repositórios

## Visão Geral

O arquivo `config/repos.json` contém a lista de todos os repositórios monitorados. Para adicionar ou remover repositórios, edite este arquivo.

## Estrutura do `repos.json`

```json
{
  "repositories": [
    {
      "full_name": "owner/repo",
      "name": "repo",
      "type": "github",
      "default_branch": "main",
      "description": "Descrição do repositório",
      "monitor": true
    }
  ]
}
```

### Campos Obrigatórios

| Campo | Tipo | Descrição |
|-------|------|-----------|
| `full_name` | string | Nome completo no formato `owner/repo` (ex: `jeanrrf/PICFUN`) |
| `name` | string | Nome curto do repositório |
| `type` | string | `"github"` para repositórios GitHub, `"folder"` para pastas locais |
| `default_branch` | string | Branch padrão (geralmente `main` ou `master`) |
| `description` | string | Descrição curta |
| `monitor` | boolean | `true` para monitorar, `false` para ignorar |

### Para Pastas Locais (type: "folder")

```json
{
  "name": "minha-pasta",
  "type": "folder",
  "path": "C:\\caminho\\para\\pasta",
  "description": "Descrição da pasta",
  "monitor": false
}
```

## Adicionando um Novo Repositório GitHub

1. Abra `config/repos.json`
2. Adicione um novo objeto no array `repositories`:

```json
{
  "full_name": "jeanrrf/novo-repo",
  "name": "novo-repo",
  "type": "github",
  "default_branch": "main",
  "description": "Meu novo repositório",
  "monitor": true
}
```

3. Salve o arquivo
4. Commit e push:
   ```bash
   git add config/repos.json
   git commit -m "feat: add novo-repo to monitoring"
   git push
   ```

5. O próximo workflow agendado (ou manual) incluirá o novo repositório

## Removendo um Repositório

1. Abra `config/repos.json`
2. Remova o objeto correspondente do array `repositories`
3. Ou defina `"monitor": false` para desativar temporariamente
4. Commit e push

## Adicionando Projetos Vercel

Edite `config/vercel.json`:

```json
{
  "projects": [
    "projeto-existente",
    "novo-projeto-vercel"
  ],
  "settings": {
    "scope": "jeanrrf",
    "limit_per_project": 10
  }
}
```

## Verificando a Configuração

Execute localmente para testar:

```bash
# Testar coleta de inventário
GH_TOKEN=seu_token python scripts/collect_inventory.py --repos "jeanrrf/novo-repo"

# Testar health check
GH_TOKEN=seu_token python scripts/check_health.py --repos "jeanrrf/novo-repo"
```

## Notas Importantes

- Repositórios do tipo `"folder"` não são monitorados via API (apenas documentados)
- O campo `"monitor": false` exclui o repositório dos workflows
- Mudanças no `repos.json` entram em vigor na próxima execução do workflow
- Para efeito imediato, dispare o workflow manualmente na aba Actions