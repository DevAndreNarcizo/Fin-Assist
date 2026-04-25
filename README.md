# Fin-Assist PRO

Fin-Assist PRO é um assistente financeiro pessoal de desktop, desenvolvido em Python com interface gráfica moderna (Dark Premium). Combina Machine Learning e Inteligência Artificial para categorização automática de transações, previsão de gastos, detecção de anomalias e um chatbot financeiro conversacional com RAG local.

Desenvolvido como Trabalho de Conclusão de Curso (TCC) por **André Narcizo**.

## 📱 Funcionalidades

### Dashboard
- Visão geral do patrimônio, receitas, despesas e investimentos
- Gráficos de tendência e histórico financeiro

### Chatbot IA (FinBot)
- Chatbot financeiro com RAG local (sem dependência de API externa)
- Integração opcional com Google Gemini API para respostas avançadas
- Comandos em linguagem natural: "Gastei 50 no almoço", "Recebi 1500 de aluguel"
- Classificação automática de intenções e situações financeiras

### Machine Learning
- **Classificação automática:** Sugere categoria correta com base na descrição da transação
- **Previsão de gastos:** Estima gastos futuros com base no histórico (Random Forest)
- **Detecção de anomalias:** Alerta sobre transações suspeitas (Isolation Forest)

### Gestão Financeira
- Registro de Receitas, Despesas e Investimentos
- Metas financeiras com barras de progresso
- Relatórios em PDF e exportação CSV/JSON

### Segurança e Nuvem
- Autenticação via Google OAuth 2.0 ou E-mail/Senha
- Dados sincronizados na nuvem com Supabase (PostgreSQL)
- Rate limiting, sanitização de inputs e logs de segurança

## 🚀 Tecnologias

- **Interface:** [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) (Python)
- **Backend & Banco:** [Supabase](https://supabase.com/) (PostgreSQL + Auth)
- **Machine Learning:** Scikit-Learn (Random Forest, Naive Bayes, Isolation Forest)
- **IA Conversacional:** Google Gemini API (opcional) + RAG local
- **Autenticação:** Google Cloud Platform (OAuth 2.0)
- **Relatórios:** ReportLab (PDF), Matplotlib (gráficos)

## 📋 Pré-requisitos

Antes de começar, você precisa ter instalado:

- [Python 3.10+](https://www.python.org/downloads/)
- [Git](https://git-scm.com)
- Conta no [Supabase](https://supabase.com/) (gratuito)
- (Opcional) Projeto no [Google Cloud](https://console.cloud.google.com/) para OAuth
- (Opcional) Chave de API [Google Gemini](https://aistudio.google.com/) para chatbot avançado

## 🔧 Instalação

### 1. Clone o repositório

```bash
git clone https://github.com/DevAndreNarcizo/Fin-Assist.git
cd Fin-Assist
```

### 2. Crie e ative o ambiente virtual

```bash
# Linux/macOS
python3 -m venv venv
source venv/bin/activate

# Windows
python -m venv venv
.\venv\Scripts\activate
```

> **Nota (Debian/Ubuntu):** se falhar com "ensurepip is not available", execute antes:
> `sudo apt install python3-venv`

### 3. Instale as dependências

```bash
pip install -r requirements.txt
```

### 4. Configure as variáveis de ambiente

```bash
cp .env.example .env
```

Edite o arquivo `.env` com suas credenciais reais:

```env
# Supabase (Obrigatório)
SUPABASE_URL=sua_url_supabase_aqui
SUPABASE_ANON_KEY=sua_chave_supabase_aqui

# IA (Opcional)
GEMINI_API_KEY=sua_chave_gemini_aqui

# Porta OAuth (Padrão: 3000)
OAUTH_CALLBACK_PORT=3000
```

### 5. Configure o banco de dados

No SQL Editor do seu projeto Supabase, execute os arquivos de migração na ordem:

```
src/database/migrations/001_initial_schema.sql
src/database/migrations/002_anomaly_alerts.sql
```

## ▶️ Executando o projeto

```bash
python main.py
```

## 🏗️ Estrutura do Projeto

```
Fin-Assist/
├── main.py                          # Entry point
├── run_tests.py                     # Runner de testes
├── validate_project.py              # Validação do projeto
├── requirements.txt
├── .env.example
├── src/
│   ├── config/
│   │   ├── settings.py              # Configurações globais
│   │   ├── supabase_client.py       # Conexão Supabase
│   │   ├── chatbot_responses.json   # Respostas fallback do chatbot
│   │   ├── financial_knowledge_base.json  # Base de conhecimento RAG
│   │   └── datasets/                # Datasets de treino e avaliação ML
│   ├── controllers/
│   │   ├── auth_controller.py
│   │   ├── transaction_controller.py
│   │   ├── category_controller.py
│   │   ├── goal_controller.py
│   │   ├── ml_controller.py
│   │   └── chatbot_controller.py    # Chatbot com RAG local + Gemini
│   ├── ml/
│   │   └── models/
│   │       ├── spending_predictor.py    # Previsão de gastos (Random Forest)
│   │       ├── category_classifier.py  # Classificação de categorias (Naive Bayes)
│   │       ├── anomaly_detector.py     # Detecção de anomalias (Isolation Forest)
│   │       └── text_classifier.py      # Classificador de intenções
│   ├── utils/
│   │   ├── local_rag.py             # Pipeline RAG local
│   │   ├── chat_context.py          # Gerenciamento de contexto do chat
│   │   ├── cache.py
│   │   ├── security.py
│   │   ├── logger.py
│   │   ├── chart_generator.py
│   │   └── pdf_generator.py
│   ├── database/
│   │   └── migrations/
│   │       ├── 001_initial_schema.sql
│   │       └── 002_anomaly_alerts.sql
│   └── views/
│       ├── login_view.py
│       ├── register_view.py
│       ├── main_view.py
│       └── components/              # Componentes reutilizáveis da UI
└── tests/
    ├── test_ml_models.py
    ├── test_controllers.py
    ├── test_cache.py
    ├── test_security.py
    ├── test_validation_utils.py
    └── test_chat_context.py
```

## 🔨 Comandos Úteis

### Executar todos os testes

```bash
python run_tests.py
```

### Executar apenas testes de segurança

```bash
python run_tests.py --security
```

### Validar implementações do projeto

```bash
python validate_project.py
```

### Avaliar pipeline do chatbot RAG

```bash
python scripts/evaluate_chatbot_pipeline.py
```

## 🐛 Problemas Comuns

### Erro: `No module named 'customtkinter'`

Certifique-se de ter ativado o ambiente virtual antes de executar:

```bash
source venv/bin/activate  # Linux/macOS
.\venv\Scripts\activate   # Windows
pip install -r requirements.txt
```

### Erro de OAuth: porta em uso

Configure uma porta alternativa no `.env`:

```env
OAUTH_CALLBACK_PORT=3001
```

### Erro de conexão com Supabase

Verifique se `SUPABASE_URL` e `SUPABASE_ANON_KEY` estão corretos no `.env` e se as migrações SQL foram aplicadas.

### Chatbot sem resposta avançada

O FinBot funciona sem API externa via RAG local. Para respostas avançadas, configure `GEMINI_API_KEY` no `.env`.

## 📄 Licença

Este projeto foi desenvolvido para fins acadêmicos (TCC). Todos os direitos reservados ao autor.

## 👤 Autor

**André Luis Narcizo da Silva Junior**
- GitHub: [@DevAndreNarcizo](https://github.com/DevAndreNarcizo)
- E-mail: andre.narcizo@sysout.com.br
