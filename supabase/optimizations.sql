-- Queries de otimização para Supabase
-- Execute estas queries no SQL Editor do Supabase

-- 1. Índices adicionais para performance
CREATE INDEX IF NOT EXISTS idx_transactions_user_category 
ON transactions(user_id, category);

CREATE INDEX IF NOT EXISTS idx_transactions_date_desc 
ON transactions(date DESC);

CREATE INDEX IF NOT EXISTS idx_financial_goals_deadline 
ON financial_goals(deadline) WHERE status = 'active';

-- 2. View para dashboard otimizada
CREATE OR REPLACE VIEW user_dashboard AS
SELECT 
    t.user_id,
    SUM(CASE WHEN t.type = 'income' THEN t.amount ELSE 0 END) as total_income,
    SUM(CASE WHEN t.type = 'expense' THEN t.amount ELSE 0 END) as total_expenses,
    SUM(CASE WHEN t.type = 'investment' THEN t.amount ELSE 0 END) as total_investments,
    COUNT(*) as total_transactions,
    MAX(t.date) as last_transaction_date
FROM transactions t
GROUP BY t.user_id;

-- 3. Função para calcular saldo otimizada
CREATE OR REPLACE FUNCTION get_user_balance(user_uuid UUID)
RETURNS DECIMAL AS $$
BEGIN
    RETURN (
        SELECT COALESCE(
            SUM(CASE WHEN type = 'income' THEN amount ELSE -amount END), 
            0
        )
        FROM transactions 
        WHERE user_id = user_uuid 
        AND type IN ('income', 'expense')
    );
END;
$$ LANGUAGE plpgsql;

-- 4. Trigger para atualizar metas automaticamente
CREATE OR REPLACE FUNCTION update_goal_progress()
RETURNS TRIGGER AS $$
BEGIN
    -- Atualiza progresso das metas quando há nova transação de investimento
    IF NEW.type = 'investment' THEN
        UPDATE financial_goals 
        SET current_amount = (
            SELECT COALESCE(SUM(amount), 0)
            FROM transactions 
            WHERE user_id = NEW.user_id 
            AND type = 'investment'
            AND category = (
                SELECT title FROM financial_goals 
                WHERE id = financial_goals.id
            )
        )
        WHERE user_id = NEW.user_id AND status = 'active';
    END IF;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_update_goal_progress
    AFTER INSERT OR UPDATE ON transactions
    FOR EACH ROW
    EXECUTE FUNCTION update_goal_progress();

-- 5. Política RLS mais específica
DROP POLICY IF EXISTS "Users can manage own transactions" ON transactions;
CREATE POLICY "Users can manage own transactions" ON transactions
    FOR ALL USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

-- 6. Tabela para cache de ML predictions
CREATE TABLE IF NOT EXISTS ml_predictions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES auth.users(id),
    prediction_type TEXT NOT NULL,
    prediction_date TIMESTAMPTZ DEFAULT NOW(),
    predicted_value DECIMAL(15,2),
    confidence DECIMAL(3,2),
    metadata JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_ml_predictions_user_type ON ml_predictions(user_id, prediction_type);
CREATE INDEX idx_ml_predictions_date ON ml_predictions(prediction_date DESC);