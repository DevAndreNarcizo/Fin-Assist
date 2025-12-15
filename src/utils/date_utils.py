"""
Utilitários para conversão e formatação de datas
"""
from datetime import datetime
from typing import Optional

def parse_date_display_to_iso(date_str: str, format_str: str = '%d-%m-%Y') -> Optional[str]:
    """
    Converte data do formato de exibição (DD-MM-YYYY) para formato ISO (YYYY-MM-DD)
    
    Args:
        date_str: String da data no formato de exibição
        format_str: Formato de entrada (padrão: DD-MM-YYYY)
    
    Returns:
        String da data no formato ISO ou None se inválida
    """
    try:
        dt = datetime.strptime(date_str.strip(), format_str)
        return dt.strftime('%Y-%m-%d')
    except (ValueError, AttributeError):
        return None

def parse_iso_to_display(iso_date_str: str, format_str: str = '%d-%m-%Y') -> str:
    """
    Converte data do formato ISO (YYYY-MM-DD) para formato de exibição (DD-MM-YYYY)
    
    Args:
        iso_date_str: String da data no formato ISO (pode incluir hora)
        format_str: Formato de saída (padrão: DD-MM-YYYY)
    
    Returns:
        String da data no formato de exibição ou string original se erro
    """
    try:
        # Tenta com hora completa primeiro
        try:
            dt = datetime.strptime(iso_date_str[:19], '%Y-%m-%d %H:%M:%S')
        except ValueError:
            # Tenta só com data
            dt = datetime.strptime(iso_date_str[:10], '%Y-%m-%d')
        
        return dt.strftime(format_str)
    except (ValueError, AttributeError):
        # Retorna a data original se não conseguir converter
        return iso_date_str[:10] if iso_date_str else ''

def is_valid_date_format(date_str: str, format_str: str = '%d-%m-%Y') -> bool:
    """
    Valida se a string está no formato de data esperado
    
    Args:
        date_str: String da data para validar
        format_str: Formato esperado
    
    Returns:
        True se válida, False caso contrário
    """
    try:
        datetime.strptime(date_str.strip(), format_str)
        return True
    except (ValueError, AttributeError):
        return False

def get_current_date_display(format_str: str = '%d-%m-%Y') -> str:
    """
    Retorna a data atual no formato de exibição
    
    Args:
        format_str: Formato desejado
    
    Returns:
        String da data atual formatada
    """
    return datetime.now().strftime(format_str)

def get_current_date_iso() -> str:
    """
    Retorna a data atual no formato ISO
    
    Returns:
        String da data atual no formato YYYY-MM-DD
    """
    return datetime.now().strftime('%Y-%m-%d')

