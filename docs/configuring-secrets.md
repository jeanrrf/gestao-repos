# Configurando Secrets

## Secrets Necessários

Configure os seguintes secrets no repositório `gestao-repos` em **Settings > Secrets and variables > Actions**:

### GH_TOKEN (Obrigatório)

Personal Access Token (Classic) do GitHub com os seguintes escopos:

- `repo` - Acesso completo a repositórios privados
- `read:org` - Ler informações da organização
- `read:user` - Ler informações do usuário

#### Como Criar:

1. Acesse: https://github.com/settings/tokens
2. Clique em **"Generate new token (classic)"**
3. Dê um nome descritivo: `gestao-repos-monitoring`
4. Selecione os escopos:
   - ☑️ `repo` (todos)
   - ☑️ `read:org`
   - ☑️ `read:user`
5. Clique em **"Generate token"**
6. **Copie o token imediatamente** (não será mostrado novamente)

#### Como Adicionar no Repositório:

1. Vá em `https://github.com/jeanrrf/gestao-repos/settings/secrets/actions`
2. Clique em **"New repository secret"**
3. Name: `GH_TOKEN`
4. Secret: *cole o token gerado*
5. Clique em **"Add secret"**

---

### VERCEL_TOKEN (Opcional)

Token da Vercel para monitorar status de deploys.

#### Como Criar:

1. Acesse: https://vercel.com/account/tokens
2. Clique em **"Create Token"**
3. Nome: `gestao-repos-monitoring`
4. Escopo: **Full Account** (ou selecione projetos específicos)
5. Expiração: **No Expiration** (recomendado) ou data futura
6. Clique em **"Create"**
7. **Copie o token**

#### Como Adicionar no Repositório:

1. Vá em `https://github.com/jeanrrf/gestao-repos/settings/secrets/actions`
2. Clique em **"New repository secret"**
3. Name: `VERCEL_TOKEN`
4. Secret: *cole o token da Vercel*
5. Clique em **"Add secret"**

#### Configurar Projetos Vercel:

Edite `config/vercel.json` com os nomes dos projetos:

```json
{
  "projects": [
    "PICFUN",
    "BETA_ENGINE",
    "meu-outro-projeto"
  ],
  "settings": {
    "scope": "jeanrrf",
    "limit_per_project": 10
  }
}
```

---

## Verificando Secrets

### Via GitHub CLI (local):

```bash
# Listar secrets do repositório
gh secret list --repo jeanrrf/gestao-repos

# Verificar se GH_TOKEN está configurado
gh secret list --repo jeanrrf/gestao-repos | grep GH_TOKEN
```

### Via Workflow (teste):

Dispare o workflow `inventory.yml` manualmente na aba Actions. Se falhar com erro de autenticação, o `GH_TOKEN` está incorreto ou expirado.

---

## Permissões Mínimas por Workflow

| Workflow | Permissões GH_TOKEN |
|----------|---------------------|
| `inventory.yml` | `repo`, `read:org` |
| `health-check.yml` | `repo`, `read:org`, `security-events:read`, `checks:read`, `actions:read` |
| `vercel-status.yml` | `VERCEL_TOKEN` apenas |
| `scheduled-report.yml` | `contents:write`, `pages:write`, `id-token:write` |

---

## Troubleshooting

### Erro: "Bad credentials" ou "401 Unauthorized"

1. Verifique se o `GH_TOKEN` não expirou
2. Regenere o token em https://github.com/settings/tokens
3. Atualize o secret no repositório

### Erro: "Resource not accessible by integration"

O token pode não ter acesso ao repositório/organização. Verifique:
- Se o repo é privado, o token precisa ter escopo `repo`
- Se é organization, pode precisar de `read:org` e aprovação da org

### Erro: "Vercel: Not Authorized"

1. Verifique se `VERCEL_TOKEN` é válido
2. Confirme se o escopo do token inclui os projetos
3. Verifique se `config/vercel.json` tem os nomes corretos dos projetos

### Workflow não roda no schedule

1. Verifique se o repositório não está arquivado
2. Confirme se Actions está habilitado: Settings > Actions > General > "Allow all actions"
3. Verifique se há runs recentes na aba Actions

---

## Boas Práticas

1. **Use tokens com escopo mínimo necessário**
2. **Rotacione tokens periodicamente** (a cada 90 dias)
3. **Não commite tokens** no código - apenas nos secrets do GitHub
4. **Use nomes descritivos** para tokens: `gestao-repos-monitoring`
5. **Monitore expiração** - configure lembrete para renovar
6. **Para organizações**: use tokens de service account se possível