"""
Database connection management for SQLite with connection pooling and context managers.
"""

import sqlite3
from pathlib import Path
from typing import Optional
from contextlib import contextmanager
import logging

from ..config import settings

logger = logging.getLogger(__name__)


class DatabaseConnection:
    """Manages database connections with proper resource cleanup."""
    
    def __init__(self, db_path: Optional[Path] = None):
        """
        Initialize database connection manager.
        
        Args:
            db_path: Path to SQLite database file. Uses settings.DB_PATH if not provided.
        """
        self.db_path = db_path or settings.DB_PATH
        self._connection: Optional[sqlite3.Connection] = None
    
    def connect(self) ->sqlite3.Connection:
        """
        Establish database connection with optimized settings.
        
        Returns:
            SQLite connection object
        """
        if self._connection is None:
            logger.debug(f"Connecting to database: {self.db_path}")
            self._connection = sqlite3.connect(str(self.db_path))
            self._connection.row_factory = sqlite3.Row  # Enable dict-like row access
            
            # Apply SQLite optimizations
            for pragma, value in settings.SQLITE_PRAGMAS.items():
                self._connection.execute(f"PRAGMA {pragma} = {value};")
        
        return self._connection
    
    def close(self):
        """Close the database connection if open."""
        if self._connection is not None:
            self._connection.close()
            self._connection = None
            logger.debug("Database connection closed")
    
    def __enter__(self):
        """Context manager entry - establish connection."""
        return self.connect()
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - close connection."""
        if exc_type is not None:
            # Rollback on exception
            if self._connection:
                self._connection.rollback()
        self.close()


@contextmanager
def get_db_connection(db_path: Optional[Path] = None):
    """
    Context manager for database connections with automatic cleanup.
    
    Args:
        db_path: Path to database file. Uses settings.DB_PATH if not provided.
    
    Yields:
        SQLite connection object
    
    Example:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM locations")
            results = cursor.fetchall()
    """
    conn = None
    try:
        db_path = db_path or settings.DB_PATH
        conn = sqlite3.connect(str(db_path))
        conn.row_factory = sqlite3.Row
        
        # Apply SQLite optimizations
        for pragma, value in settings.SQLITE_PRAGMAS.items():
            conn.execute(f"PRAGMA {pragma} = {value};")
        
        yield conn
        conn.commit()
        
    except Exception as e:
        if conn:
            conn.rollback()
        logger.error(f"Database error: {e}")
        raise
        
    finally:
        if conn:
            conn.close()


@contextmanager
def get_db_cursor(db_path: Optional[Path] = None):
    """
    Context manager for database cursor with automatic connection cleanup.
    
    Args:
        db_path: Path to database file. Uses settings.DB_PATH if not provided.
    
    Yields:
        SQLite cursor object
    
    Example:
        with get_db_cursor() as cursor:
            cursor.execute("SELECT * FROM locations")
            results = cursor.fetchall()
    """
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        try:
            yield cursor
        finally:
            cursor.close()


def execute_query(query: str, params: tuple = (), db_path: Optional[Path] = None):
    """
    Execute a single query and return results.
    
    Args:
        query: SQL query string
        params: Query parameters (for parameterized queries)
        db_path: Path to database file
    
    Returns:
        List of result rows
    
    Example:
        results = execute_query("SELECT * FROM locations WHERE state = ?", ('CA',))
    """
    with get_db_cursor(db_path) as cursor:
        cursor.execute(query, params)
        return cursor.fetchall()


def execute_many(query: str, params_list: list, db_path: Optional[Path] = None):
    """
    Execute the same query with multiple parameter sets (batch insert/update).
    
    Args:
        query: SQL query string
        params_list: List of parameter tuples
        db_path: Path to database file
    
    Returns:
        Number of rows affected
    
    Example:
        execute_many(
            "INSERT INTO locations (location_code, location_name) VALUES (?, ?)",
            [('LOC1', 'Store 1'), ('LOC2', 'Store 2')]
        )
    """
    with get_db_cursor(db_path) as cursor:
        cursor.executemany(query, params_list)
        return cursor.rowcount


def check_database_exists(db_path: Optional[Path] = None) -> bool:
    """
    Check if database file exists and has tables.
    
    Args:
        db_path: Path to database file
    
    Returns:
        True if database exists and has tables, False otherwise
    """
    db_path = db_path or settings.DB_PATH
    
    if not db_path.exists():
        return False
    
    try:
        with get_db_cursor(db_path) as cursor:
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tables = cursor.fetchall()
            return len(tables) > 0
    except Exception as e:
        logger.error(f"Error checking database: {e}")
        return False


def get_table_info(table_name: str, db_path: Optional[Path] = None) -> list:
    """
    Get schema information for a table.
    
    Args:
        table_name: Name of the table
        db_path: Path to database file
    
    Returns:
        List of column information dicts
    """
    with get_db_cursor(db_path) as cursor:
        cursor.execute(f"PRAGMA table_info({table_name});")
        return cursor.fetchall()


def get_table_count(table_name: str, db_path: Optional[Path] = None) -> int:
    """
    Get row count for a table.
    
    Args:
        table_name: Name of the table
        db_path: Path to database file
    
    Returns:
        Number of rows in the table
    """
    with get_db_cursor(db_path) as cursor:
        cursor.execute(f"SELECT COUNT(*) as count FROM {table_name};")
        result = cursor.fetchone()
        return result['count'] if result else 0
