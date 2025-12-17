import pyodbc
import uuid
from flask import session
import datetime
from datetime import datetime
conn_str = (
    "DRIVER=ODBC Driver 17 for SQL Server;"
    "SERVER=localhost;"
    "DATABASE=ERPLY;"
    "UID=sa;"
    "PWD=PBI@db2025;"
)

def log_chat_to_db(question, answer, error, sql_query, status,chat_id):
    try:
        conn = pyodbc.connect(conn_str)
        cursor = conn.cursor()

        chat_id = str(uuid.uuid4())
        chat_group = session.get('group_name')
        user_id = session.get('user_id')
        username = session.get('user_name')
        session_key = session.get('erply_session_key')
        login_time_s = session.get('login_time')

        # Convert ISO string to Python datetime
        login_time = None
        if login_time_s:
            try:
                login_time = datetime.fromisoformat(login_time_s)
            except:
                login_time = None  # avoid crash
        print(f"📝 Logging chat for user {username} (ID: {user_id}), ChatID: {chat_id}")
        print(f"  session_key: {session_key}, login_time: {login_time}")
        cursor.execute("""
            INSERT INTO ChatLogs 
            (Question, Answer, Error, QuerySQL, UserID, UserName, Status, ChatID, ChatGroup, SessionKey, LoginTime)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            question,
            answer,
            error,
            sql_query,
            user_id,
            username,
            status,
            chat_id,
            chat_group,
            session_key,
            login_time
        ))
        conn.commit()
        cursor.close()
        conn.close()

        return True

    except Exception as e:
        print(f"❌ Failed to save log: {e}")
        return False


