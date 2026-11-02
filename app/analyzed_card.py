"""Analyzed-card identity independent from the editable entry URL."""
import copy,hashlib,json,time
from .catalog import validate_url
from .i18n import tr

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
        self.window=window;self.sending=False;self.ignored_ids=set();self.recent=None
        for control in (window.kind,window.quality,window.container,window.partial_controls.mode):control.currentIndexChanged.connect(self.refresh)
        for control in (window.destination,window.partial_controls.start,window.partial_controls.end):control.textChanged.connect(self.refresh)
    REPEAT_GUARD=1.5  # seconds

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
            active=bool(matches and matches[-1]['status'] in ('pending','running'))
        except (ValueError,KeyError,TypeError) as exc:error=str(exc)
        # r6 (pedido de 01/11): a ficha analisada pode ir para a fila quantas vezes o usuário
        # quiser. Logo após adicionar, o botão fica "Adicionado à fila" por um instante
        # (evita duplicar com clique duplo) e depois vira "Adicionar novamente".
        # r6 revisão: while the same configuration waits or downloads, the button is held (no
        # accidental duplicate); once that attempt ends - completed, failed or cancelled - it is
        # green and clickable again ("Adicionar novamente"), without a new analysis.
        active=locals().get('active',False)
        just_added=bool(accepted and self.recent and self.recent[0]==fingerprint and time.monotonic()-self.recent[1]<self.REPEAT_GUARD)
        held=just_added or active
        enabled=not(error or held or self.sending or (w.busy() and not w.download_queue.active_id))
        b.setText(tr('Adicionado à fila') if held else tr('Adicionando…') if self.sending else tr('Adicionar novamente') if accepted else tr('Adicionar à fila'))
        b.setObjectName('secondary' if held else 'primary');b.setEnabled(enabled)
        b.setToolTip(error or (tr('Esta configuração está na fila; quando terminar, você pode adicioná-la de novo.') if held else
                               tr('Esta configuração já foi baixada. Clique para adicioná-la outra vez.') if accepted else
                               tr('Adicionar a configuração desta ficha.')))
        b.style().unpolish(b);b.style().polish(b)
    def refresh_later(self):
        if not getattr(self.window,'_closing',False):self.refresh()
    def submit(self):
        w=self.window;q=w.download_queue
        if self.sending or not w.enqueue_button.isEnabled():return
        self.sending=True;self.refresh()
        try:
            job=self.job()
            if not q.confirm(job):return
            ids=q.add([job['url']],job,w.catalog['title'],metadata=w.catalog)
            if not ids or any(q.model.get(i) is None for i in ids):raise ValueError('A fila não confirmou a tarefa.')
            self.recent=(configuration(job),time.monotonic())
            from PySide6.QtCore import QTimer
            QTimer.singleShot(int(self.REPEAT_GUARD*1000)+50,w.enqueue_button,self.refresh_later)
            w.url.clear()  # r5: o link sai do campo; a ficha analisada continua para outros trechos
        except (OSError,ValueError,KeyError) as exc:q.error(str(exc))
        finally:self.sending=False;self.refresh()
