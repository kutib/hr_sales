"""
Database initialization script.
Creates all tables, indexes, triggers, and views.
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.database.schema import init_database
from src.config import settings
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(settings.LOGS_DIR / 'db_init.log')
    ]
)

logger = logging.getLogger(__name__)

def main():
    """Initialize the database"""
    try:
        logger.info("=" * 60)
        logger.info("Starting database initialization...")
        logger.info(f"Database path: {settings.DB_PATH}")
        logger.info("=" * 60)
        
        init_database()
        
        logger.info("=" * 60)
        logger.info("Database initialization completed successfully!")
        logger.info(f"Database created at: {settings.DB_PATH}")
        logger.info("=" * 60)
        logger.info("\nNext steps:")
        logger.info("1. Load location master data into locations table")
        logger.info("2. Copy .env.template to .env and configure")
        logger.info("3. Set up Google Drive API credentials if using Google Drive")
        logger.info("4. Run daily processing job")
        
    except Exception as e:
        logger.error(f"Database initialization failed: {e}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    main()
