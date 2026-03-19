import logging
import os
from pathlib import Path
from src.config.settings import LOGGING_CONFIG, BASE_DIR

class Logger:
    """Classe para gerenciar logs da aplicação"""
    
    _loggers = {}
    
    @classmethod
    def get_logger(cls, name):
        """Retorna um logger configurado"""
        if name not in cls._loggers:
            cls._loggers[name] = cls._setup_logger(name)
        return cls._loggers[name]
    
    @classmethod
    def _setup_logger(cls, name):
        """Configura um logger"""
        logger = logging.getLogger(name)
        
        # Evita duplicar handlers
        if logger.handlers:
            return logger
        
        logger.setLevel(getattr(logging, LOGGING_CONFIG['level']))
        
        # Formatter
        formatter = logging.Formatter(LOGGING_CONFIG['format'])
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
        
        # File handler
        log_file = Path(LOGGING_CONFIG['file'])
        log_file.parent.mkdir(exist_ok=True)
        
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
        
        return logger

# Loggers específicos para diferentes módulos
def get_database_logger():
    return Logger.get_logger('database')

def get_controller_logger():
    return Logger.get_logger('controller')
