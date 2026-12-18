import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from .paths import data_dir
from .presentation import platform_name


class Store:
    def __init__(self):
        self.db = sqlite3.connect(data_dir() / 'downloads.sqlite3')
        self.db.execute('CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)')
        self.db.execute('CREATE TABLE IF NOT EXISTS downloads (id INTEGER PRIMARY KEY, created TEXT DEFAULT CURRENT_TIMESTAMP, title TEXT, path TEXT, verification TEXT)')
        # Separate additive schema: settings and pre-0.5 completion records are
        # preserved. No scan/import of personal download folders is performed.
        self.db.execute('''CREATE TABLE IF NOT EXISTS history (
            id TEXT PRIMARY KEY, event_key TEXT NOT NULL UNIQUE,
            title TEXT NOT NULL, platform TEXT NOT NULL, source_url TEXT NOT NULL,
            completed_at TEXT NOT NULL, filename TEXT NOT NULL, path TEXT NOT NULL,
            format TEXT NOT NULL, resolution INTEGER, size_bytes INTEGER,
            content_type TEXT NOT NULL, thumbnail_url TEXT, author TEXT)''')
        self.db.execute('CREATE INDEX IF NOT EXISTS history_completed ON history(completed_at DESC)')
        if 'partial_json' not in {row[1] for row in self.db.execute('PRAGMA table_info(history)')}:
            self.db.execute('ALTER TABLE history ADD COLUMN partial_json TEXT')
        self.db.commit()

    def get(self, key, default=''):
        row = self.db.execute('SELECT value FROM settings WHERE key=?', (key,)).fetchone()
        return row[0] if row else default

    def set(self, key, value):
        self.db.execute('INSERT OR REPLACE INTO settings VALUES (?,?)', (key, str(value)))
        self.db.commit()

    def record(self, title, path, verification):
        self.db.execute('INSERT INTO downloads(title,path,verification) VALUES(?,?,?)', (title, path, json.dumps(verification)))
        self.db.commit()

    def record_verified(self, event_key, title, path, verification, metadata):
        """Idempotent observer of an already verified completion, never a downloader."""
        if not verification.get('decoded_without_errors'):
            return None
        file = Path(path).resolve()
        if not file.is_file() or file.stat().st_size == 0:
            return None
        source_url = str(metadata.get('source_url') or '')
        resolution = metadata.get('height') if metadata.get('content_type') != 'audio' else None
        if not isinstance(resolution, int) or resolution <= 0: resolution = None
        record_id = uuid.uuid4().hex
        completed = datetime.now(timezone.utc).isoformat(timespec='microseconds')
        with self.db:
            self.db.execute('''INSERT OR IGNORE INTO history
                (id,event_key,title,platform,source_url,completed_at,filename,path,format,resolution,
                 size_bytes,content_type,thumbnail_url,author,partial_json) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
                (record_id, str(event_key), str(title or file.stem),
                 metadata.get('platform') or platform_name(source_url), source_url, completed,
                 file.name, str(file), file.suffix.lstrip('.').lower(), resolution, file.stat().st_size,
                 metadata.get('content_type') or ('video' if verification.get('video') else 'audio'),
                 metadata.get('thumbnail_url'), metadata.get('author'),json.dumps(metadata['partial']) if metadata.get('partial') else None))
        row = self.db.execute('SELECT id FROM history WHERE event_key=?', (str(event_key),)).fetchone()
        return row[0] if row else None

    def record_transcription(self, event_key, title, path, source_url='', platform='', project=''):
        """v1.0.6: a finished transcription also appears in the Histórico (filter Transcrições).
        Only the record is written; the text files stay where the transcription saved them."""
        file = Path(path).resolve()
        if not file.is_file(): return None
        completed = datetime.now(timezone.utc).isoformat(timespec='microseconds')
        with self.db:
            self.db.execute('''INSERT OR IGNORE INTO history
                (id,event_key,title,platform,source_url,completed_at,filename,path,format,resolution,
                 size_bytes,content_type,thumbnail_url,author,partial_json) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
                (uuid.uuid4().hex, str(event_key), str(title or file.stem), platform or (platform_name(source_url) if source_url else 'Arquivo local'),
                 str(source_url or ''), completed, file.name, str(file), file.suffix.lstrip('.').lower(), None, file.stat().st_size,
                 'transcription', None, None, json.dumps({'project': str(project)}) if project else None))   # c036: reopened in the app
        row = self.db.execute('SELECT id FROM history WHERE event_key=?', (str(event_key),)).fetchone()
        return row[0] if row else None

    KINDS = ('video', 'audio', 'image', 'transcription')  # v1.0.5 filter; v1.0.6 + Transcrições

    def history(self, limit=100, offset=0, kind=None):
        where, values = ('WHERE content_type=? ', (kind,)) if kind in self.KINDS else ('', ())
        cursor = self.db.execute('SELECT * FROM history ' + where + 'ORDER BY completed_at DESC,id DESC LIMIT ? OFFSET ?',
                                 (*values, max(1, int(limit)), max(0, int(offset))))
        names = [column[0] for column in cursor.description]
        return [dict(zip(names, row)) for row in cursor.fetchall()]

    def history_count(self, kind=None):
        if kind in self.KINDS:
            return self.db.execute('SELECT COUNT(*) FROM history WHERE content_type=?', (kind,)).fetchone()[0]
        return self.db.execute('SELECT COUNT(*) FROM history').fetchone()[0]

    def history_item(self, record_id):
        cursor = self.db.execute('SELECT * FROM history WHERE id=?', (str(record_id),))
        row = cursor.fetchone()
        return dict(zip([column[0] for column in cursor.description], row)) if row else None

    def remove_history(self, record_id):
        # Only database state is removed. Never unlink, rename or inspect media folders.
        with self.db:
            return self.db.execute('DELETE FROM history WHERE id=?', (str(record_id),)).rowcount > 0

    def clear_history(self):
        """Remove only verified-history records, preserving settings and media."""
        with self.db:
            return self.db.execute('DELETE FROM history').rowcount

