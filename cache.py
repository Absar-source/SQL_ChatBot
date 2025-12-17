import pandas as pd
import os
import json
import uuid

class PersistentDiskCache:
    """Simple custom cache that saves to disk and works with VannaFlaskApp."""

    def __init__(self, cache_file="vanna_cache.json"):
        self.cache_file = cache_file
        self.cache = self._load()

    def _load(self):
        """Load cache from disk and restore DataFrames."""
        import pandas as pd
        if os.path.exists(self.cache_file):
            try:
                with open(self.cache_file, "r", encoding="utf-8") as f:
                    data = json.load(f)

                for k, fields in data.items():
                    for f_name, value in fields.items():
                        # Detect lists of dicts and convert them to DataFrames
                        if isinstance(value, list) and len(value) > 0:
                            first_item = value[0]
                            if isinstance(first_item, dict):
                                try:
                                    df = pd.DataFrame(value)
                                    # Only treat as DataFrame if it looks tabular
                                    if len(df.columns) > 0:
                                        data[k][f_name] = df
                                except Exception as e:
                                    print(f"[PersistentDiskCache] Failed to convert {f_name} to DataFrame: {e}")
                return data

            except Exception as e:
                print(f"[PersistentDiskCache] Failed to load cache: {e}")
        return {}

    def _save(self):
        """Save cache to disk safely, converting DataFrames to dicts."""
        def convert(obj):
            import pandas as pd
            if isinstance(obj, pd.DataFrame):
                # Convert DataFrame to JSON-safe dict
                return obj.to_dict(orient="records")
            if isinstance(obj, (set,)):
                return list(obj)
            return obj

        try:
            serializable_cache = {
                k: {f: convert(v) for f, v in fields.items()}
                for k, fields in self.cache.items()
            }
            with open(self.cache_file, "w", encoding="utf-8") as f:
                json.dump(serializable_cache, f, indent=2)
        except Exception as e:
            print(f"[PersistentDiskCache] Failed to save cache: {e}")

    def generate_id(self, *args, **kwargs):
        return str(uuid.uuid4())

    def set(self, id, field, value):
        self.cache.setdefault(id, {})[field] = value
        self._save()

    def get(self, id, field):
        value = self.cache.get(id, {}).get(field)
        if isinstance(value, list) and value and isinstance(value[0], dict):
            try:
                return pd.DataFrame(value)
            except Exception:
                return value
        return value


    def get_all(self, field_list):
        return [
            {"id": id, **{f: self.get(id, f) for f in field_list}}
            for id in self.cache
        ]

    def delete(self, id):
        if id in self.cache:
            del self.cache[id]
            self._save()
