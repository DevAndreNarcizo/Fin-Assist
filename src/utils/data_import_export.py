import csv
import json
from datetime import datetime
from src.utils.file_dialog import save_file, open_file
from src.utils.message_utils import MessageUtils
from src.utils.date_utils import parse_iso_to_display, parse_date_display_to_iso

class DataImportExport:
    def __init__(self, transaction_controller, goal_controller, user):
        self.transaction_controller = transaction_controller
        self.goal_controller = goal_controller
        self.user = user

    def export_transactions_csv(self, parent):
        """Exporta transações para CSV"""
        filename = save_file(
            title="Salvar transações como CSV...",
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")]
        )

        if not filename:
            return False

        try:
            transactions = self.transaction_controller.get_transactions()

            with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.writer(csvfile)
                writer.writerow(['ID', 'Tipo', 'Categoria', 'Subcategoria', 'Valor', 'Descrição', 'Data', 'Parcela Atual', 'Total Parcelas'])

                for t in transactions:
                    data_display = parse_iso_to_display(t.get('date'))

                    writer.writerow([
                        t.get('id'),
                        t.get('type'),
                        t.get('category'),
                        t.get('subcategory'),
                        t.get('amount'),
                        t.get('description'),
                        data_display,
                        t.get('installment_current', ''),
                        t.get('installment_total', ''),
                    ])

            MessageUtils.show_success(parent, f"Transações exportadas para:\n{filename}")
            return True

        except Exception as e:
            MessageUtils.show_error(parent, f"Erro ao exportar transações:\n{str(e)}")
            return False

    def export_goals_csv(self, parent):
        """Exporta metas para CSV"""
        filename = save_file(
            title="Salvar metas como CSV...",
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")]
        )

        if not filename:
            return False

        try:
            goals = self.goal_controller.get_goals()

            with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.writer(csvfile)
                writer.writerow(['ID', 'Título', 'Valor Alvo', 'Valor Atual', 'Prazo', 'Status'])

                for g in goals:
                    data_display = parse_iso_to_display(g.get('deadline'))

                    writer.writerow([
                        g.get('id'),
                        g.get('title'),
                        g.get('target_amount'),
                        g.get('current_amount'),
                        data_display,
                        g.get('status')
                    ])

            MessageUtils.show_success(parent, f"Metas exportadas para:\n{filename}")
            return True

        except Exception as e:
            MessageUtils.show_error(parent, f"Erro ao exportar metas:\n{str(e)}")
            return False

    def import_transactions_csv(self, parent):
        """Importa transações de CSV"""
        filename = open_file(
            title="Selecionar arquivo CSV para importar...",
            filetypes=[("CSV files", "*.csv")]
        )

        if not filename:
            return False

        try:
            with open(filename, 'r', encoding='utf-8') as csvfile:
                reader = csv.DictReader(csvfile)
                imported_count = 0
                errors = []

                for row_num, row in enumerate(reader, start=2):
                    try:
                        data_iso = parse_date_display_to_iso(row['Data'])
                        if not data_iso:
                            raise ValueError("Formato de data inválido")

                        success = self.transaction_controller.add_transaction(
                            tipo=row['Tipo'],
                            categoria=row['Categoria'],
                            valor=float(row['Valor']),
                            descricao=row['Descrição'],
                            data=data_iso,
                            subcategoria=row['Subcategoria']
                        )

                        if success:
                            imported_count += 1
                        else:
                            errors.append(f"Linha {row_num}: Erro ao adicionar transação")

                    except Exception as e:
                        errors.append(f"Linha {row_num}: {str(e)}")

                if imported_count > 0:
                    message = f"Importadas {imported_count} transações com sucesso!"
                    if errors:
                        message += f"\n\nErros encontrados:\n" + "\n".join(errors[:5])
                        if len(errors) > 5:
                            message += f"\n... e mais {len(errors) - 5} erros"
                    MessageUtils.show_success(parent, message)
                else:
                    MessageUtils.show_error(parent, "Nenhuma transação foi importada.\n" + "\n".join(errors[:5]))

                return imported_count > 0

        except Exception as e:
            MessageUtils.show_error(parent, f"Erro ao importar transações:\n{str(e)}")
            return False

    def export_all_data_json(self, parent):
        """Exporta todos os dados para JSON"""
        filename = save_file(
            title="Salvar backup completo como JSON...",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json")]
        )

        if not filename:
            return False

        try:
            transactions = self.transaction_controller.get_transactions()
            goals = self.goal_controller.get_goals()

            data = {
                'user_id': self.user.id,
                'export_date': datetime.now().isoformat(),
                'transactions': [],
                'goals': []
            }

            for t in transactions:
                data['transactions'].append({
                    'id': t.get('id'),
                    'type': t.get('type'),
                    'category': t.get('category'),
                    'subcategory': t.get('subcategory'),
                    'amount': t.get('amount'),
                    'description': t.get('description'),
                    'date': t.get('date')
                })

            for g in goals:
                data['goals'].append({
                    'id': g.get('id'),
                    'title': g.get('title'),
                    'target_amount': g.get('target_amount'),
                    'current_amount': g.get('current_amount'),
                    'deadline': g.get('deadline'),
                    'status': g.get('status')
                })

            with open(filename, 'w', encoding='utf-8') as jsonfile:
                json.dump(data, jsonfile, indent=2, ensure_ascii=False)

            MessageUtils.show_success(parent, f"Backup completo salvo em:\n{filename}")
            return True

        except Exception as e:
            MessageUtils.show_error(parent, f"Erro ao exportar backup:\n{str(e)}")
            return False
