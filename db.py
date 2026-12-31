
import os
import mysql.connector
from urllib.parse import urlparse, unquote
from dotenv import load_dotenv

load_dotenv()


def get_db_connection():

    database_url = os.getenv("DATABASE_URL")

    if database_url:
        url = urlparse(database_url)

        connection = mysql.connector.connect(
            host=url.hostname,
            port=url.port or 3306,
            user=unquote(url.username or ""),
            password=unquote(url.password or ""),
            database=url.path.lstrip("/"),
        )

    else:
        connection = mysql.connector.connect(
            host=os.getenv("MYSQL_HOST", "localhost"),
            port=int(os.getenv("MYSQL_PORT", "3306")),
            user=os.getenv("MYSQL_USER"),
            password=os.getenv("MYSQL_PASSWORD"),
            database=os.getenv("MYSQL_DATABASE")
        )

    return connection
