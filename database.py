import pymysql
from typing import List, Dict, Union
from configure import MYSQL_HOST, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DATABASE

def get_mysql_connection():
    """Create and return a MySQL connection."""
    return pymysql.connect(
        host=MYSQL_HOST,
        user=MYSQL_USER,
        password=MYSQL_PASSWORD,
        database=MYSQL_DATABASE,
        autocommit=True
    )

def execute_sql(sql: str) -> Union[List[Dict[str, Union[int, str]]], str]:
    """
    Execute any SQL command (SELECT, INSERT, UPDATE, DELETE).
    Returns results for SELECT queries, success message for others.
    """
    conn = get_mysql_connection()
    try:
        with conn.cursor(pymysql.cursors.DictCursor) as cursor:
            cursor.execute(sql)
            sql_type = sql.strip().split()[0].lower()
            
            if sql_type in ("insert", "update", "delete", "create", "drop"):
                conn.commit()
                return "✅ Query executed successfully."
            else:
                return cursor.fetchall()
    except Exception as e:
        conn.rollback()
        return f"❌ Error executing SQL: {e}"
    finally:
        conn.close()

def test_connection():
    """Verify database connectivity and list tables."""
    try:
        conn = get_mysql_connection()
        with conn.cursor() as cursor:
            cursor.execute("SHOW TABLES")
            return cursor.fetchall()
    except Exception as e:
        return str(e)
    finally:
        if 'conn' in locals():
            conn.close()
