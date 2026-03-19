# Fin-Assist PRO — Contexto do Projeto

## Visão Geral

Fin-Assist PRO é um assistente financeiro pessoal **desktop** (UI em CustomTkinter) com ML para categorização, previsão e detecção de anomalias, chatbot financeiro via Google Gemini, e backend no **Supabase (PostgreSQL + Auth)**.

- **Versão**: 1.8.0
- **Entrypoint**: `main.py`
- **Linguagem**: Python 3.12+
- **Banco de dados**: Supabase (PostgreSQL remoto com RLS)
- **Testes**: `python run_tests.py`

---

## Arquitetura de Diretórios

```text
main.py                          # Entrypoint — inicializa UI e tema
src/
├── config/
│   ├── settings.py              # Constantes, validação de env vars, categorias padrão
│   ├── supabase_client.py       # Singleton do client Supabase
│   └── chatbot_responses.json   # Respostas fallback do chatbot
├── controllers/
│   ├── auth_controller.py       # Sign-in, sign-up, OAuth Google, sessão
│   ├── transaction_controller.py # CRUD transações, saldo, sumário por categoria
│   ├── goal_controller.py       # Metas financeiras com máquina de estados
│   ├── budget_controller.py     # Orçamentos mensais por categoria
│   ├── recurring_controller.py  # Transações recorrentes (salário, aluguel, etc.)
│   ├── category_controller.py   # Categorias customizáveis por usuário
│   ├── ml_controller.py         # Orquestração de treino e predição ML
│   └── chatbot_controller.py    # Chatbot com Gemini + fallback por keywords
├── ml/models/
│   ├── spending_predictor.py    # RandomForest — previsão de gastos (30 dias)
│   ├── category_classifier.py   # TF-IDF + NaiveBayes — sugestão de categoria
│   └── anomaly_detector.py      # IsolationForest — detecção de anomalias
├── database/
│   ├── migration_runner.py      # Runner de migrations (manual via SQL Editor)
│   └── migrations/
│       ├── 001_initial_schema.sql
│       ├── 002_anomaly_alerts.sql
│       └── 003_budgets_recurring_goal_link.sql
├── utils/
│   ├── security.py              # SecurityValidator, RateLimiter, InputSanitizer
│   ├── cache.py                 # SmartCache (TTL), QueryOptimizer, cached_operation
│   ├── date_utils.py            # Conversão ISO ↔ display (DD-MM-YYYY)
│   ├── oauth_handler.py         # Servidor HTTP local para callback OAuth
│   ├── logger.py                # Logger singleton com decorators
│   ├── message_utils.py         # Alertas UI (error, success, info)
│   ├── chart_generator.py       # Geração de gráficos (matplotlib)
│   ├── pdf_generator.py         # Relatórios PDF (reportlab)
│   ├── data_import_export.py    # Import/export CSV/JSON
│   └── loading_utils.py         # Loading spinner UI
└── views/
    ├── login_view.py            # Tela de login
    ├── register_view.py         # Tela de cadastro
    ├── main_view.py             # Dashboard principal
    └── components/              # Componentes reutilizáveis de UI
tests/
├── test_security.py             # Validação, sanitização, rate limiting
├── test_cache.py                # Cache TTL e invalidação
├── test_controllers.py          # Controllers (requer supabase)
├── test_ml_models.py            # Modelos ML (requer numpy/sklearn)
└── test_validation_utils.py     # Utils de validação (requer customtkinter)
```

---

## Entidades do Domínio (Banco PostgreSQL via Supabase)

### Agregado Raiz: `profiles` (Usuário)

Tudo no sistema pertence a um usuário. Isolamento garantido por RLS.

### Tabelas

| Tabela | Propósito | Campos-chave de negócio |
| -------- | ----------- | ------------------------ |
| `profiles` | Perfil do usuário (1:1 com auth.users) | username, email |
| `transactions` | Registros financeiros | type (income/expense/investment), category, amount, date, goal_id, recurring_id |
| `financial_goals` | Metas financeiras | title, target_amount, current_amount, deadline, status (active/completed/cancelled) |
| `categories` | Categorias customizáveis | type, name, is_default |
| `budgets` | Orçamentos mensais por categoria | category, type, monthly_limit (UNIQUE por user+category+type) |
| `recurring_transactions` | Templates de transações recorrentes | frequency (daily/weekly/biweekly/monthly/yearly), next_date, is_active |
| `ml_predictions` | Histórico de previsões ML | prediction_type, predicted_value, confidence |
| `anomaly_alerts` | Alertas de transações anômalas | transaction_id, anomaly_score, severity (low/medium/high), is_reviewed |

### Relacionamentos

```text
profiles (1) ──── (N) transactions
profiles (1) ──── (N) financial_goals
profiles (1) ──── (N) budgets
profiles (1) ──── (N) recurring_transactions
profiles (1) ──── (N) categories
transactions (N) ──── (0..1) financial_goals     [via goal_id]
transactions (N) ──── (0..1) recurring_transactions [via recurring_id]
transactions (1) ──── (0..1) anomaly_alerts       [via transaction_id]
```

---

## Regras de Negócio Críticas

### Tipos de transação

- **Exclusivamente**: `income`, `expense`, `investment`
- Validado em: `InputSanitizer.validate_transaction_type()` e CHECK no banco

### Cálculo de saldo

- **Fórmula**: `income - expense - investment`
- Investimento é saída de caixa (reduz saldo disponível)
- Cacheado por 30s, invalidado em qualquer mutação

### Validações de entrada

- **Email**: max 254 chars, regex padrão
- **Senha**: min 8 chars, exige maiúscula + minúscula + dígito
- **Valor (amount)**: > 0, max 999.999.999,99 (Decimal)
- **Categoria**: max 50 chars, regex `[a-zA-ZÀ-ÿ0-9\s\-_&]+`
- **Data**: aceita YYYY-MM-DD e DD-MM-YYYY, **sempre normaliza para ISO (YYYY-MM-DD)** antes de persistir

### Rate Limiting (por tipo de operação)

| Operação | Limite |
| ---------- | -------- |
| Login (`login_*`) | 5 tentativas/min |
| Signup (`signup_*`) | 3/min |
| Chat (`chat_*`) | 30/min |
| Add transaction (`add_trans_*`) | 60/min |
| Default (qualquer outro) | 100/min |

### Autenticação

- **Sign-up**: atômico — se criação do profile falha, tenta rollback do auth user
- **Google OAuth**: cria profile automaticamente no primeiro login se não existir
- **Sessão**: gerenciada pelo Supabase Auth (tokens JWT)

### Metas financeiras — Máquina de estados

```text
active ──→ completed    (automático quando current_amount >= target_amount)
active ──→ cancelled    (via cancel_goal())
completed ──→ (terminal, sem transições)
cancelled ──→ (terminal, sem transições)
```

- Não é possível atualizar progresso de metas em estado terminal
- Não é possível editar metas em estado terminal
- Alterar `target_amount` recalcula status automaticamente
- `update_goal_progress()` rejeita valores <= 0

### Vinculação transação → meta

- Parâmetro opcional `goal_id` em `add_transaction()`
- Se fornecido, o progresso da meta é atualizado automaticamente com o `amount`

### Orçamentos mensais

- Um orçamento por combinação (user_id, category, type) — UNIQUE constraint
- `set_budget()` cria ou atualiza o orçamento
- `check_budget()` calcula gasto do mês atual vs. limite
- `get_budget_alerts(threshold_pct=80)` retorna orçamentos acima de 80%

### Transações recorrentes

- Frequências: daily, weekly, biweekly, monthly, yearly
- `process_pending()` gera transações para todas as datas vencidas até hoje
- Desativa automaticamente quando `end_date` é ultrapassado
- Transações geradas têm `recurring_id` para rastreabilidade

### Machine Learning

- **SpendingPredictor**: treina apenas com transações `expense` (min 30 amostras)
- **CategoryClassifier**: treina com todas as transações (min 20 amostras com descrição)
- **AnomalyDetector**: treina com `expense` + `investment` (min 20 amostras)
- Modelos persistidos em disco como `{user_id}_{model_name}.pkl`
- Predições com confidence > 0.5 são salvas em `ml_predictions`
- Anomalias detectadas são persistidas em `anomaly_alerts` (sem duplicar)
- Severidade calculada por score: < 0.3 = high, < 0.6 = medium, >= 0.6 = low

### Chatbot

- Google Gemini (`gemini-2.0-flash`) quando GEMINI_API_KEY configurada
- **System prompt** definido na criação do chat session via `config.system_instruction`
- **Histórico de conversa**: Gemini mantém contexto via `chats.create()` (até 10 mensagens locais)
- **Cache de dados financeiros**: contexto do usuário cacheado por 5 min (evita refetch por mensagem)
- Fallback inteligente por keyword scoring (10 tópicos financeiros)
- Contexto personalizado: últimos 90 dias de transações + metas ativas (com detalhes de progresso)
- Saldo no contexto usa fórmula correta: `receitas - despesas - investimentos`
- Métodos especializados (`get_financial_advice`, etc.) usam o mesmo system prompt
- `reset_conversation()` para iniciar nova sessão; `invalidate_financial_cache()` após transações
- Max 500 chars por mensagem (sanitização)
- Rate limited: 30 mensagens/min

### Cache

- `SmartCache` com TTL configurável (default 300s)
- Transações: TTL 60s
- Saldo: TTL 30s
- Predições ML: TTL 1800s (30min)
- Invalidação em toda operação de escrita (add/update/delete)

### Segurança

- **RLS (Row Level Security)**: habilitado em todas as tabelas — `auth.uid() = user_id`
- **Ownership check**: controllers verificam `user_id` antes de operar (defesa em profundidade)
- **Sanitização**: remove `<>"';\\` de strings
- **SQL injection**: previne via Supabase client (queries parametrizadas) + sanitização extra

---

## Variáveis de Ambiente Obrigatórias

| Variável | Descrição |
| ---------- | ----------- |
| `SUPABASE_URL` | URL do projeto Supabase |
| `SUPABASE_ANON_KEY` | Chave anônima do Supabase |
| `GEMINI_API_KEY` | (Opcional) Chave da API Google Gemini |
| `RATE_LIMIT_REQUESTS` | (Opcional, default 100) Limite default de requests |
| `RATE_LIMIT_WINDOW` | (Opcional, default 60) Janela em segundos |
| `CACHE_TTL` | (Opcional, default 300) TTL do cache em segundos |

---

## Migrations

Aplicar **sequencialmente** no Supabase SQL Editor:

1. `001_initial_schema.sql` — profiles, transactions, financial_goals, ml_predictions + RLS + triggers
2. `002_anomaly_alerts.sql` — anomaly_alerts + RLS
3. `003_budgets_recurring_goal_link.sql` — budgets, recurring_transactions, colunas goal_id e recurring_id em transactions + RLS

---

## Dependências Principais

```text
customtkinter==5.2.1    # UI desktop
supabase                # Client Supabase (PostgreSQL + Auth)
google-generativeai     # Chatbot via Gemini
scikit-learn>=1.3.0     # Modelos ML
pandas>=1.5.0           # Manipulação de dados
numpy>=1.24.0           # Computação numérica
python-dotenv           # Variáveis de ambiente
reportlab               # Geração de PDF
matplotlib              # Gráficos
python-dateutil         # Cálculo de datas relativas (recorrências)
```

---

## Convenções

- Respostas de controllers retornam `True/False` para operações de mutação e `dict/list` para queries
- `AuthController` retorna `{"success": bool, "user": User, "error": str}`
- Todos os controllers usam `get_controller_logger()` para logging
- Datas sempre armazenadas em ISO (YYYY-MM-DD), convertidas para display (DD-MM-YYYY) na UI
- IDs são UUID v4 gerados pelo PostgreSQL
- Cache invalidado por padrão de substring (ex: `invalidate("transactions_{user_id}")`)
- Modelos ML ficam em `src/ml/models/` — não no controllers
