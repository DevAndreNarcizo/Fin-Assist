-- ============================================================
-- Migration 001 - Schema inicial do Fin-Assist
-- Aplicar no Supabase SQL Editor
-- ============================================================

-- Habilita extensão de UUID (necessária para geração automática)
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ============================================================
-- Tabela: profiles
-- Armazena dados de perfil do usuário além do auth.users
-- ============================================================
CREATE TABLE IF NOT EXISTS public.profiles (
    id          UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    username    TEXT NOT NULL,
    email       TEXT NOT NULL UNIQUE,
    created_at  TIMESTAMPTZ DEFAULT NOW(),
    updated_at  TIMESTAMPTZ DEFAULT NOW()
);

-- RLS: cada usuário só vê/edita o próprio perfil
ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;

CREATE POLICY "profiles_select_own" ON public.profiles
    FOR SELECT USING (auth.uid() = id);

CREATE POLICY "profiles_insert_own" ON public.profiles
    FOR INSERT WITH CHECK (auth.uid() = id);

CREATE POLICY "profiles_update_own" ON public.profiles
    FOR UPDATE USING (auth.uid() = id);

-- ============================================================
-- Tabela: transactions
-- ============================================================
CREATE TABLE IF NOT EXISTS public.transactions (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id     UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    type        TEXT NOT NULL CHECK (type IN ('income', 'expense', 'investment')),
    category    TEXT NOT NULL,
    subcategory TEXT DEFAULT '',
    amount      NUMERIC(15, 2) NOT NULL CHECK (amount > 0),
    description TEXT DEFAULT '',
    date        DATE NOT NULL DEFAULT CURRENT_DATE,
    created_at  TIMESTAMPTZ DEFAULT NOW(),
    updated_at  TIMESTAMPTZ DEFAULT NOW()
);

-- Índices para performance
CREATE INDEX IF NOT EXISTS idx_transactions_user_id   ON public.transactions(user_id);
CREATE INDEX IF NOT EXISTS idx_transactions_date       ON public.transactions(date DESC);
CREATE INDEX IF NOT EXISTS idx_transactions_type       ON public.transactions(type);
CREATE INDEX IF NOT EXISTS idx_transactions_user_date  ON public.transactions(user_id, date DESC);

-- RLS: usuário acessa apenas suas próprias transações
ALTER TABLE public.transactions ENABLE ROW LEVEL SECURITY;

CREATE POLICY "transactions_select_own" ON public.transactions
    FOR SELECT USING (auth.uid() = user_id);

CREATE POLICY "transactions_insert_own" ON public.transactions
    FOR INSERT WITH CHECK (auth.uid() = user_id);

CREATE POLICY "transactions_update_own" ON public.transactions
    FOR UPDATE USING (auth.uid() = user_id);

CREATE POLICY "transactions_delete_own" ON public.transactions
    FOR DELETE USING (auth.uid() = user_id);

-- ============================================================
-- Tabela: financial_goals
-- ============================================================
CREATE TABLE IF NOT EXISTS public.financial_goals (
    id             UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id        UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    title          TEXT NOT NULL,
    target_amount  NUMERIC(15, 2) NOT NULL CHECK (target_amount > 0),
    current_amount NUMERIC(15, 2) NOT NULL DEFAULT 0 CHECK (current_amount >= 0),
    deadline       DATE,
    status         TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'completed', 'cancelled')),
    created_at     TIMESTAMPTZ DEFAULT NOW(),
    updated_at     TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_goals_user_id ON public.financial_goals(user_id);

ALTER TABLE public.financial_goals ENABLE ROW LEVEL SECURITY;

CREATE POLICY "goals_select_own" ON public.financial_goals
    FOR SELECT USING (auth.uid() = user_id);

CREATE POLICY "goals_insert_own" ON public.financial_goals
    FOR INSERT WITH CHECK (auth.uid() = user_id);

CREATE POLICY "goals_update_own" ON public.financial_goals
    FOR UPDATE USING (auth.uid() = user_id);

CREATE POLICY "goals_delete_own" ON public.financial_goals
    FOR DELETE USING (auth.uid() = user_id);

-- ============================================================
-- Tabela: ml_predictions
-- Histórico de previsões geradas pelos modelos ML
-- ============================================================
CREATE TABLE IF NOT EXISTS public.ml_predictions (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id         UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    prediction_type TEXT NOT NULL,
    prediction_date TIMESTAMPTZ DEFAULT NOW(),
    predicted_value NUMERIC(15, 2),
    confidence      NUMERIC(5, 4) CHECK (confidence BETWEEN 0 AND 1),
    metadata        JSONB DEFAULT '{}',
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_ml_predictions_user_id ON public.ml_predictions(user_id);
CREATE INDEX IF NOT EXISTS idx_ml_predictions_type    ON public.ml_predictions(prediction_type);

ALTER TABLE public.ml_predictions ENABLE ROW LEVEL SECURITY;

CREATE POLICY "ml_predictions_select_own" ON public.ml_predictions
    FOR SELECT USING (auth.uid() = user_id);

CREATE POLICY "ml_predictions_insert_own" ON public.ml_predictions
    FOR INSERT WITH CHECK (auth.uid() = user_id);

-- ============================================================
-- Trigger: atualiza updated_at automaticamente
-- ============================================================
CREATE OR REPLACE FUNCTION public.set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_profiles_updated_at
    BEFORE UPDATE ON public.profiles
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

CREATE TRIGGER trg_transactions_updated_at
    BEFORE UPDATE ON public.transactions
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

CREATE TRIGGER trg_goals_updated_at
    BEFORE UPDATE ON public.financial_goals
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();
