"""Analyzed-card identity independent from the editable entry URL."""
import copy,hashlib,json
from .catalog import validate_url

_FINGERPRINTS={}

def cached_configuration(item):
    """r6: queue items keep the same job object between persisted changes, so the
    fingerprint is computed once per item version instead of on every refresh."""
    key=item['id'];job=item['job'];hit=_FINGERPRINTS.get(key)
    if hit and hit[0] is job:return hit[1]
    value=configuration(job);_FINGERPRINTS[key]=(job,value)
    if len(_FINGERPRINTS)>2000:_FINGERPRINTS.clear()
    return value

def configuration(job):
    clip=job.get('clip') or {}
    data={k:job.get(k) for k in ('url','kind','container','height','selected_height','audio_language','destination')}
    data['video_id']=clip.get('video_id');data['interval']=[clip.get('start'),clip.get('end')]
    data['format']=job.get('plan',{}).get('format')
    return hashlib.sha256(json.dumps(data,sort_keys=True,ensure_ascii=True).encode()).hexdigest()

class CardController:
    def __init__(self,window):
        self.window=window;self.sending=False;self.ignored_ids=set()
        for control in (window.kind,window.quality,window.container,window.partial_controls.mode):control.currentIndexChanged.connect(self.refresh)
        for control in (window.destination,window.partial_controls.start,window.partial_controls.end):control.textChanged.connect(self.refresh)
    def job(self):
        w=self.window
        if not w.catalog or w.playlist:raise ValueError('Analise um vídeo individual.')
        selected,plan=w.selected_download();job=w.download_queue.policy()
        job.update(action='download',url=w.catalog_url,plan=copy.deepcopy(plan),selected_has_video=selected['has_video'],selected_height=selected.get('height'))
        clip=w.partial_controls.selection()
        if clip:job['clip']=clip
        return job
    def allow_repeat(self):
        self.ignored_ids.update(x['id'] for x in (self.window.download_queue.model.items if self.window.download_queue.model else []));self.refresh()
    def refresh(self,*unused):
        w=self.window;b=w.enqueue_button
        w.apply_layout_size()
        ready=bool(w.catalog and not w.playlist);w.thumbnail_actions.setVisible(bool(w.catalog or w.playlist));b.setVisible(ready)
        if hasattr(w,'card_summary'):
            w.card_summary.setVisible(ready);w.shortcut_hint.setVisible(ready)
            if ready:w.update_preview_size()
        w.partial_controls.mode.setEnabled(ready)
        w.partial_controls.setVisible(ready and w.partial_controls.mode.currentIndex()==1)
        text=w.url.text().strip();same=bool(w.catalog and text==w.catalog_url)
        w.add_url_button.setText('Analisar novamente' if same else 'Adicionar à fila')
        w.analyze_button.setVisible(not same);w.add_url_button.setEnabled(bool(text) and (not same or not w.busy()))
        if not ready:return
        accepted=False;error=''
        try:
            job=self.job();fingerprint=configuration(job)
            if w.download_queue.model is None:raise ValueError('Fila indisponível.')
            matches=[x for x in w.download_queue.model.items if x['id'] not in self.ignored_ids and cached_configuration(x)==fingerprint]
            accepted=bool(matches and matches[-1]['status'] not in ('failed','cancelled'))
        except (ValueError,KeyError,TypeError) as exc:error=str(exc)
        enabled=not(error or accepted or self.sending or (w.busy() and not w.download_queue.active_id))
        b.setText('Adicionado à fila' if accepted else 'Adicionando…' if self.sending else 'Adicionar à fila')
        b.setObjectName('secondary' if accepted else 'primary');b.setEnabled(enabled)
        b.setToolTip(error or ('Esta configuração já foi aceita pela fila.' if accepted else 'Adicionar a configuração desta ficha.'))
        b.style().unpolish(b);b.style().polish(b)
    def submit(self):
        w=self.window;q=w.download_queue
        if self.sending or not w.enqueue_button.isEnabled():return
        self.sending=True;self.refresh()
        try:
            job=self.job()
            if not q.confirm(job):return
            ids=q.add([job['url']],job,w.catalog['title'],metadata=w.catalog)
            if not ids or any(q.model.get(i) is None for i in ids):raise ValueError('A fila não confirmou a tarefa.')
            w.url.clear()  # r5: o link sai do campo; a ficha analisada continua para outros trechos
        except (OSError,ValueError,KeyError) as exc:q.error(str(exc))
        finally:self.sending=False;self.refresh()
