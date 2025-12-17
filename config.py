from prompt import initial_prompt
import os


# Gemini keys from environment
GEMINI_API_KEYS = []
for items in os.getenv("GEMINI_API_KEYS", "").split(","):
    GEMINI_API_KEYS.append(items.split(":")[1])
GEMINI_MODEL = "gemini-2.5-flash"
os.environ["GEMINI_API_KEY"] = GEMINI_API_KEYS[0] if GEMINI_API_KEYS else ""

model_config = {
    'api_key': GEMINI_API_KEYS[0] if GEMINI_API_KEYS else None,
    'model_name': GEMINI_MODEL,
    'model': "olmo-3:32b",
    'initial_prompt': initial_prompt,
    'dialect': 'T-SQL',
    'max_tokens': 54000
}

# Database config from environment
DB_CONFIG = {
    'DRIVER': os.getenv("DB_DRIVER", "ODBC Driver 17 for SQL Server"),
    'SERVER': os.getenv("DB_SERVER", "localhost"),
    'DATABASE': os.getenv("DB_DATABASE", "ERPLY"),
    'UID': os.getenv("DB_UID", "sa"),
    'PWD': os.getenv("DB_PWD", ""),
}

conn_str = (
    f"DRIVER={DB_CONFIG['DRIVER']};"
    f"SERVER={DB_CONFIG['SERVER']};"
    f"DATABASE={DB_CONFIG['DATABASE']};"
    f"UID={DB_CONFIG['UID']};"
    f"PWD={DB_CONFIG['PWD']};"
)
