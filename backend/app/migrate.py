"""Create/update EcoQuiz account tables using SQLAlchemy metadata.

Set DATABASE_URL to the target MySQL database before running this command.
Back up production data and review the generated migration SQL before use.
"""
from src.database.account_store import initialize_database

if __name__ == "__main__":
    initialize_database(create_schema=True)
    print("EcoQuiz account schema is present.")
