# Fin-Assist PRO 🚀

**Fin-Assist PRO** é um assistente financeiro pessoal de desktop, moderno e inteligente, desenvolvido em Python. Ele combina uma interface elegante ("Dark Premium") com o poder da Inteligência Artificial e Machine Learning para ajudar você a gerenciar suas finanças, prever gastos e categorizar transações automaticamente.

## ✨ Funcionalidades Principais

*   **📊 Dashboard Interativo:** Visão geral do seu patrimônio, receitas, despesas e gráficos de tendência.
*   **🤖 Chatbot com IA (FinBot):** Converse com seu assistente financeiro! Peça para registrar gastos ("Gastei 50 no almoço"), receitas ou investimentos usando linguagem natural.
*   **🧠 Machine Learning Integrado:**
    *   **Classificação Automática:** Sugere a categoria correta para suas transações com base na descrição.
    *   **Previsão de Gastos:** Estima seus gastos futuros com base no histórico.
    *   **Detecção de Anomalias:** Alerta sobre transações suspeitas ou fora do padrão.
*   **💸 Gestão Completa:**
    *   Registro rápido de Receitas, Despesas e Investimentos.
    *   Sistema de Metas Financeiras com barras de progresso.
    *   Relatórios em PDF e Exportação de Dados (CSV/JSON).
*   **🔐 Segurança e Nuvem:**
    *   Autenticação via **Google** ou E-mail/Senha.
    *   Dados sincronizados na nuvem com **Supabase**.
*   **🎨 Design Premium (Black & Gold):**
    *   Interface "Dark Mode" profunda com detalhes em dourado e roxo.
    *   Telas de Login e Registro redesenhadas com layout de **Card Flutuante**.
    *   Identidade visual exclusiva com Logo e Ícones personalizados.

## 🛠️ Tecnologias Utilizadas

*   **Frontend (Desktop):** [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) (Python)
*   **Backend & Banco de Dados:** [Supabase](https://supabase.com/) (PostgreSQL + Auth)
*   **Inteligência Artificial:**
    *   Scikit-Learn (Random Forest, Naive Bayes)
    *   Google Gemini API (opcional, para inteligência conversacional avançada)
*   **Integrações:** Google Cloud Platform (OAuth 2.0)

## ⚙️ Pré-requisitos

*   Python 3.10 ou superior.
*   Conta no [Supabase](https://supabase.com/).
*   (Opcional) Conta no Google Cloud (para login Google).
*   (Opcional) Chave de API Google Gemini (para chatbot avançado).

## 🚀 Instalação e Configuração

### Instalação Automática (Recomendado)
```bash
# Clone o repositório
git clone https://seu-repositorio/fin-assist-pro.git
cd fin-assist-pro

# Execute o setup automático
python setup.py
```

### Instalação Manual

### 1. Clone o Repositório
```bash
git clone https://seu-repositorio/fin-assist-pro.git
cd fin-assist-pro
```

### 2. Crie um Ambiente Virtual
```bash
# Debian/Ubuntu: se falhar com "ensurepip is not available", instale antes:
# sudo apt install python3.12-venv
python3 -m venv venv
# Windows:
.\venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate
```

### 3. Instale as Dependências
```bash
pip install -r requirements.txt
```

### 4. Configure as Variáveis de Ambiente
```bash
# Copie o arquivo de exemplo
cp .env.example .env

# Edite o arquivo .env com suas credenciais reais
```

**⚠️ IMPORTANTE**: Configure suas credenciais reais no arquivo `.env`:

```env
# Supabase (Obrigatório)
SUPABASE_URL=sua_url_supabase_real
SUPABASE_ANON_KEY=sua_chave_supabase_real

# IA (Opcional)
GEMINI_API_KEY=sua_chave_gemini_real
```

### 5. Configuração do Banco de Dados
O sistema utiliza o Supabase. Certifique-se de aplicar as migrações SQL (encontradas em `src/database/migrations`) no SQL Editor do seu projeto Supabase para criar as tabelas necessárias (`profiles`, `transactions`, `goals`, etc.).

### 6. Execute a Aplicação
```bash
python main.py
```

## 🔒 Segurança

**ATENÇÃO**: Este projeto implementa várias camadas de segurança:

- ✅ **Validação robusta** de todas as entradas
- ✅ **Rate limiting** para prevenir ataques
- ✅ **Sanitização** contra XSS e injeção
- ✅ **Criptografia** de senhas com bcrypt
- ✅ **Variáveis de ambiente** para credenciais
- ✅ **Logs de segurança** para monitoramento

## 🧪 Testes

### Executar Todos os Testes
```bash
python run_tests.py
```

### Executar Apenas Testes de Segurança
```bash
python run_tests.py --security
```

### Validar Implementações
```bash
python validate_project.py
```

## 📊 Cobertura de Testes

- ✅ Testes de segurança (validação, sanitização, rate limiting)
- ✅ Testes de controladores (transações, autenticação)
- ✅ Testes de cache e performance
- ✅ Testes de modelos ML
- ✅ Testes de integração com Supabase

## ⚡ Performance

- ✅ **Cache inteligente** com TTL configurável
- ✅ **Queries otimizadas** com limites de resultados
- ✅ **Conexões persistentes** com health check
- ✅ **Lazy loading** de componentes pesados
- ✅ **Compressão** de dados em trânsito

## 📝 Uso do Chatbot (Comandos de Voz/Texto)

Mesmo sem a API do Gemini, o **FinBot** entende comandos simples localmente:

*   **Despesas:** "Gastei 20 no uber", "Paguei 100 na conta de luz"
*   **Receitas:** "Recebi 1500 de aluguel", "Ganhei 500 de bônus"
*   **Investimentos:** "Investi 1000 em ações", "Apliquei 500 no cdb"

O sistema identificará o valor, a descrição e categorizará automaticamente!

---
Desenvolvido com ❤️ por **André Narcizo**.
