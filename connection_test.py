import pyodbc

conn_str = (
    "DRIVER=ODBC Driver 17 for SQL Server;"
    "SERVER=localhost;"
    "DATABASE=ERPLY;"
    "UID=sa;"
    "PWD=PBI@db2025;"
)
conn = pyodbc.connect(conn_str)
cursor = conn.cursor()
cursor.execute("SELECT name FROM sys.tables")
for row in cursor.fetchall():
    print(row)
conn.close()
