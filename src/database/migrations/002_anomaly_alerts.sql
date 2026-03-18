-- ============================================================
-- Migration 002 - Tabela de alertas de anomalias
-- ============================================================

CREATE TABLE IF NOT EXISTS public.anomaly_alerts (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id         UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    transaction_id  UUID REFERENCES public.transactions(id) ON DELETE SET NULL,
    anomaly_score   NUMERIC(6, 4) NOT NULL CHECK (anomaly_score BETWEEN 0 AND 1),
    severity        TEXT NOT NULL DEFAULT 'medium'
                        CHECK (severity IN ('low', 'medium', 'high')),
    description     TEXT DEFAULT '',
    is_reviewed     BOOLEAN DEFAULT FALSE,
    reviewed_at     TIMESTAMPTZ,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_anomaly_alerts_user_id       ON public.anomaly_alerts(user_id);
CREATE INDEX IF NOT EXISTS idx_anomaly_alerts_is_reviewed   ON public.anomaly_alerts(is_reviewed);

ALTER TABLE public.anomaly_alerts ENABLE ROW LEVEL SECURITY;

CREATE POLICY "anomaly_alerts_select_own" ON public.anomaly_alerts
    FOR SELECT USING (auth.uid() = user_id);

CREATE POLICY "anomaly_alerts_insert_own" ON public.anomaly_alerts
    FOR INSERT WITH CHECK (auth.uid() = user_id);

CREATE POLICY "anomaly_alerts_update_own" ON public.anomaly_alerts
    FOR UPDATE USING (auth.uid() = user_id);
