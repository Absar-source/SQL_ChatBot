from vanna.chromadb import ChromaDB_VectorStore
from vanna.google.gemini_chat import GoogleGeminiChat
from flask import Flask, render_template, render_template_string, request, jsonify, session
from flask_session import Session
from question_templates import QUESTION_TEMPLATES
import requests
import os
import json
from datetime import datetime, timedelta
from functools import wraps
import uuid

GEMINI_API_KEY = "AIzaSyADj3EBJ3upeDjlhnfLB6-3uEfoaLGPyug"
GEMINI_MODEL = "gemini-2.5-flash"
config = {'api_key': GEMINI_API_KEY, 'model_name': GEMINI_MODEL}
os.environ["GEMINI_API_KEY"] = GEMINI_API_KEY

class MyVanna(ChromaDB_VectorStore, GoogleGeminiChat):
    def __init__(self, config=config):
        ChromaDB_VectorStore.__init__(self, config=config)
        GoogleGeminiChat.__init__(self, config=config)

vn = MyVanna()
vn.allow_llm_to_see_data = True
vn.config['allow_llm_to_see_data'] = True
vn.config['auto_fix_sql'] = True
odbc_conn_str = (
    "DRIVER={ODBC Driver 17 for SQL Server};"
    "SERVER=localhost;"
    "DATABASE=ERPLY;"
    "Trusted_Connection=yes;"
)
vn.connect_to_mssql(odbc_conn_str=odbc_conn_str)

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('FLASK_SECRET_KEY', 'dev-secret-key-change-me')
app.config['SESSION_TYPE'] = 'filesystem'
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=1)
Session(app)

ERPLY_CLIENT_CODE = '467400'
CHAT_HISTORY_FILE = 'vanna_chat_history.json'

class ChatHistoryManager:
    @staticmethod
    def load_history():
        """Load chat history from JSON file"""
        try:
            if os.path.exists(CHAT_HISTORY_FILE):
                with open(CHAT_HISTORY_FILE, 'r', encoding='utf-8') as f:
                    return json.load(f)
            return {}
        except Exception as e:
            print(f"⚠️ Error loading chat history: {str(e)}")
            return {}
    
    @staticmethod
    def save_history(history):
        """Save chat history to JSON file"""
        try:
            with open(CHAT_HISTORY_FILE, 'w', encoding='utf-8') as f:
                json.dump(history, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"❌ Error saving chat history: {str(e)}")
            return False
    
    @staticmethod
    def add_query(question, sql, data, columns, chart_type, summary=None, followup_questions=None):
        """Add a new query to chat history"""
        history = ChatHistoryManager.load_history()
        query_id = str(uuid.uuid4())
        
        history[query_id] = {
            "question": question,
            "sql": sql,
            "data": data[:10] if len(data) > 10 else data,  # Store only first 10 rows
            "columns": columns,
            "chart_type": chart_type,
            "timestamp": datetime.now().isoformat(),
            "row_count": len(data),
            "summary": summary,
            "followup_questions": followup_questions or []
        }
        
        ChatHistoryManager.save_history(history)
        return query_id
    
    @staticmethod
    def get_recent_queries(limit=20, user_id=None):
        """Get recent queries, optionally filtered by user"""
        history = ChatHistoryManager.load_history()
        
        # Convert to list and sort by timestamp
        queries = []
        for query_id, query_data in history.items():
            query_data['id'] = query_id
            queries.append(query_data)
        
        # Sort by timestamp (newest first)
        queries.sort(key=lambda x: x.get('timestamp', ''), reverse=True)
        
        return queries[:limit]
    
    @staticmethod
    def get_query_by_id(query_id):
        """Get a specific query by ID"""
        history = ChatHistoryManager.load_history()
        query = history.get(query_id)
        if query:
            query['id'] = query_id
        return query
    
    @staticmethod
    def delete_query(query_id):
        """Delete a query from history"""
        history = ChatHistoryManager.load_history()
        if query_id in history:
            del history[query_id]
            ChatHistoryManager.save_history(history)
            return True
        return False
    
    @staticmethod
    def clear_history():
        """Clear all chat history"""
        ChatHistoryManager.save_history({})
        return True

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

@app.route('/')
def index():
    if 'user_id' in session:
        return render_template('dashboard.html')
    else:
        return render_template('login.html')

@app.route('/history')
@login_required
def history():
    return render_template('chat_history.html')        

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

@app.route('/api/ask', methods=['POST'])
@login_required
def ask_question():
    data = request.json
    question = data.get('question')
    chart_type = data.get('chart_type', 'auto')
    
    print(f"📊 Processing question: {question}")
    print(f"📈 Chart type requested: {chart_type}")
    
    try:
        # Generate SQL
        print("🔄 Generating SQL...")
        sql = vn.generate_sql(question)
        print(f"✅ SQL Generated:\n{sql}\n")
        
        # Run SQL
        print("🔄 Executing SQL...")
        df = vn.run_sql(sql)
        print(f"✅ Query returned {len(df)} rows")
        
        result_data = df.to_dict('records')
        columns = df.columns.tolist()
        
        print(f"📋 Columns: {columns}")
        print(f"📊 First row sample: {result_data[0] if result_data else 'No data'}")
        
        if chart_type == 'auto':
            chart_type = suggest_chart_type(df)
            print(f"🎯 Auto-detected chart type: {chart_type}")
        
        # Generate summary using Vanna
        summary = None
        try:
            summary = vn.generate_summary(question, df)
            print(f"📝 Summary generated: {summary[:100]}...")
        except:
            summary = f"Query returned {len(df)} rows with columns: {', '.join(columns)}"
        
        # Save to chat history
        query_id = ChatHistoryManager.add_query(
            question=question,
            sql=sql,
            data=result_data,
            columns=columns,
            chart_type=chart_type,
            summary=summary
        )
        print(f"💾 Saved to chat history with ID: {query_id}")
        
        response = {
            'success': True,
            'query_id': query_id,
            'sql': sql,
            'data': result_data,
            'columns': columns,
            'chart_type': chart_type,
            'row_count': len(df),
            'summary': summary
        }
        
        print(f"✅ Sending response with {len(result_data)} rows")
        return jsonify(response)
        
    except Exception as e:
        error_msg = str(e)
        print(f"❌ Error in ask_question: {error_msg}")
        import traceback
        traceback.print_exc()
        
        return jsonify({
            'success': False,
            'error': error_msg
        }), 500

@app.route('/api/chat-history', methods=['GET'])
@login_required
def get_chat_history():
    """Get recent chat history"""
    try:
        limit = request.args.get('limit', 20, type=int)
        queries = ChatHistoryManager.get_recent_queries(limit=limit)
        
        print(f"📜 Fetching {len(queries)} recent queries")
        
        return jsonify({
            'success': True,
            'queries': queries,
            'count': len(queries)
        })
    except Exception as e:
        print(f"❌ Error fetching chat history: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/chat-history/<query_id>', methods=['GET'])
@login_required
def get_query_detail(query_id):
    """Get details of a specific query"""
    try:
        query = ChatHistoryManager.get_query_by_id(query_id)
        
        if query:
            print(f"📝 Fetching query details: {query_id}")
            return jsonify({
                'success': True,
                'query': query
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Query not found'
            }), 404
    except Exception as e:
        print(f"❌ Error fetching query detail: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/chat-history/<query_id>', methods=['DELETE'])
@login_required
def delete_query(query_id):
    """Delete a specific query from history"""
    try:
        success = ChatHistoryManager.delete_query(query_id)
        
        if success:
            print(f"🗑️ Deleted query: {query_id}")
            return jsonify({
                'success': True,
                'message': 'Query deleted successfully'
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Query not found'
            }), 404
    except Exception as e:
        print(f"❌ Error deleting query: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/chat-history/clear', methods=['POST'])
@login_required
def clear_chat_history():
    """Clear all chat history"""
    try:
        ChatHistoryManager.clear_history()
        print("🗑️ Chat history cleared")
        
        return jsonify({
            'success': True,
            'message': 'Chat history cleared successfully'
        })
    except Exception as e:
        print(f"❌ Error clearing chat history: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/chat-history/<query_id>/rerun', methods=['POST'])
@login_required
def rerun_query(query_id):
    """Re-run a query from history"""
    try:
        query = ChatHistoryManager.get_query_by_id(query_id)
        
        if not query:
            return jsonify({
                'success': False,
                'error': 'Query not found'
            }), 404
        
        print(f"🔄 Re-running query: {query['question']}")
        
        # Re-run the query
        df = vn.run_sql(query['sql'])
        result_data = df.to_dict('records')
        columns = df.columns.tolist()
        
        # Generate new summary
        summary = None
        try:
            summary = vn.generate_summary(query['question'], df)
        except:
            summary = f"Query returned {len(df)} rows"
        
        # Save as new query
        new_query_id = ChatHistoryManager.add_query(
            question=query['question'],
            sql=query['sql'],
            data=result_data,
            columns=columns,
            chart_type=query.get('chart_type', 'auto'),
            summary=summary
        )
        
        return jsonify({
            'success': True,
            'query_id': new_query_id,
            'sql': query['sql'],
            'data': result_data,
            'columns': columns,
            'chart_type': query.get('chart_type', 'auto'),
            'row_count': len(df),
            'summary': summary
        })
        
    except Exception as e:
        print(f"❌ Error re-running query: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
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
        import traceback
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

def suggest_chart_type(df):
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

# Error handlers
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
    print("🔐 Authentication: Erply credentials required")
    print("⏰ Session timeout: 1 hour")
    print("\n✨ Features:")
    print("  ✓ Erply authentication")
    print("  ✓ Question templates")
    print("  ✓ Dynamic visualizations")
    print("  ✓ SQL query display")
    print("  ✓ Chat history management")
    print("  ✓ Query re-run capability")
    print("  ✓ Enhanced debugging")
    print("="*60 + "\n")
    
    app.run(debug=True, port=5000, host='0.0.0.0')