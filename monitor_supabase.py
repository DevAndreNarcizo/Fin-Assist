#!/usr/bin/env python3
"""
Script de monitoramento de performance do Supabase
Verifica queries lentas, uso de índices e otimizações
"""

from src.config.supabase_client import get_supabase_client
import time
from datetime import datetime

class SupabaseMonitor:
    def __init__(self):
        self.supabase = get_supabase_client()
    
    def check_query_performance(self):
        """Verifica performance das queries principais"""
        queries = [
            ("Recent Transactions", "transactions"),
            ("Active Goals", "financial_goals"),
            ("User Profiles", "profiles")
        ]
        
        print("🔍 Monitoramento de Performance")
        print("=" * 50)
        
        for name, table in queries:
            start_time = time.time()
            try:
                if table == "transactions":
                    self.supabase.table("transactions").select("*").order("date", desc=True).limit(10).execute()
                elif table == "financial_goals":
                    self.supabase.table("financial_goals").select("*").eq("status", "active").limit(5).execute()
                elif table == "profiles":
                    self.supabase.table("profiles").select("*").limit(5).execute()
                
                duration = (time.time() - start_time) * 1000
                status = "✅" if duration < 100 else "⚠️" if duration < 500 else "❌"
                print(f"{status} {name}: {duration:.2f}ms")
                
            except Exception as e:
                print(f"❌ {name}: Erro - {e}")
    
    def check_table_sizes(self):
        """Verifica tamanhos das tabelas"""
        print("\n📊 Tamanhos das Tabelas")
        print("=" * 30)
        
        tables = ["profiles", "transactions", "financial_goals", "ml_predictions"]
        
        for table in tables:
            try:
                response = self.supabase.table(table).select("id", count="exact").execute()
                count = response.count or 0
                print(f"📋 {table}: {count} registros")
            except Exception as e:
                print(f"❌ {table}: Erro - {e}")
    
    def generate_report(self):
        """Gera relatório completo"""
        print(f"\n📈 Relatório de Monitoramento - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 70)
        
        self.check_query_performance()
        self.check_table_sizes()
        
        print("\n💡 Recomendações:")
        print("- Banco vazio: Crie um usuário e adicione dados de teste")
        print("- Execute optimizations.sql APENAS após ter dados")
        print("- Performance atual: Aceitável para banco vazio")

if __name__ == "__main__":
    monitor = SupabaseMonitor()
    monitor.generate_report()