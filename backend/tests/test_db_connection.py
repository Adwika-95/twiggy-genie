
from sqlalchemy import text
from app.database.session import engine

def test_database_connection():
    try:
        with engine.connect() as connection:
            result = connection.execute(
                text("SELECT current_database(), current_user")
            )

            database, user = result.fetchone()

            print("Database connection successful!")
            print("Database:", database)
            print("Connected user:", user)

    except Exception as error:
        print("Database connection failed!")
        print("Error:", error)

if __name__ == "__main__":
    test_database_connection()
