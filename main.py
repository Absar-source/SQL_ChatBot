import vanna
from vanna.remote import VannaDefault
import os
from vanna.chromadb import ChromaDB_VectorStore
from vanna.google import GoogleGeminiChat
import pyodbc
import json
from vanna.flask import VannaFlaskApp
# from vanna.flask import Cache
import os, json, uuid
from cache import PersistentDiskCache
from vanna.ollama import Ollama
from prompt import initial_prompt
from config import model_config
from vanna.google.gemini_chat import GoogleGeminiChat
persit_cache =  PersistentDiskCache("vanna_chat_history.json")

api_key = '9badad505673493ca6b17f37c94901a8'
GEMINI_API_KEY  = "AIzaSyADj3EBJ3upeDjlhnfLB6-3uEfoaLGPyug"
GEMINI_MODEL = "gemini-2.5-pro"
GEMINI_MODEL="gemini-2.5-flash"

vn = VannaDefault(model='chinook', api_key=api_key)
os.environ['VANNA_API_KEY'] = vn._api_key



class MyVanna(ChromaDB_VectorStore, Ollama):
    def __init__(self, config=None):
        ChromaDB_VectorStore.__init__(self, config=config)
        Ollama.__init__(self, config=config)
        # GoogleGeminiChat.__init__(self, config=config)
config={'api_key': GEMINI_API_KEY, 'model_name': GEMINI_MODEL,'model': 'qwen:14b',initial_prompt: initial_prompt}
vn = MyVanna(config=config)

conn_str = (
    "DRIVER=ODBC Driver 17 for SQL Server;"
    "SERVER=localhost;"
    "DATABASE=ERPLY;"
    "UID=sa;"
    "PWD=PBI@db2025;"
)
vn.connect_to_mssql(conn_str) # You can use the ODBC connection string here

from vanna.flask import VannaFlaskApp
app = VannaFlaskApp(vn,cache=persit_cache,allow_llm_to_see_data=True,
                    logo="https://static.wixstatic.com/media/3ac143_5c58201bfbf04ebe989b2d9754accd68~mv2.png/v1/fill/w_670,h_238,al_c,q_85,usm_0.66_1.00_0.01,enc_avif,quality_auto/SourceFiles-01.png",
                    title="AVA - Ask View ACT" ,subtitle="Powered by Datazeb.com",followup_questions=False)
app.run(debug=True,port=5002,host='0.0.0.0')