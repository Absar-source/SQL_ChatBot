from datetime import datetime
import pandas as pd
from dateutil.parser import parse
from pandas.api.types import is_datetime64_any_dtype
from datetime import datetime, date
import re
import pandas as pd
from dateutil.parser import parse


def smart_format(df):
    import pandas as pd

    df = df.copy()

    money_keywords = ['price', 'amount', 'total', 'cost', 'revenue', 'sales',
                      'salary', 'income', 'expense', 'charges', 'fee']

    quantity_keywords = ['qty', 'quantity', 'count', 'units', 'pieces', 'piece', 'pcs']

    # Indian comma formatter
    def comma_formate(num):
        """Format numbers as ##,##,###.## but no commas after decimal."""
        if pd.isna(num):
            return num

        # Convert to string
        num = float(num)
        s = f"{num:.1f}"

        # Split integer & decimal
        if "." in s:
            int_part, dec_part = s.split(".")
        else:
            int_part, dec_part = s, ""

        # Reverse for grouping
        rev = int_part[::-1]

        # First group of 3 digits
        parts = [rev[:3]]
        rev = rev[3:]

        # Next groups of 2 digits
        while rev:
            parts.append(rev[:2])
            rev = rev[2:]

        # Join and reverse back
        formatted_int = ",".join(parts)[::-1]

        # Rebuild number
        return f"{formatted_int}.{dec_part}" if dec_part else formatted_int

    for col in df.columns:
        col_lower = col.lower()

        is_quantity = any(k in col_lower for k in quantity_keywords)
        is_money_name = any(k in col_lower for k in money_keywords)

        if pd.api.types.is_numeric_dtype(df[col]):

            # if is_quantity:
            #     df[col] = df[col].round(1)
            #     continue

            # if is_money_name:
            has_decimal = df[col].apply(lambda x: isinstance(x, float) and not x.is_integer()).any()

            if has_decimal:
                df[col] = df[col].round(1)
                df[col] = df[col].apply(lambda x: f"${comma_formate(x)}" if pd.notnull(x) else x)
                continue

            # Default numeric formatting with comma-style
            df[col] = df[col].round(1)
            df[col] = df[col].apply(comma_formate)
    df  = remove_slashes(df)
    return df


def remove_slashes(df):
    """
    Takes a Pandas DataFrame, replaces underscores with spaces 
    in the column names, and returns the modified DataFrame.
    """
    # approach 1: Assign directly to .columns attribute
    df.columns = df.columns.str.replace('_', ' ')
    
    # approach 2: using rename (good for chaining)
    # return df.rename(columns=lambda x: x.replace('_', ' '))
    return df

def clean_gmt_and_time(df: pd.DataFrame) -> pd.DataFrame:

    def is_date_string(val):
        if not isinstance(val, str):
            return False
        try:
            parse(val, fuzzy=True)
            return True
        except:
            return False

    def clean_value(val):
        if not isinstance(val, str):
            return val
        
        if "GMT" not in val:
            return val
        
        if not is_date_string(val):
            return val

        # ------------ CLEANING STEPS ------------

        text = val

        # 1) remove GMT and anything after it (GMT+5, GMT 0500, etc.)
        text = re.sub(r"GMT.*$", "", text).strip()

        # 2) remove time part if it is zero
        text = re.sub(r"[T\s]?0{1,2}:0{1,2}(:0{1,2})?", "", text).strip()

        # 3) remove leftover spaces
        text = re.sub(r"\s+", " ", text).strip()

        return text

    for col in df.columns:
        df[col] = df[col].apply(clean_value)

    return df

# sm = pd.DataFrame({"date":["Fri, 31 Oct 2025 00:00:0 GMT",]})
# print(clean_gmt_and_time(sm))

def convert_datetime_to_isoformat(df):
    """
    Converts any datetime64, datetime.datetime, or datetime.date objects
    inside a DataFrame to ISO8601 strings.
    """
    
    print("Starting conversion check for all columns...")

    for column_name in df.columns:
        col = df[column_name]

        # Case 1: pandas datetime64 column
        if is_datetime64_any_dtype(col):
            print(f"  -> Converting pandas datetime column '{column_name}'...")
            df[column_name] = col.apply(lambda x: x.isoformat() if pd.notna(x) else None)

        # Case 2: Python date or datetime objects inside the column
        elif col.apply(lambda x: isinstance(x, (datetime, date)) if pd.notna(x) else False).any():
            print(f"  -> Converting Python date/datetime objects in column '{column_name}'...")
            df[column_name] = col.apply(lambda x: x.isoformat() if isinstance(x, (datetime, date)) else x)

        else:
            print(f"  -> Column '{column_name}' has no date-time objects. Skipping.")

    print("All columns processed.")
    return df