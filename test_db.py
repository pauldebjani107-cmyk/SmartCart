
from db import get_db_connection

try:
    connection = get_db_connection()

    cursor = connection.cursor()

    cursor.execute("SELECT DATABASE()")
    database = cursor.fetchone()

    cursor.execute("SELECT COUNT(*) FROM users")
    total_users = cursor.fetchone()[0]

    print("MySQL connection successful!")
    print("Connected database:", database[0])
    print("Registered users:", total_users)

    cursor.close()
    connection.close()

except Exception as error:
    print("Database connection failed.")
    print("Error:", error)
