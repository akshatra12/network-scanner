"""
logger.py - ReconX Logging Module

Provides structured logging to both the console and a rotating log file.
Ensures we don't spam the console but keep detailed records.
"""

import logging
from logging.handlers import RotatingFileHandler
import os
import sys

def setup_logger(name: str, log_dir: str = "logs", level: int = logging.INFO) -> logging.Logger:
    """
    Sets up a logger that writes to both console and a rotating file.
    
    Args:
        name: Name of the logger (usually __name__)
        log_dir: Directory to save log files
        level: Logging level (default INFO)
        
    Returns:
        logging.Logger: Configured logger instance
    """
    logger = logging.getLogger(name)
    
    # If logger already has handlers, it means it was already set up
    if logger.handlers:
        return logger
        
    logger.setLevel(level)
    
    # Create formatter
    formatter = logging.Formatter(
        fmt='%(asctime)s | %(levelname)-8s | %(module)s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # 1. Console Handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    # Simple formatter for console
    console_formatter = logging.Formatter('%(levelname)s: %(message)s')
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)
    
    # 2. File Handler (Rotating)
    try:
        os.makedirs(log_dir, exist_ok=True)
        log_file = os.path.join(log_dir, "reconx.log")
        
        # 5 MB max per file, keep 3 backups
        file_handler = RotatingFileHandler(
            log_file, maxBytes=5*1024*1024, backupCount=3, encoding='utf-8'
        )
        file_handler.setLevel(logging.DEBUG) # Always log DEBUG to file
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    except Exception as e:
        logger.warning(f"Failed to setup file logging: {e}")
        
    return logger

def get_logger(name: str) -> logging.Logger:
    """Convenience shortcut to get an existing logger."""
    return logging.getLogger(name)
