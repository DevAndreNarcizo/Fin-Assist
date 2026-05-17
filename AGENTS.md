# AGENTS.md — Fin-Assist

> Instruções do projeto para IAs (Codex, Claude Code, Gemini CLI, OpenCode).
> Lido automaticamente a partir da raiz do projeto.

---

## 🎯 Stack

- **Desktop GUI**: Python + CustomTkinter 5.2
- **IA**: Google Generative AI (Gemini) para chatbot
- **ML**: scikit-learn, pandas, numpy, joblib
- **Backend/Database**: Supabase (via supabase-py)
- **Relatórios**: ReportLab + matplotlib
- **API REST**: FastAPI (subdiretório `api/`)
- **Search**: DuckDuckGo search
- **Segurança**: bcrypt + python-dotenv

## 📁 Estrutura do Projeto

```
src/
├── views/           → GUI views (login, register, main)
│   └── components/  → Componentes UI reutilizáveis
├── controllers/     → Business logic (auth, budget, category, chatbot, goal, ml, recurring, transaction)
├── ml/models/       → ML models (spending_predictor, category_classifier, anomaly_detector, text_classifier)
├── config/          → Settings, Supabase client, datasets, knowledge base
├── database/        → Migration runner + migrations
├── utils/           → Utilities (cache, charts, chat, security, PDF, logging)
├── models/          → Data models
└── assets/          → Icons and images
api/                 → FastAPI-based REST API
tests/               → Testes unitários
scripts/             → Scripts utilitários
docs/                → Documentação
```

## 🛠️ Comandos Principais

```bash
python main.py              # Executa o app desktop
python api/main.py          # Executa o servidor FastAPI
python -m unittest discover # Roda todos os testes
pip install -r requirements.txt
```

## 🧪 Testes

- Framework: **unittest** (stdlib Python)
- Testes em `tests/`: ML models, controllers, security, validation, cache, chatbot pipeline
- Nomeie arquivos como `test_*.py`
- Escreva testes para controllers e ML models antes de implementar mudanças

## 📐 Arquitetura

- **Desktop**: MVC-like (views/controllers/models)
- **ML**: Módulo separado em `src/ml/` com modelos treinados serializados via joblib
- **API**: FastAPI modular (routers + services)
- **Controllers** contêm a lógica de negócio — views são finas
- **Database migrations** versionadas em `src/database/migrations/`

## 🔒 Segurança

- Senhas com bcrypt (nunca hash próprio)
- Chave de API do Gemini em `.env`
- Dados sensíveis (CPF, extratos) não logados
- Supabase RLS aplicado no backend

## 📝 Convenções

- Python 3.11+ type hints em todas as funções
- Docstrings em funções não triviais com `@author André Narcizo`
- Commits: Conventional Commits em pt-BR
- Use `config.py` para settings, nunca hardcode
- Nomes de arquivo: `snake_case.py`
- Prefira pathlib sobre os.path

## 📍 Caminhos Importantes

- `src/controllers/` — lógica de negócio principal
- `src/ml/models/` — modelos ML treinados (joblib)
- `api/` — servidor REST alternativo
- `tests/` — testes unitários
- `requirements.txt` — dependências
