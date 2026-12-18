"""Durable independent-video queue; no Qt, network, or second download engine."""
import copy
import json
import os
import uuid
import time
import re
from pathlib import Path
from .catalog import validate_url


class DownloadQueue:
    LIMIT = 500

    def __init__(self, path):
        self.path = Path(path)
        self.items = []
        self.external_receipts = {}
        if self.path.exists():
            state = json.loads(self.path.read_text(encoding='utf-8'))
            if not isinstance(state, dict) or state.get('schema') != 1 or not isinstance(state.get('items'), list):
                raise ValueError('Arquivo da fila inválido. O original foi preservado.')
            if len(state['items']) > self.LIMIT:
                raise ValueError('A fila salva excede o limite de itens.')
            ids = set();clip_ids=set()
            receipts=state.get('external_receipts',{})
            if not isinstance(receipts,dict) or len(receipts)>10000:
                raise ValueError('Registro de solicitações externas inválido; original preservado.')
            for identity,receipt in receipts.items():
                if (not re.fullmatch(r'[a-f0-9]{32}',identity) or not isinstance(receipt,dict)
                        or set(receipt)!={'fingerprint','ids','created'}
                        or not isinstance(receipt['fingerprint'],str) or not re.fullmatch(r'[a-f0-9]{64}',receipt['fingerprint'])
                        or type(receipt['created']) is not int or not isinstance(receipt['ids'],list)
                        or not receipt['ids'] or not all(isinstance(i,str) and re.fullmatch(r'[a-f0-9]{32}',i) for i in receipt['ids'])):
                    raise ValueError('Registro de solicitações externas inválido; original preservado.')
            self.external_receipts=receipts
            for item in state['items']:
                self.validate(item)
                if item['id'] in ids:
                    raise ValueError('Identificador duplicado na fila salva.')
                ids.add(item['id'])
                clip_id=item['job'].get('clip',{}).get('task_id')
                if clip_id:
                    if clip_id in clip_ids:raise ValueError('Identificador de trecho duplicado na fila salva.')
                    clip_ids.add(clip_id)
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

        if job.get('clip'):
            from .partial_download import validate
            clip=validate(job['clip'])
            if clip['source_url']!=job['url'] or job['action']=='playlist_download':raise ValueError('Trecho incompatível com a tarefa.')

    def retry(self, identity):
        item=self.get(identity)
        if not item or item['status'] not in ('failed','cancelled'):raise ValueError('Somente tarefas falhas/canceladas podem ser retomadas.')
        self.update(identity,status='pending',error='',percent=None)

    @staticmethod
    def links(text):
        values = [line.strip() for line in text.splitlines() if line.strip()]
        if not values or len(values) > 100 or any(len(url) > 8192 for url in values):
            raise ValueError('Adicione de 1 a 100 links, um por linha.')
        return [validate_url(url) for url in values]

    def commit(self, items, external_receipts=None):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_name(self.path.name + '.' + uuid.uuid4().hex + '.tmp')
        try:
            with temporary.open('w', encoding='utf-8') as stream:
                json.dump(dict(schema=1, items=items,external_receipts=self.external_receipts if external_receipts is None else external_receipts), stream, ensure_ascii=True)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, self.path)
        finally:
            temporary.unlink(missing_ok=True)
        self.items = items
        if external_receipts is not None:self.external_receipts=external_receipts

    def add(self, urls, job, title=None, scopes=None, external_request=None, hold=False):
        if external_request:
            identity,digest=external_request
            existing=self.external_receipts.get(identity)
            if existing:
                if existing['fingerprint']!=digest:raise ValueError('REQUEST_CONFLICT')
                return list(existing['ids'])
        urls = [validate_url(url) for url in urls]
        if len(self.items) + len(urls) > self.LIMIT:
            raise ValueError('A fila atingiu o limite de 500 itens. Limpe os finalizados.')
        added = []
        if scopes is not None and len(scopes)!=len(urls):raise ValueError('Invalid scopes')
        for index,url in enumerate(urls):
            settings = copy.deepcopy(job)
            settings['url'] = url
            if settings.get('clip'):
                from .partial_download import repeat
                settings=repeat(settings)
            if scopes is not None:settings['scope']=scopes[index]
            item = dict(id=uuid.uuid4().hex, url=url, title=title or url, job=settings,
                        status='pending', percent=None, error='', path=None)
            if hold:item['companion_hold']=True
            self.validate(item)
            added.append(item)
        receipts=None
        if external_request:
            # Receipt and task are a SINGLE atomic JSON replacement. A crash
            # cannot persist the task without its duplicate-suppression record.
            receipts={k:v for k,v in self.external_receipts.items() if v['created']>=time.time()-14*86400}
            if len(receipts)>=10000:raise ValueError('EXTERNAL_REQUEST_LIMIT')
            identity,digest=external_request
            receipts[identity]=dict(fingerprint=digest,ids=[item['id'] for item in added],created=int(time.time()))
        self.commit(self.items + added,receipts)
        return [item['id'] for item in added]

    def get(self, identity):
        return next((item for item in self.items if item['id'] == identity), None)

    @property
    def active(self):
        return next((item for item in self.items if item['status'] == 'running'), None)

    def begin(self):
        if self.active:
            return None
        # r6: held Companion items no longer exist (automatic start); an old held item never blocks the queue.
        item = next((item for item in self.items if item['status'] == 'pending'), None)
        if item:
            item.pop('companion_hold', None)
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
