from vanna.chromadb import ChromaDB_VectorStore
from vanna.google.gemini_chat import GoogleGeminiChat
from flask import Flask, render_template, render_template_string, request, jsonify, session, send_file
from flask_session import Session
from question_templates import QUESTION_TEMPLATES
import requests
import os
import json
from datetime import datetime, timedelta
from functools import wraps
import pandas as pd
import traceback
import uuid

from logging_config import setup_logging
from model import smart_format,clean_gmt_and_time ,convert_datetime_to_isoformat
from flaskLogger import log_chat_to_db
from prompt import initial_prompt
from config import model_config,gemini_keys


class DateTimeEncoder(json.JSONEncoder):
    def default(self, obj): # type: ignore
        if isinstance(obj, datetime):
            return obj.isoformat()
        return super().default(obj)

logger = setup_logging()


GEMINI_API_KEY = "AIzaSyADj3EBJ3upeDjlhnfLB6-3uEfoaLGPyug"
GEMINI_MODEL = "gemini-2.5-flash"
config = {'api_key': GEMINI_API_KEY, 'model_name': GEMINI_MODEL,'initial_prompt': initial_prompt}
os.environ["GEMINI_API_KEY"] = GEMINI_API_KEY

class MyVanna(ChromaDB_VectorStore, GoogleGeminiChat):
    def __init__(self, config=config):
        ChromaDB_VectorStore.__init__(self, config=config)
        GoogleGeminiChat.__init__(self, config=config)


vn = MyVanna(config=config)
vn.config['allow_llm_to_see_data'] = True
vn.config['auto_fix_sql'] = True
conn_str = (
    "DRIVER=ODBC Driver 17 for SQL Server;"
    "SERVER=localhost;"
    "DATABASE=ERPLY;"
    "UID=sa;"
    "PWD=PBI@db2025;"
)
vn.connect_to_mssql(odbc_conn_str=conn_str)

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('FLASK_SECRET_KEY', 'dev-secret-key-change-me')
app.config['SESSION_TYPE'] = 'filesystem'
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=1)
Session(app)

ERPLY_CLIENT_CODE = '467400'
ALLOWED_LOG_VIEWERS = ['fivver002', 'SBM', 'rmanly']

import pyodbc
from contextlib import contextmanager

# Database connection setup
DB_CONFIG = {
    'DRIVER': 'ODBC Driver 17 for SQL Server',
    'SERVER': 'localhost',
    'DATABASE': 'ERPLY',
    'UID': 'sa',
    'PWD': 'PBI@db2025',
}

def get_db_connection():
    """Create a new database connection"""
    conn_str = (
        f"DRIVER={DB_CONFIG['DRIVER']};"
        f"SERVER={DB_CONFIG['SERVER']};"
        f"DATABASE={DB_CONFIG['DATABASE']};"
        f"UID={DB_CONFIG['UID']};"
        f"PWD={DB_CONFIG['PWD']};"
    )
    return pyodbc.connect(conn_str)

@contextmanager
def get_db_cursor():
    """Context manager for database cursor"""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        yield cursor
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        cursor.close()
        conn.close()

class ChatDatabaseManager:
    """Manages chat operations in new database tables"""
    
    @staticmethod
    def init_tables():
        """Initialize chat tables if they don't exist"""
        try:
            with get_db_cursor() as cursor:
                # Create Chats table
                create_chats_sql = """
                    IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='Chats' and xtype='U')
                    CREATE TABLE Chats (
                        ChatID NVARCHAR(MAX) PRIMARY KEY,
                        UserID INT NOT NULL,
                        UserName NVARCHAR(MAX) NOT NULL,
                        ChatName NVARCHAR(MAX) NOT NULL,
                        Status NVARCHAR(50) DEFAULT 'active',
                        CreatedAt DATETIME DEFAULT GETDATE(),
                        UpdatedAt DATETIME DEFAULT GETDATE()
                    )
                """
                
                # Create ChatMessages table
                create_messages_sql = """
                    IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='ChatMessages' and xtype='U')
                    CREATE TABLE ChatMessages (
                        MessageID INT PRIMARY KEY IDENTITY(1,1),
                        ChatID NVARCHAR(MAX) NOT NULL,
                        Question NVARCHAR(MAX),
                        Answer NVARCHAR(MAX),
                        QuerySQL NVARCHAR(MAX),
                        Status NVARCHAR(50),
                        CreatedAt DATETIME DEFAULT GETDATE(),
                        FOREIGN KEY (ChatID) REFERENCES Chats(ChatID)
                    )
                """
                
                cursor.execute(create_chats_sql)
                cursor.execute(create_messages_sql)
                print("✅ Chat tables initialized")
        except Exception as e:
            print(f"⚠️ Table initialization note: {str(e)}")
    
    @staticmethod
    def create_chat(user_id, user_name, chat_name=None):
        """Create a new chat session"""
        try:
            chat_id = str(uuid.uuid4())
            if not chat_name:
                chat_name = f"Chat {datetime.now().strftime('%Y-%m-%d %H:%M')}"
            
            # Escape single quotes
            safe_name = chat_name.replace("'", "''")
            safe_user = user_name.replace("'", "''")
            
            with get_db_cursor() as cursor:
                sql = f"""
                    INSERT INTO Chats (ChatID, UserID, UserName, ChatName, Status, CreatedAt, UpdatedAt)
                    VALUES ('{chat_id}', {user_id}, '{safe_user}', '{safe_name}', 'active', GETDATE(), GETDATE())
                """
                cursor.execute(sql)
            
            print(f"✅ Created new chat {chat_id} for user {user_name}")
            return {'success': True, 'chat_id': chat_id, 'chat_name': chat_name}
        except Exception as e:
            print(f"❌ Error creating chat: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    @staticmethod
    def get_user_chats(user_id):
        """Retrieve all chats for a user with better metadata"""
        try:
            sql = f"""
                SELECT 
                    ChatID, 
                    ChatName, 
                    (SELECT MAX(CreatedAt) FROM ChatMessages WHERE ChatID = Chats.ChatID) as LastMessageTime,
                    (SELECT COUNT(*) FROM ChatMessages WHERE ChatID = Chats.ChatID) as MessageCount,
                    CreatedAt,
                    Status
                FROM Chats
                WHERE UserID = {user_id}
                ORDER BY UpdatedAt DESC
            """
            
            with get_db_cursor() as cursor:
                cursor.execute(sql)
                rows = cursor.fetchall()
                columns = [description[0] for description in cursor.description]
            
            chats = []
            for row in rows:
                row_dict = dict(zip(columns, row))
                chats.append({
                    'id': row_dict['ChatID'],
                    'title': row_dict['ChatName'],
                    'url': f'/chat/{row_dict["ChatID"]}',
                    'lastMessageTime': row_dict['LastMessageTime'].isoformat() if row_dict['LastMessageTime'] else row_dict['CreatedAt'].isoformat(),
                    'messageCount': int(row_dict['MessageCount']) if row_dict['MessageCount'] else 0,
                    'createdAt': row_dict['CreatedAt'].isoformat()
                })
            
            print(f"✅ Retrieved {len(chats)} chats for user {user_id}")
            return {'success': True, 'chats': chats}
        except Exception as e:
            print(f"❌ Error retrieving chats: {str(e)}")
            return {'success': False, 'error': str(e)}

    @staticmethod
    def get_chat_info(chat_id):
        """Get chat information"""
        try:
            sql = f"""
                SELECT ChatID, ChatName, UserID, Status, CreatedAt
                FROM Chats
                WHERE ChatID = '{chat_id}'
            """
            
            with get_db_cursor() as cursor:
                cursor.execute(sql)
                row = cursor.fetchone()
                
                if not row:
                    return {'success': False, 'error': 'Chat not found'}
                
                columns = [description[0] for description in cursor.description]
                row_dict = dict(zip(columns, row))
            
            return {
                'success': True,
                'chat_id': row_dict['ChatID'],
                'chat_name': row_dict['ChatName'],
                'user_id': row_dict['UserID'],
                'status': row_dict['Status'],
                'created_at': row_dict['CreatedAt'].isoformat() if row_dict['CreatedAt'] else None
            }
        except Exception as e:
            print(f"❌ Error getting chat info: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    @staticmethod
    def get_chat_messages(chat_id):
        """Retrieve all messages in a chat with better formatting"""
        try:
            sql = f"""
                SELECT MessageID, Question, Answer, QuerySQL, CreatedAt, Status
                FROM ChatMessages
                WHERE ChatID = '{chat_id}'
                ORDER BY MessageID ASC
            """
            
            with get_db_cursor() as cursor:
                cursor.execute(sql)
                rows = cursor.fetchall()
                columns = [description[0] for description in cursor.description]
            
            messages = []
            for row in rows:
                row_dict = dict(zip(columns, row))
                
                # Parse answer if it's JSON
                answer = row_dict['Answer']
                if answer:
                    try:
                        answer = json.loads(answer)
                    except (json.JSONDecodeError, TypeError):
                        pass
                
                messages.append({
                    'id': row_dict['MessageID'],
                    'question': row_dict['Question'],
                    'answer': answer,
                    'sql': row_dict['QuerySQL'],
                    'timestamp': row_dict['CreatedAt'].isoformat() if row_dict['CreatedAt'] else None,
                    'status': row_dict['Status']
                })
            
            return {'success': True, 'messages': messages}
        except Exception as e:
            print(f"❌ Error retrieving messages: {str(e)}")
            return {'success': False, 'error': str(e)}

    @staticmethod
    def add_message(chat_id, question, answer, sql_query, status):
        """Add a message to a chat"""
        try:
            # Escape single quotes
            safe_question = question.replace("'", "''")
            safe_answer = answer.replace("'", "''") if answer else None
            safe_sql = sql_query.replace("'", "''") if sql_query else None
            
            with get_db_cursor() as cursor:
                if safe_answer and safe_sql:
                    sql = f"""
                        INSERT INTO ChatMessages (ChatID, Question, Answer, QuerySQL, Status, CreatedAt)
                        VALUES ('{chat_id}', '{safe_question}', '{safe_answer}', '{safe_sql}', '{status}', GETDATE())
                    """
                else:
                    sql = f"""
                        INSERT INTO ChatMessages (ChatID, Question, Answer, QuerySQL, Status, CreatedAt)
                        VALUES ('{chat_id}', '{safe_question}', NULL, NULL, '{status}', GETDATE())
                    """
                
                cursor.execute(sql)
                
                # Update chat UpdatedAt
                update_sql = f"UPDATE Chats SET UpdatedAt = GETDATE() WHERE ChatID = '{chat_id}'"
                cursor.execute(update_sql)
            
            print(f"✅ Added message to chat {chat_id}")
            return {'success': True}
        except Exception as e:
            print(f"❌ Error adding message: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    @staticmethod
    def delete_chat(chat_id):
        """Delete a chat and all its messages"""
        try:
            with get_db_cursor() as cursor:
                # Delete messages first
                delete_messages_sql = f"DELETE FROM ChatMessages WHERE ChatID = '{chat_id}'"
                cursor.execute(delete_messages_sql)
                
                # Delete chat
                delete_chat_sql = f"DELETE FROM Chats WHERE ChatID = '{chat_id}'"
                cursor.execute(delete_chat_sql)
            
            print(f"✅ Deleted chat {chat_id}")
            return {'success': True}
        except Exception as e:
            print(f"❌ Error deleting chat: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    @staticmethod
    def update_chat_name(chat_id, new_name):
        """Update chat name"""
        try:
            # Escape single quotes
            safe_name = new_name.replace("'", "''")
            
            with get_db_cursor() as cursor:
                sql = f"UPDATE Chats SET ChatName = '{safe_name}', UpdatedAt = GETDATE() WHERE ChatID = '{chat_id}'"
                cursor.execute(sql)
            
            print(f"✅ Updated chat {chat_id} name to {new_name}")
            return {'success': True}
        except Exception as e:
            print(f"❌ Error updating chat name: {str(e)}")
            return {'success': False, 'error': str(e)}
        
    @staticmethod
    def get_chat_messages(chat_id):
        """Retrieve all messages in a chat with better formatting"""
        try:
            sql = f"""
                SELECT MessageID, Question, Answer, QuerySQL, CreatedAt, Status
                FROM ChatMessages
                WHERE ChatID = '{chat_id}'
                ORDER BY MessageID ASC
            """
            
            with get_db_cursor() as cursor:
                cursor.execute(sql)
                rows = cursor.fetchall()
                columns = [description[0] for description in cursor.description]
            
            messages = []
            for row in rows:
                row_dict = dict(zip(columns, row))
                
                # Parse answer if it's JSON
                answer = row_dict['Answer']
                if answer:
                    try:
                        answer = json.loads(answer)
                    except (json.JSONDecodeError, TypeError):
                        pass
                
                messages.append({
                    'id': row_dict['MessageID'],
                    'question': row_dict['Question'],
                    'answer': answer,
                    'sql': row_dict['QuerySQL'],
                    'timestamp': row_dict['CreatedAt'].isoformat() if row_dict['CreatedAt'] else None,
                    'status': row_dict['Status']
                })
            
            return {'success': True, 'messages': messages}
        except Exception as e:
            print(f"❌ Error retrieving messages: {str(e)}")
            return {'success': False, 'error': str(e)}
        
    @staticmethod
    def create_chat_in_db(user_id, user_name, chat_id, chat_name=None):
        """Create chat in database (called on first message) - ONLY saves if not exists"""
        try:
            if not chat_name:
                chat_name = f"Chat {datetime.now().strftime('%Y-%m-%d %H:%M')}"
            
            safe_name = chat_name.replace("'", "''")
            safe_user = user_name.replace("'", "''")
            
            # Check if chat already exists
            check_sql = f"SELECT ChatID FROM Chats WHERE ChatID = '{chat_id}'"
            with get_db_cursor() as cursor:
                cursor.execute(check_sql)
                if cursor.fetchone():
                    print(f"⚠️ Chat {chat_id} already exists in DB")
                    return {'success': True, 'chat_id': chat_id, 'message': 'Chat already exists'}
            
            # Create new chat only if it doesn't exist
            with get_db_cursor() as cursor:
                sql = f"""
                    INSERT INTO Chats (ChatID, UserID, UserName, ChatName, Status, CreatedAt, UpdatedAt)
                    VALUES ('{chat_id}', {user_id}, '{safe_user}', '{safe_name}', 'active', GETDATE(), GETDATE())
                """
                cursor.execute(sql)
            
            print(f"✅ Created chat in DB: {chat_id}")
            return {'success': True, 'chat_id': chat_id, 'message': 'Chat created'}
        except Exception as e:
            print(f"❌ Error creating chat in DB: {str(e)}")
            return {'success': False, 'error': str(e)}


    @staticmethod
    def get_user_chats_search(user_id, search_query=''):
        """Search chats by name for a user"""
        try:
            search_term = search_query.replace("'", "''")
            sql = f"""
                SELECT 
                    ChatID, 
                    ChatName, 
                    (SELECT MAX(CreatedAt) FROM ChatMessages WHERE ChatID = Chats.ChatID) as LastMessageTime,
                    (SELECT COUNT(*) FROM ChatMessages WHERE ChatID = Chats.ChatID) as MessageCount,
                    CreatedAt
                FROM Chats
                WHERE UserID = {user_id} AND ChatName LIKE '%{search_term}%'
                ORDER BY UpdatedAt DESC
            """
            
            with get_db_cursor() as cursor:
                cursor.execute(sql)
                rows = cursor.fetchall()
                columns = [description[0] for description in cursor.description]
            
            chats = []
            for row in rows:
                row_dict = dict(zip(columns, row))
                chats.append({
                    'id': row_dict['ChatID'],
                    'title': row_dict['ChatName'],
                    'url': f'/chat/{row_dict["ChatID"]}',
                    'lastMessageTime': row_dict['LastMessageTime'].isoformat() if row_dict['LastMessageTime'] else row_dict['CreatedAt'].isoformat(),
                    'messageCount': int(row_dict['MessageCount']) if row_dict['MessageCount'] else 0
                })
            
            return {'success': True, 'chats': chats}
        except Exception as e:
            print(f"❌ Error searching chats: {str(e)}")
            return {'success': False, 'error': str(e)}

class ErplyAuthManager:
    @staticmethod
    def verify_user(username, password):
        try:
            url = f"https://{ERPLY_CLIENT_CODE}.erply.com/api"
            payload = {
                "clientCode": ERPLY_CLIENT_CODE,
                "username": username,
                "password": password,
                "request": "verifyUser",
                "sessionLength": 86400
            }
            
            response = requests.get(url, params=payload, timeout=10)
            print("🔐 Erply Auth Response:", response.status_code, response.text[:200])
            
            if response.status_code == 200:
                data = response.json()
                if data["status"].get('responseStatus') == 'ok':
                    return {
                        'success': True,
                        'sessionKey': data['records'][0]['sessionKey'],
                        'userID': data['records'][0]['userID'],
                        'userName': data['records'][0]['userName'],
                        'employeeID': data['records'][0].get('employeeID'),
                        'groupID': data['records'][0].get('groupID'),
                        'groupName': data['records'][0].get('groupName'),
                        'sessionLength': data['records'][0].get('sessionLength', 3600)
                    }
                else:
                    logger.info(f"Erply auth attempt for user {username} returned status {response.status_code}")
                    return {'success': False, 'error': f'Auth failed: {data["status"].get("errorCode")}'}
            else:
                return {'success': False, 'error': 'Service unavailable'}
        except Exception as e:
            print(f"❌ Auth error: {str(e)}")
            return {'success': False, 'error': f'Auth error: {str(e)}'}

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'erply_session_key' not in session or 'user_id' not in session:
            print("❌ Unauthorized access attempt")
            return jsonify({'success': False, 'error': 'Unauthorized - please login'}), 401
        return f(*args, **kwargs)
    return decorated_function

def logs_access_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'success': False, 'error': 'Unauthorized - please login'}), 401
        
        user_name = session.get('user_name', '').lower()
        if user_name not in ALLOWED_LOG_VIEWERS:
            return jsonify({'success': False, 'error': 'Access denied - insufficient permissions'}), 403
        
        return f(*args, **kwargs)
    return decorated_function

@app.route('/')
def index():
    if 'user_id' in session:
        return render_template('dashboard.html')
    else:
        return render_template('login.html')

@app.route('/chat', defaults={'chat_id': None})
@app.route('/chat/<chat_id>')
def chat(chat_id):
    """Customized Vanna chat interface with login requirement"""
    if 'user_id' not in session:
        return render_template('login.html')
    
    # Validate chat_id format (UUID)
    if chat_id:
        try:
            import uuid
            uuid.UUID(chat_id)
        except (ValueError, AttributeError):
            return render_template('404.html'), 404
    
    user_info = {
        'user_id': session.get('user_id'),
        'user_name': session.get('user_name'),
        'group_name': session.get('group_name'),
        'chat_id': chat_id
    }
    
    return render_template('chat.html', user_info=json.dumps(user_info))

@app.route('/logs')
def logs():
    """Logs viewer page with authentication"""
    if 'user_id' not in session:
        return render_template('login.html')
    
    user_name = session.get('user_name', '').lower()
    if user_name not in ALLOWED_LOG_VIEWERS:
        return render_template('logs_access_denied.html'), 403
    
    return render_template('logs.html')

@app.route('/api/auth/login', methods=['POST'])
def login():
    data = request.json
    username = data.get('username', '').strip()
    password = data.get('password', '').strip()
    
    print(f"🔐 Login attempt for user: {username}")
    
    if not username or not password:
        return jsonify({'success': False, 'error': 'Username and password required'}), 400
    
    auth_result = ErplyAuthManager.verify_user(username, password)
    
    if auth_result['success']:
        session.permanent = True
        session['user_id'] = auth_result['userID']
        session['user_name'] = auth_result['userName']
        session['employee_id'] = auth_result.get('employeeID')
        session['group_id'] = auth_result.get('groupID')
        session['group_name'] = auth_result.get('groupName')
        session['erply_session_key'] = auth_result['sessionKey']
        session['login_time'] = datetime.now().isoformat()
        
        print(f"✅ Login successful for user: {username}")
        
        return jsonify({
            'success': True,
            'user': {
                'id': auth_result['userID'],
                'name': auth_result['userName'],
                'groupName': auth_result.get('groupName', 'N/A')
            }
        })
    else:
        print(f"❌ Login failed for user {username}: {auth_result['error']}")
        return jsonify({'success': False, 'error': auth_result['error']}), 401
    
@app.route('/api/data/last-refresh', methods=['GET'])
@login_required
def get_last_refresh_date():
    """Get the last data refresh date from most recent document"""
    try:
        print("📅 Fetching last data refresh date...")
        
        # Check last SalesDocument date
        sales_sql = """
            SELECT TOP 1 
                date as LastRefreshDate
            FROM SalesDocuments
            WHERE date IS NOT NULL
            ORDER BY date DESC
        """
        
        # Check last PurchaseDocument date
        purchase_sql = """
            SELECT TOP 1 
                date as LastRefreshDate
            FROM PurchaseDocuments
            WHERE date IS NOT NULL
            ORDER BY date DESC
        """
        
        try:
            df_sales = vn.run_sql(sales_sql)
            sales_date = df_sales['LastRefreshDate'].iloc[0] if len(df_sales) > 0 else None
        except:
            sales_date = None
        
        try:
            df_purchase = vn.run_sql(purchase_sql)
            purchase_date = df_purchase['LastRefreshDate'].iloc[0] if len(df_purchase) > 0 else None
        except:
            purchase_date = None
        
        # Get the most recent date
        last_refresh = None
        if sales_date and purchase_date:
            last_refresh = max(sales_date, purchase_date)
        elif sales_date:
            last_refresh = sales_date
        elif purchase_date:
            last_refresh = purchase_date
        
        # Convert to ISO format if it's a datetime/date object
        if last_refresh:
            if isinstance(last_refresh, (pd.Timestamp, datetime)):
                last_refresh = last_refresh.isoformat()
            else:
                last_refresh = str(last_refresh)
        
        print(f"✅ Last refresh date: {last_refresh}")
        
        return jsonify({
            'success': True,
            'lastRefreshDate': last_refresh,
            'formattedDate': datetime.fromisoformat(last_refresh).strftime('%B %d, %Y at %I:%M %p') if last_refresh else 'N/A'
        })
        
    except Exception as e:
        error_msg = str(e)
        print(f"❌ Error fetching last refresh date: {error_msg}")
        logger.error(f"Error fetching last refresh date: {error_msg}", exc_info=True)
        return jsonify({
            'success': False,
            'error': 'Failed to fetch refresh date',
            'lastRefreshDate': None
        }), 500

@app.route('/api/auth/logout', methods=['POST'])
def logout():
    username = session.get('user_name', 'Unknown')
    session.clear()
    print(f"👋 User logged out: {username}")
    return jsonify({'success': True, 'message': 'Logged out successfully'})

@app.route('/api/auth/status', methods=['GET'])
@login_required
def auth_status():
    return jsonify({
        'success': True,
        'authenticated': True,
        'user': {
            'id': session.get('user_id'),
            'name': session.get('user_name'),
            'groupName': session.get('group_name'),
            'loginTime': session.get('login_time')
        }
    })

# Chat Management Endpoints
@app.route('/api/chats/create', methods=['POST'])
@login_required
def create_chat():
    """Create a new temporary chat (NOT saved to DB yet)"""
    try:
        # Just generate a chat_id without saving to database
        chat_id = str(uuid.uuid4())
        
        print(f"✨ Generated temporary chat ID: {chat_id}")
        print(f"💾 Chat will be saved to DB on first message")
        
        return jsonify({
            'success': True,
            'chat_id': chat_id,
            'message': 'Chat created (will save on first message)'
        })
    except Exception as e:
        logger.error(f"Error creating chat: {str(e)}", exc_info=True)
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/chats/list', methods=['GET'])
@login_required
def list_chats():
    """List all chats for current user"""
    try:
        result = ChatDatabaseManager.get_user_chats(session.get('user_id'))
        return jsonify(result)
    except Exception as e:
        logger.error(f"Error listing chats: {str(e)}", exc_info=True)
        return jsonify({'success': False, 'error': str(e)}), 500
    
@app.route('/api/chats/search', methods=['GET'])
@login_required
def search_chats():
    """Search chats by name"""
    try:
        query = request.args.get('q', '').strip()
        result = ChatDatabaseManager.get_user_chats_search(session.get('user_id'), query)
        return jsonify(result)
    except Exception as e:
        logger.error(f"Error searching chats: {str(e)}", exc_info=True)
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/chats/latest', methods=['GET'])
@login_required
def get_latest_chat():
    """Get the latest chat for user"""
    try:
        result = ChatDatabaseManager.get_user_chats(session.get('user_id'))
        
        if result['success'] and result['chats']:
            latest_chat = result['chats'][0]
            return jsonify({
                'success': True,
                'chat_id': latest_chat['id'],
                'url': latest_chat['url']
            })
        else:
            return jsonify({'success': False, 'error': 'No chats found'}), 404
    except Exception as e:
        logger.error(f"Error getting latest chat: {str(e)}", exc_info=True)
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/chats/<chat_id>/messages', methods=['GET'])
@login_required
def get_chat_messages(chat_id):
    """Get all messages in a chat"""
    try:
        result = ChatDatabaseManager.get_chat_messages(chat_id)
        return jsonify(result)
    except Exception as e:
        logger.error(f"Error retrieving messages: {str(e)}", exc_info=True)
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/chats/<chat_id>/delete', methods=['POST'])
@login_required
def delete_chat(chat_id):
    """Delete a chat"""
    try:
        result = ChatDatabaseManager.delete_chat(chat_id)
        return jsonify(result)
    except Exception as e:
        logger.error(f"Error deleting chat: {str(e)}", exc_info=True)
        return jsonify({'success': False, 'error': str(e)}), 500
    
@app.route('/api/chats/<chat_id>/info', methods=['GET'])
@login_required
def get_chat_details(chat_id):
    """Get detailed information about a specific chat"""
    try:
        print(f"📂 Fetching chat details for: {chat_id}")
        print(f"👤 User ID: {session.get('user_id')}")
        
        chat_info = ChatDatabaseManager.get_chat_info(chat_id)
        
        if not chat_info['success']:
            print(f"❌ Chat not found: {chat_id}")
            return jsonify({'success': False, 'error': 'Chat not found'}), 404
        
        # Verify user owns this chat
        if int(chat_info['user_id']) != int(session.get('user_id')):
            print(f"❌ Unauthorized: User {session.get('user_id')} trying to access chat owned by {chat_info['user_id']}")
            return jsonify({'success': False, 'error': 'Unauthorized'}), 403
        
        messages_result = ChatDatabaseManager.get_chat_messages(chat_id)
        
        if not messages_result['success']:
            print(f"⚠️ Could not load messages: {messages_result['error']}")
            messages = []
        else:
            messages = messages_result.get('messages', [])
        
        print(f"✅ Chat loaded with {len(messages)} messages")
        
        return jsonify({
            'success': True,
            'chat': {
                'id': chat_info['chat_id'],
                'name': chat_info['chat_name'],
                'created_at': chat_info['created_at'],
                'status': chat_info['status'],
                'messages': messages
            }
        })
    except Exception as e:
        print(f"❌ Error getting chat details: {str(e)}")
        logger.error(f"Error getting chat details: {str(e)}", exc_info=True)
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/chats/<chat_id>/rename', methods=['POST'])
@login_required
def rename_chat(chat_id):
    """Rename a chat"""
    try:
        data = request.json
        new_name = data.get('name', '').strip()
        
        if not new_name:
            return jsonify({'success': False, 'error': 'Name required'}), 400
        
        result = ChatDatabaseManager.update_chat_name(chat_id, new_name)
        return jsonify(result)
    except Exception as e:
        logger.error(f"Error renaming chat: {str(e)}", exc_info=True)
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/ask', methods=['POST'])
@login_required
def ask_question():
    data = request.json
    question = data.get('question')
    chart_type = data.get('chart_type', 'auto')
    chat_id = data.get('chat_id')
    
    print(f"📊 Processing question: {question}")
    print(f"📈 Chart type requested: {chart_type}")
    print(f"💬 Chat ID: {chat_id}")
    logger.info(f"Processing question: {question}")
    logger.info(f"Chart type requested: {chart_type}")
    
    try:
        print("🔄 Generating SQL...")
        sql = vn.generate_sql(question, True)
        print(f"✅ SQL Generated:\n{sql}\n")
        logger.info(f"SQL Generated:\n{sql}\n")
        
        print("🔄 Executing SQL...")
        df = vn.run_sql(sql)
        df = smart_format(df)
        df = clean_gmt_and_time(df)
        df = convert_datetime_to_isoformat(df)
        print(f"✅ Query returned {len(df)} rows")
        logger.info(f"Query returned {len(df)} rows")
        
        result_data = df.to_dict('records')
        columns = df.columns.tolist()
        
        ChatDatabaseManager.add_message(
            chat_id=chat_id,
            question=question,
            answer=json.dumps(result_data),
            sql_query=sql,
            status="success"
        )
        print(f"📋 Columns: {columns}")
        logger.info(f"Columns: {columns}")
        
        if chart_type == 'auto':
            chart_type = suggest_chart_type(df)
            print(f"🎯 Auto-detected chart type: {chart_type}")
        
        response = {
            'success': True,
            'sql': sql,
            'data': result_data,
            'columns': columns,
            'chart_type': chart_type,
            'row_count': len(df)
        }
        
        print(f"✅ Sending response with {len(result_data)} rows")
        logger.info(f"Sending response with {len(result_data)} rows")
        return jsonify(response)
        
    except Exception as e:
        error_msg = str(e)
        ChatDatabaseManager.add_message(
            chat_id=chat_id,
            question=question,
            answer=None,
            sql_query=None,
            status="error"
        )
        print(f"❌ Error in ask_question: {error_msg}")
        logger.error(f"Question: {question}")
        logger.error(f"Error in ask_question: {error_msg}", exc_info=True)
        traceback.print_exc()
        
        return jsonify({
            'success': False,
            'error': "The AI couldn't handle this question. Don't worry — the error has been logged and our developer team is already looking into it."
        }), 500

@app.route('/api/vanna/chat', methods=['POST'])
@login_required
def vanna_chat():
    """Endpoint for Vanna chat - saves chat on first message"""
    data = request.json
    question = data.get('question')
    chat_id = data.get('chat_id')
    sql = None
    result_data = None
    
    try:
        if not question:
            return jsonify({'success': False, 'error': 'Question required'}), 400
        
        print(f"🤖 Vanna Chat - Question from {session.get('user_name')}: {question}")
        
        # SAVE CHAT TO DB ON FIRST MESSAGE
        chat_info = ChatDatabaseManager.get_chat_info(chat_id)
        if not chat_info['success']:
            # Chat doesn't exist yet - create it now
            print(f"💾 First message - creating chat in DB")
            create_result = ChatDatabaseManager.create_chat_in_db(
                session.get('user_id'),
                session.get('user_name'),
                chat_id
            )
            if not create_result['success']:
                return jsonify({'success': False, 'error': 'Failed to create chat'}), 500
        
        # Generate SQL from question
        sql = vn.generate_sql(question, True)
        print(f"✅ SQL Generated:\n{sql}\n")
        
        # Execute SQL
        df = vn.run_sql(sql)
        df = smart_format(df)
        df = clean_gmt_and_time(df)
        df = convert_datetime_to_isoformat(df)
        
        print(f"✅ Query returned {len(df)} rows")
        
        # Generate AI response summary
        response_text = vn.generate_summary(question, df)
        print(f"✅ Generated response summary")
        
        result_data = df.to_dict('records')
        
        # Auto-name chat on first message
        try:
            auto_title = vn.generate_summary(f"Provide a very short 4-5 word title for this question: {question}", df)
            if auto_title and len(auto_title) < 100:
                ChatDatabaseManager.update_chat_name(chat_id, auto_title.strip()[:60])
            else:
                auto_title = question[:50] + "..." if len(question) > 50 else question
                ChatDatabaseManager.update_chat_name(chat_id, auto_title)
        except Exception as e:
            print(f"⚠️ Auto-naming failed: {str(e)}")
            auto_title = question[:50] + "..." if len(question) > 50 else question
            ChatDatabaseManager.update_chat_name(chat_id, auto_title)
        
        # Save question and response
        ChatDatabaseManager.add_message(
            chat_id=chat_id,
            question=question,
            answer=response_text,
            sql_query=sql,
            status="success"
        )
        
        # Also save the data
        ChatDatabaseManager.add_message(
            chat_id=chat_id,
            question=f"[DATA] {question}",
            answer=json.dumps(result_data),
            sql_query=sql,
            status="success"
        )
        
        print(f"✅ Saved question and response to database")
        
        # Log to main log
        log_chat_to_db(
            question=question,
            answer=response_text,
            error=None,
            sql_query=sql,
            status="success",
            chat_id=chat_id
        )
        
        return jsonify({
            'success': True,
            'response': response_text,
            'sql': sql,
            'data': result_data,
            'columns': df.columns.tolist(),
            'row_count': len(df)
        })
    
    except Exception as e:
        error_msg = str(e)
        print(f"❌ Vanna chat error: {error_msg}")
        logger.error(f"Error in vanna_chat: {error_msg}", exc_info=True)
        
        try:
            ChatDatabaseManager.add_message(
                chat_id=chat_id,
                question=question,
                answer=None,
                sql_query=sql,
                status="error"
            )
        except Exception as db_err:
            print(f"⚠️ Could not save error to database: {str(db_err)}")
        
        log_chat_to_db(
            question=question,
            answer=None,
            error=error_msg,
            sql_query=sql,
            status="error",
            chat_id=chat_id
        )
        
        return jsonify({
            'success': False,
            'error': "The AI couldn't handle this question. Error has been logged."
        }), 500
               
@app.route('/api/metadata', methods=['GET'])
@login_required
def get_metadata():
    try:
        print("📥 Fetching metadata...")
        
        warehouses_sql = "SELECT DISTINCT warehouseID, name FROM getWarehouses WHERE warehouseID IS NOT NULL"
        df_warehouses = vn.run_sql(warehouses_sql)
        warehouses = [{"id": int(row['warehouseID']), "name": row['name']} 
                     for _, row in df_warehouses.iterrows()]
        print(f"✅ Found {len(warehouses)} warehouses")
        
        categories_sql = """
            SELECT DISTINCT id as categoryID, name_en as categoryName 
            FROM getProductCategories
            ORDER BY categoryName
        """
        df_categories = vn.run_sql(categories_sql)
        categories = [{"id": int(row['categoryID']), "name": row['categoryName']} 
                     for _, row in df_categories.iterrows()]
        print(f"✅ Found {len(categories)} categories")
        
        brands_sql = "SELECT DISTINCT id, name FROM Brands WHERE name IS NOT NULL ORDER BY name"
        df_brands = vn.run_sql(brands_sql)
        brands = [{"id": int(row['id']), "name": row['name']} 
                 for _, row in df_brands.iterrows()]
        print(f"✅ Found {len(brands)} brands")
        
        return jsonify({
            'success': True,
            'warehouses': warehouses,
            'categories': categories,
            'brands': brands,
            'periods': [
                {"id": "today", "name": "Today"},
                {"id": "this_week", "name": "This Week"},
                {"id": "this_month", "name": "This Month"},
                {"id": "this_quarter", "name": "This Quarter"},
                {"id": "ytd", "name": "Year to Date"},
                {"id": "last_30_days", "name": "Last 30 Days"},
                {"id": "last_90_days", "name": "Last 90 Days"},
                {"id": "last_year", "name": "Last Year"}
            ]
        })
    except Exception as e:
        print(f"❌ Error fetching metadata: {str(e)}")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/question-templates', methods=['GET'])
@login_required
def get_question_templates():
    print("📋 Fetching question templates...")
    return jsonify(QUESTION_TEMPLATES)

@app.route('/api/logs', methods=['GET'])
@logs_access_required
def get_logs():
    """API endpoint to fetch chat logs"""
    try:
        print("📥 Fetching all chat logs...")
        
        logs_sql = """
            SELECT 
                Series,
                Question,
                Answer,
                Error,
                QuerySQL,
                UserID,
                Status,
                Timestamp,
                ChatID,
                ChatName,
                ChatGroup,
                SessionKey,
                LoginTime,
                UserName
            FROM ChatLogs
            ORDER BY Timestamp DESC
        """
        
        df_logs = vn.run_sql(logs_sql)
        
        logs_data = df_logs.to_dict('records')
        
        for log in logs_data:
            if isinstance(log.get('Timestamp'), (pd.Timestamp, datetime)):
                log['Timestamp'] = log['Timestamp'].isoformat()
            if isinstance(log.get('LoginTime'), (pd.Timestamp, datetime)):
                log['LoginTime'] = log['LoginTime'].isoformat()
        
        print(f"✅ Fetched {len(logs_data)} chat logs")
        logger.info(f"Fetched {len(logs_data)} chat logs by {session.get('user_name')}")
        
        return jsonify({
            'success': True,
            'data': logs_data,
            'count': len(logs_data)
        })
        
    except Exception as e:
        error_msg = str(e)
        print(f"❌ Error fetching logs: {error_msg}")
        logger.error(f"Error fetching logs: {error_msg}", exc_info=True)
        return jsonify({
            'success': False,
            'error': 'Failed to fetch logs'
        }), 500

@app.route('/api/logs/stats', methods=['GET'])
@logs_access_required
def get_logs_stats():
    """API endpoint to fetch log statistics"""
    try:
        print("📊 Fetching log statistics...")
        
        stats_sql = """
            SELECT 
                COUNT(*) as total_queries,
                SUM(CASE WHEN Status = 'success' THEN 1 ELSE 0 END) as success_count,
                SUM(CASE WHEN Status = 'error' THEN 1 ELSE 0 END) as error_count,
                COUNT(DISTINCT UserID) as unique_users,
                COUNT(DISTINCT CAST(Timestamp AS DATE)) as active_days
            FROM ChatLogs
        """
        
        df_stats = vn.run_sql(stats_sql)
        stats = df_stats.to_dict('records')[0]
        
        success_rate = (stats['success_count'] / stats['total_queries'] * 100) if stats['total_queries'] > 0 else 0
        
        print(f"✅ Log statistics: {stats}")
        logger.info(f"Log statistics retrieved: Total={stats['total_queries']}, Success={stats['success_count']}, Errors={stats['error_count']}")
        
        return jsonify({
            'success': True,
            'stats': {
                'total_queries': stats['total_queries'],
                'success_count': stats['success_count'],
                'error_count': stats['error_count'],
                'success_rate': round(success_rate, 2),
                'unique_users': stats['unique_users'],
                'active_days': stats['active_days']
            }
        })
        
    except Exception as e:
        error_msg = str(e)
        print(f"❌ Error fetching log stats: {error_msg}")
        logger.error(f"Error fetching log stats: {error_msg}", exc_info=True)
        return jsonify({
            'success': False,
            'error': 'Failed to fetch statistics'
        }), 500

@app.route('/api/logs/filter', methods=['POST'])
@logs_access_required
def filter_logs():
    """API endpoint to filter logs with criteria"""
    try:
        data = request.json
        username = data.get('username', '').strip()
        status = data.get('status', '').strip()
        date_from = data.get('date_from')
        date_to = data.get('date_to')
        
        print(f"🔍 Filtering logs - Username: {username}, Status: {status}, Dates: {date_from} to {date_to}")
        
        query = "SELECT * FROM ChatLogs WHERE 1=1"
        
        if username:
            query += f" AND UserName LIKE '%{username}%'"
        
        if status:
            query += f" AND Status = '{status}'"
        
        if date_from:
            query += f" AND CAST(Timestamp AS DATE) >= '{date_from}'"
        
        if date_to:
            query += f" AND CAST(Timestamp AS DATE) <= '{date_to}'"
        
        query += " ORDER BY Timestamp DESC"
        
        df_filtered = vn.run_sql(query)
        
        logs_data = df_filtered.to_dict('records')
        
        for log in logs_data:
            if isinstance(log.get('Timestamp'), (pd.Timestamp, datetime)):
                log['Timestamp'] = log['Timestamp'].isoformat()
        
        print(f"✅ Filtered logs returned {len(logs_data)} records")
        logger.info(f"Filtered logs by {session.get('user_name')} - returned {len(logs_data)} records")
        
        return jsonify({
            'success': True,
            'data': logs_data,
            'count': len(logs_data)
        })
        
    except Exception as e:
        error_msg = str(e)
        print(f"❌ Error filtering logs: {error_msg}")
        logger.error(f"Error filtering logs: {error_msg}", exc_info=True)
        return jsonify({
            'success': False,
            'error': 'Failed to filter logs'
        }), 500

@app.route('/api/logs/export', methods=['GET'])
@logs_access_required
def export_logs():
    """API endpoint to export logs as CSV"""
    try:
        print("📥 Exporting chat logs...")
        
        logs_sql = """
            SELECT * FROM ChatLogs
            ORDER BY Timestamp DESC
        """
        
        df_logs = vn.run_sql(logs_sql)
        
        csv_filename = f"chat_logs_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        csv_path = f"/tmp/{csv_filename}"
        df_logs.to_csv(csv_path, index=False)
        
        print(f"✅ Exported {len(df_logs)} logs to {csv_filename}")
        logger.info(f"Chat logs exported to {csv_filename} by {session.get('user_name')}")
        
        return send_file(csv_path, as_attachment=True, download_name=csv_filename)
        
    except Exception as e:
        error_msg = str(e)
        print(f"❌ Error exporting logs: {error_msg}")
        logger.error(f"Error exporting logs: {error_msg}", exc_info=True)
        return jsonify({
            'success': False,
            'error': 'Failed to export logs'
        }), 500

def suggest_chart_type(df):
    """Suggest appropriate chart type based on data"""
    if len(df) == 0:
        return 'table'
    
    numeric_cols = df.select_dtypes(include=['number']).columns
    
    if len(numeric_cols) == 0:
        return 'table'
    elif len(df) <= 20 and len(numeric_cols) == 1:
        return 'bar'
    elif len(df) > 20:
        return 'line'
    elif len(numeric_cols) >= 2:
        return 'scatter'
    else:
        return 'pie'

@app.errorhandler(404)
def not_found(e):
    return jsonify({'success': False, 'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def server_error(e):
    return jsonify({'success': False, 'error': 'Internal server error'}), 500

if __name__ == '__main__':
    print("\n" + "="*60)
    print("🚀 Starting UrbanValues AI Analytics Dashboard")
    print("="*60)
    print("📊 Access at: http://localhost:5000")
    print("💬 Chat at: http://localhost:5000/chat")
    print("📋 Logs at: http://localhost:5000/logs")
    print("🔐 Authentication: Erply credentials required")
    print("⏰ Session timeout: 1 hour")
    print("\n✨ Features:")
    print("  ✓ Erply authentication")
    print("  ✓ Database-backed chat storage")
    print("  ✓ Chat history per user")
    print("  ✓ Dynamic visualizations")
    print("  ✓ SQL query display")
    print("  ✓ Customized Vanna Chat")
    print("  ✓ Chat Logs Viewer (Admin Only)")
    print("  ✓ Chat Management (Create, Delete, Rename)")
    print("="*60 + "\n")
    
    # Initialize chat tables
    ChatDatabaseManager.init_tables()
    
    app.run(debug=True, port=5000, host='0.0.0.0')