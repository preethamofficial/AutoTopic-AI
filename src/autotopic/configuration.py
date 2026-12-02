"""Persistent local execution configuration with strict validation."""
import json
from .control import Mode, Settings, Store


def validate_config(value):
    if not isinstance(value, dict) or set(value) != {'mode', 'compute', 'max_external_inr'}:
        raise ValueError('configuration must contain mode, compute and max_external_inr')
    try:
        mode = Mode(value['mode'])
    except (ValueError, TypeError):
        raise ValueError('unsupported execution mode') from None
    if not isinstance(value['compute'], str):
        raise ValueError("compute must be a string")
    return Settings(mode=mode, compute=value['compute'], max_external_inr=value['max_external_inr'])


class ConfigStore:
    def __init__(self, path):
        self.store = Store(path)
        with self.store.connect() as db:
            db.execute('CREATE TABLE IF NOT EXISTS configuration (id INTEGER PRIMARY KEY CHECK(id=1), value TEXT NOT NULL)')

    def get(self):
        with self.store.connect() as db:
            row = db.execute('SELECT value FROM configuration WHERE id=1').fetchone()
        return validate_config(json.loads(row['value'])) if row else Settings()

    def save(self, value):
        settings = validate_config(value)
        with self.store.connect() as db:
            db.execute('INSERT INTO configuration(id,value) VALUES(1,?) ON CONFLICT(id) DO UPDATE SET value=excluded.value', (json.dumps(value),))
        return settings
