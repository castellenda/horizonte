"""Durable independent-video queue; no Qt, network, or second download engine."""
import copy
import json
import os
import uuid
from pathlib import Path
from .catalog import validate_url


class DownloadQueue:
    LIMIT = 500

    def __init__(self, path):
        self.path = Path(path)
        self.items = []
        if self.path.exists():
            state = json.loads(self.path.read_text(encoding='utf-8'))
            if not isinstance(state, dict) or state.get('schema') != 1 or not isinstance(state.get('items'), list):
                raise ValueError('Arquivo da fila inválido. O original foi preservado.')
            if len(state['items']) > self.LIMIT:
                raise ValueError('A fila salva excede o limite de itens.')
            ids = set()
            for item in state['items']:
                self.validate(item)
                if item['id'] in ids:
                    raise ValueError('Identificador duplicado na fila salva.')
                ids.add(item['id'])
                if item['status'] == 'running':
                    item.update(status='pending', percent=None)
            self.items = state['items']

    @staticmethod
    def validate(item):
        if not isinstance(item, dict) or not isinstance(item.get('id'), str):
            raise ValueError('Item inválido na fila salva.')
        if not isinstance(item.get('url'), str) or not isinstance(item.get('title'), str):
            raise ValueError('Item inválido na fila salva.')
        validate_url(item['url'])
        if item.get('status') not in ('pending', 'running', 'completed', 'failed', 'cancelled'):
            raise ValueError('Estado inválido na fila salva.')
        job = item['job']
        if (not isinstance(job, dict) or job.get('action') not in ('download', 'queued_download', 'playlist_download') or job.get('url') != item['url']
                or job.get('kind') not in ('video', 'audio') or not job.get('destination')):
            raise ValueError('Configuração inválida na fila salva.')

    @staticmethod
    def links(text):
        values = [line.strip() for line in text.splitlines() if line.strip()]
        if not values or len(values) > 100 or any(len(url) > 8192 for url in values):
            raise ValueError('Adicione de 1 a 100 links, um por linha.')
        return [validate_url(url) for url in values]

    def commit(self, items):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_name(self.path.name + '.' + uuid.uuid4().hex + '.tmp')
        try:
            with temporary.open('w', encoding='utf-8') as stream:
                json.dump(dict(schema=1, items=items), stream, ensure_ascii=True)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, self.path)
        finally:
            temporary.unlink(missing_ok=True)
        self.items = items

    def add(self, urls, job, title=None, scopes=None):
        urls = [validate_url(url) for url in urls]
        if len(self.items) + len(urls) > self.LIMIT:
            raise ValueError('A fila atingiu o limite de 500 itens. Limpe os finalizados.')
        added = []
        if scopes is not None and len(scopes)!=len(urls):raise ValueError('Invalid scopes')
        for index,url in enumerate(urls):
            settings = copy.deepcopy(job)
            settings['url'] = url
            if scopes is not None:settings['scope']=scopes[index]
            item = dict(id=uuid.uuid4().hex, url=url, title=title or url, job=settings,
                        status='pending', percent=None, error='', path=None)
            self.validate(item)
            added.append(item)
        self.commit(self.items + added)
        return [item['id'] for item in added]

    def get(self, identity):
        return next((item for item in self.items if item['id'] == identity), None)

    @property
    def active(self):
        return next((item for item in self.items if item['status'] == 'running'), None)

    def begin(self):
        if self.active:
            return None
        item = next((item for item in self.items if item['status'] == 'pending'), None)
        if item:
            self.update(item['id'], status='running', percent=None, error='')
            return self.get(item['id'])

    def update(self, identity, **values):
        items = copy.deepcopy(self.items)
        item = next(item for item in items if item['id'] == identity)
        item.update(values)
        self.commit(items)

    def remove(self, identity):
        item = self.get(identity)
        if item and item['status'] == 'pending':
            self.commit([item for item in self.items if item['id'] != identity])
            return True
        return False

    def clear_finished(self):
        self.commit([item for item in self.items if item['status'] in ('pending', 'running')])

    def remove_records(self, identities):
        """Atomic record-only removal. An active worker always retains its item."""
        wanted = set(identities)
        removed = [item['id'] for item in self.items if item['id'] in wanted and item['status'] != 'running']
        self.commit([item for item in self.items if item['id'] not in removed])
        return removed

    def clear_completed(self):
        return self.remove_records(item['id'] for item in self.items if item['status'] == 'completed')
