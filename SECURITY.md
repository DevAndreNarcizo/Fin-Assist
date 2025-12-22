# 🔒 Guia de Segurança - Fin-Assist PRO

## ⚠️ CONFIGURAÇÃO CRÍTICA DE SEGURANÇA

### 1. Variáveis de Ambiente
**NUNCA** commite credenciais no código. Use sempre o arquivo `.env`:

```bash
# ✅ CORRETO - No arquivo .env
SUPABASE_URL=https://sua-url-real.supabase.co
SUPABASE_ANON_KEY=sua-chave-real-aqui

# ❌ INCORRETO - No código
SUPABASE_URL = "https://sua-url-real.supabase.co"  # NUNCA FAÇA ISSO
```

### 2. Validação de Entrada
Todas as entradas do usuário são validadas:

- **Emails**: Formato RFC válido, tamanho máximo
- **Senhas**: Mínimo 8 caracteres, maiúscula, minúscula, número
- **Valores**: Números positivos, limite máximo
- **Strings**: Sanitização contra XSS, tamanho limitado

### 3. Rate Limiting
Proteção contra ataques de força bruta:

- **Login**: 100 tentativas por hora por email
- **Registro**: 10 tentativas por hora por IP
- **Transações**: 1000 operações por hora por usuário

### 4. Sanitização de Dados
Prevenção contra ataques de injeção:

```python
# Caracteres removidos automaticamente
dangerous_chars = ["'", '"', ';', '--', '/*', '*/', '<script>']
```

## 🛡️ CONFIGURAÇÕES DE SEGURANÇA

### Rate Limiting
```env
RATE_LIMIT_REQUESTS=100    # Requests por janela
RATE_LIMIT_WINDOW=60       # Janela em segundos
```

### Performance e Segurança
```env
MAX_QUERY_RESULTS=1000     # Limite de resultados por query
CACHE_TTL=300              # TTL do cache em segundos
CONNECTION_TIMEOUT=30      # Timeout de conexão
```

## 🔍 MONITORAMENTO

### Logs de Segurança
O sistema registra automaticamente:

- Tentativas de login falhadas
- Rate limiting ativado
- Validações de entrada falhadas
- Erros de conexão com banco

### Localização dos Logs
```
logs/
├── app.log          # Log geral da aplicação
└── security.log     # Log específico de segurança
```

## 🚨 INCIDENTES DE SEGURANÇA

### Em caso de comprometimento:

1. **Imediato**:
   - Altere todas as credenciais (Supabase, Gemini)
   - Revogue tokens de acesso
   - Verifique logs por atividade suspeita

2. **Investigação**:
   - Analise logs de segurança
   - Identifique ponto de entrada
   - Documente o incidente

3. **Recuperação**:
   - Atualize dependências
   - Reforce validações
   - Monitore atividade

## ✅ CHECKLIST DE SEGURANÇA

### Antes do Deploy:
- [ ] Arquivo `.env` configurado corretamente
- [ ] Credenciais não estão no código
- [ ] Rate limiting configurado
- [ ] Logs de segurança ativos
- [ ] Validações de entrada testadas
- [ ] Dependências atualizadas

### Manutenção Regular:
- [ ] Revisar logs semanalmente
- [ ] Atualizar dependências mensalmente
- [ ] Testar validações de segurança
- [ ] Backup das configurações

## 🔧 FERRAMENTAS DE SEGURANÇA

### Validação Automática
```python
from src.utils.security import SecurityValidator

# Validar email
is_valid, msg = SecurityValidator.validate_email(email)

# Validar valor monetário
is_valid, msg = SecurityValidator.validate_amount(amount)

# Sanitizar string
clean_text = SecurityValidator.sanitize_string(user_input)
```

### Rate Limiting
```python
from src.utils.security import rate_limiter

if not rate_limiter.is_allowed(user_id):
    return {"error": "Rate limit exceeded"}
```

## 📞 CONTATO DE SEGURANÇA

Para reportar vulnerabilidades de segurança:
- Email: security@fin-assist.com
- Não divulgue publicamente antes da correção
- Forneça detalhes técnicos e passos para reproduzir

---

**Lembre-se**: A segurança é responsabilidade de todos. Sempre valide, sempre sanitize, nunca confie em dados externos.