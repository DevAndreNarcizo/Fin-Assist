"""
Script para inserir dados de transações de Abril/2025
para a conta andrenarcizo04@gmail.com

Uso: python -m scripts.insert_april_data
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.controllers.auth_controller import AuthController
from src.controllers.transaction_controller import TransactionController

# Dados de Abril 2025
RECEITAS = [
    {"category": "Salário", "amount": 2400.00, "description": "André Salário", "date": "2025-04-05"},
    {"category": "Salário", "amount": 1450.00, "description": "Rebeka Salário", "date": "2025-04-05"},
    {"category": "Alimentação", "amount": 500.00, "description": "Vale Alimentação", "subcategory": "VA", "date": "2025-04-05"},
    {"category": "Transporte", "amount": 180.00, "description": "Vale Transporte - vendo no terminal", "subcategory": "VT", "date": "2025-04-05"},
    {"category": "Freelance", "amount": 100.00, "description": "Prestação de suporte ecommerce - valor fixo mensal", "date": "2025-04-10"},
    {"category": "Vendas", "amount": 200.00, "description": "Venda do guarda-roupa", "date": "2025-04-15"},
    {"category": "Freelance", "amount": 1500.00, "description": "Freelance", "date": "2025-04-20"},
]

DESPESAS = [
    {"category": "Moradia", "amount": 1350.00, "description": "Aluguel", "subcategory": "Aluguel", "date": "2025-04-01"},
    {"category": "Moradia", "amount": 119.00, "description": "Conta de Luz", "subcategory": "Luz", "date": "2025-04-10"},
    {"category": "Moradia", "amount": 56.70, "description": "Internet", "subcategory": "Internet", "date": "2025-04-10"},
    {"category": "Telefone", "amount": 50.00, "description": "Plano celular Rebeka", "date": "2025-04-10"},
    {"category": "Cartão", "amount": 1100.00, "description": "Cartão André Nubank", "subcategory": "Nubank", "date": "2025-04-15"},
    {"category": "Veículo", "amount": 458.00, "description": "Parcela conserto do carro", "subcategory": "Conserto",
     "date": "2025-04-15", "installment_current": 5, "installment_total": 6},
    {"category": "Veículo", "amount": 104.99, "description": "Seguro de carro", "subcategory": "Seguro", "date": "2025-04-15"},
    {"category": "Pessoal", "amount": 91.40, "description": "Nicole", "date": "2025-04-10",
     "installment_current": 4, "installment_total": 6},
    {"category": "Pessoal", "amount": 359.59, "description": "André Pai", "date": "2025-04-10",
     "installment_current": 2, "installment_total": 4},
    {"category": "Pessoal", "amount": 150.00, "description": "Vô Colemar", "date": "2025-04-10"},
    {"category": "Assinatura", "amount": 9.00, "description": "Youtube Premium", "subcategory": "Streaming", "date": "2025-04-01"},
    {"category": "Veículo", "amount": 520.00, "description": "Marcos Localiza", "subcategory": "Aluguel veículo",
     "date": "2025-04-20", "installment_current": 1, "installment_total": 6},
]


def main():
    print("="*50)
    print("  Inserção de dados - Abril 2025")
    print("="*50)

    auth = AuthController()

    # Tenta login com Google (abre navegador)
    print("\nAbrindo navegador para login com Google...")
    print("Faça login com andrenarcizo04@gmail.com\n")

    result = auth.sign_in_with_google()

    if not result['success']:
        print(f"Erro de autenticação: {result.get('error')}")
        sys.exit(1)

    user = result['user']
    print(f"\nAutenticado como {user.username} ({user.email})")
    print(f"User ID: {user.id}\n")

    tc = TransactionController(user)

    success_count = 0
    error_count = 0

    print("--- Inserindo Receitas ---")
    for r in RECEITAS:
        ok = tc.add_transaction(
            type="income",
            category=r["category"],
            amount=r["amount"],
            description=r.get("description", ""),
            date=r["date"],
            subcategory=r.get("subcategory", ""),
        )
        status = "OK" if ok else "ERRO"
        if ok:
            success_count += 1
        else:
            error_count += 1
        print(f"  [{status}] {r['description']}: R${r['amount']:.2f}")

    print("\n--- Inserindo Despesas ---")
    for d in DESPESAS:
        ok = tc.add_transaction(
            type="expense",
            category=d["category"],
            amount=d["amount"],
            description=d.get("description", ""),
            date=d["date"],
            subcategory=d.get("subcategory", ""),
            installment_current=d.get("installment_current"),
            installment_total=d.get("installment_total"),
        )
        status = "OK" if ok else "ERRO"
        if ok:
            success_count += 1
        else:
            error_count += 1
        parcela = f" ({d['installment_current']}/{d['installment_total']})" if d.get('installment_current') else ""
        print(f"  [{status}] {d['description']}: R${d['amount']:.2f}{parcela}")

    # Resumo
    total_receitas = sum(r["amount"] for r in RECEITAS)
    total_despesas = sum(d["amount"] for d in DESPESAS)
    saldo = total_receitas - total_despesas

    print(f"\n{'='*50}")
    print(f"  Inseridos: {success_count} | Erros: {error_count}")
    print(f"  Total Receitas:  R${total_receitas:,.2f}")
    print(f"  Total Despesas:  R${total_despesas:,.2f}")
    print(f"  Saldo do Mês:    R${saldo:,.2f}")
    print(f"{'='*50}")


if __name__ == "__main__":
    main()
