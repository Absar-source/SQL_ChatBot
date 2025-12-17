import os
import pandas as pd
from pathlib import Path
from dotenv import load_dotenv, set_key # Required for updating .env
from vanna.chromadb import ChromaDB_VectorStore
from vanna.google.gemini_chat import GoogleGeminiChat
from model import smart_format, clean_gmt_and_time, convert_datetime_to_isoformat
from config import model_config, gemini_keys, conn_str
from customLLM  import BytezLLM
from vanna.ollama import Ollama

class AutoVanna(ChromaDB_VectorStore, Ollama):

    def __init__(self, model_config, db_conn_str=None):


        self.config = model_config
        # --- 1. Load Environment & Keys ---
        self.env_path = Path('.env')
        load_dotenv(dotenv_path=self.env_path)
        
        self.keys = list(gemini_keys.values())
        # --- 2. Get Saved Index from .env ---
        # Default to 0 if not found or if the file doesn't exist
        saved_index = os.getenv("GEMINI_KEY_INDEX", "0")
        
        try:
            self.key_index = int(saved_index)
        except ValueError:
            self.key_index = 0

        # Safety check: If keys changed and index is out of range, reset to 0
        if self.key_index >= len(self.keys) or self.key_index < 0:
            self.key_index = 0

        # --- 3. Set Initial Key ---
        self.current_key = self.keys[self.key_index]
        model_config["api_key"] = self.current_key
        os.environ["GEMINI_API_KEY"] = self.current_key

        print(f"🔑 Initialized with API Key Index: {self.key_index}")

        # --- Init parents ---
        ChromaDB_VectorStore.__init__(self, config=model_config)
        # GoogleGeminiChat.__init__(self, config=model_config)
        # BytezLLM.__init__(self, model_name="deepseek-ai/deepseek-coder-1.3b-instruct", config=model_config)
        Ollama.__init__(self, config=model_config)

        # --- Config ---
        self.config["allow_llm_to_see_data"] = True
        self.config["auto_fix_sql"] = True

        # --- DB Connection ---
        if db_conn_str:
            self.connect_to_mssql(odbc_conn_str=db_conn_str)

    # =======================================================
    # 🔁 KEY ROTATION (Saves to .env)
    # =======================================================
    def rotate_key(self):
        """Switch to the next Gemini API key and save index to .env."""
         
        # 1. Increment index (loop back to 0 if at the end)
        self.key_index = (self.key_index + 1) % len(self.keys)
        
        # 2. Update current key
        self.current_key = self.keys[self.key_index]
        self.config["api_key"] = self.current_key
        os.environ["GEMINI_API_KEY"] = self.current_key
        
        # 3. Save the new index to .env file
        # This ensures if the app restarts, we pick up from this new index
        try:
            # Check if .env exists, if not create it
            if not self.env_path.exists():
                self.env_path.touch()
                
            set_key(self.env_path, "GEMINI_KEY_INDEX", str(self.key_index))
            print(f"🔄 Rotated to Key Index: {self.key_index} (Saved to .env)")
        except Exception as e:
            print(f"⚠️ Warning: Could not save key index to .env: {e}")

        return self.current_key

    def is_limit_error(self, error):
        """Check for limit/quota/429 errors."""
        msg = str(error).lower()
        return (
            "quota" in msg or
            "limit" in msg or
            "429" in msg or
            "403" in msg  # Sometimes permission denied happens on exhausted keys
        )

    # =======================================================
    # 1️⃣ GENERATE SQL (Auto-retry on key failure)
    # =======================================================
    def generate_sql_safe(self, question, try_on_data=True, retry=True):
        try:
            return self.generate_sql(question, try_on_data)

        except Exception as e:
            return f"Error: {str(e)}"
            if retry and self.is_limit_error(e):
                self.rotate_key()
                return self.generate_sql_safe(question, try_on_data, retry=True) # Be careful of infinite recursion if all keys fail

            raise e

    # =======================================================
    # 2️⃣ RUN SQL (Auto-retry)
    # =======================================================
    def run_sql_safe(self, sql, retry=True):
        try:
            df = self.run_sql(sql)
            df = smart_format(df)
            df = clean_gmt_and_time(df)
            df = convert_datetime_to_isoformat(df)
            return df

        except Exception as e:
            # return f"Error: {str(e)}"
            return pd.DataFrame()

            if retry and self.is_limit_error(e):
                self.rotate_key()
                return self.run_sql_safe(sql, retry=True)

            raise e

    # =======================================================
    # 3️⃣ GENERATE SUMMARY (Auto-retry)
    # =======================================================
    def generate_summary_safe(self, question, df, retry=True):
        try:
            return self.generate_summary(question, df)

        except Exception as e:
            return f"Error: {str(e)}"
            if retry and self.is_limit_error(e):
                self.rotate_key()
                return self.generate_summary_safe(question, df, retry=True)

            raise e



# import os
# import pandas as pd
# from model import smart_format,clean_gmt_and_time ,convert_datetime_to_isoformat
# from config import model_config,gemini_keys, DB_CONFIG
# from vanna.chromadb import ChromaDB_VectorStore
# from vanna.google.gemini_chat import GoogleGeminiChat
# from prompt import initial_prompt


# def initialize_vanna():
#     try:
#         GEMINI_API_KEY = "AIzaSyADj3EBJ3upeDjlhnfLB6-3uEfoaLGPyug"
#         os.environ["GEMINI_API_KEY"] = GEMINI_API_KEY

#         class MyVanna(ChromaDB_VectorStore, GoogleGeminiChat):
#             def __init__(self,config):
#                 ChromaDB_VectorStore.__init__(self, config=config)
#                 GoogleGeminiChat.__init__(self, config=config)


#         vn = MyVanna(config=model_config)
#         vn.config['allow_llm_to_see_data'] = True
#         vn.config['auto_fix_sql'] = True
#         conn_str = (
#             "DRIVER=ODBC Driver 17 for SQL Server;"
#             "SERVER=localhost;"
#             "DATABASE=ERPLY;"
#             "UID=sa;"
#             "PWD=PBI@db2025;"
#         )
#         vn.connect_to_mssql(odbc_conn_str=conn_str)
#         return vn
#     except Exception as e:
#         return None



# def run_vanna(vn , question, summury=False):
#     sql = ""
#     df = pd.DataFrame()
#     summ = ""
#     try:
#         # logger.error("🔄 Generating SQL...")
#         sql = vn.generate_sql(question, True)
#         # logger.error(f"✅ SQL Generated:\n{sql}\n")
#         # logger.info(f"SQL Generated:\n{sql}\n")
        
#         # logger.error("🔄 Executing SQL...")
#         df = vn.run_sql(sql)
#         df = smart_format(df)
#         df = clean_gmt_and_time(df)
#         df = convert_datetime_to_isoformat(df)
#         if summury:
#             summ =  vn.generate_summary(question, df)
#         # logger.error(f"✅ Query returned {len(df)} rows")
#         # logger.info(f"Query returned {len(df)} rows")
#         return {'success': True, 'sql': sql, 'df': df,"summury":summ,'error': None}
#     except Exception as error_message:
#         if "quota" in str(error_message) or "limit" in str(error_message) or "429" in str(error_message):
#             # logger.error("⚠️ Gemini API limit reached. Switching key...")
#             keys = list(gemini_keys.values())
#             index = keys.index(vn.config["api_key"])
#             if index==(len(keys)-1):index = 0
#             else:index +=1
#             vn.config["api_key"] = list(keys)[index+1]
#             os.environ["GEMINI_API_KEY"] = vn.config["api_key"]
#             # logger.error(f"🔑 Switched to new Gemini API key.",exc_info=True)
#             return run_vanna(vn, question)
#         # logger.error(f"Error during Vanna operation: {str(error_message)}", exc_info=True)
#         return {'success': False, 'error': str(error_message),'sql': sql, 'df': df}
