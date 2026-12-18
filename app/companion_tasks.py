"""Read the existing queue/worker and perform identifier-only media actions."""
import base64
import os
import math
from pathlib import Path
from PySide6.QtCore import QUrl,QBuffer,QByteArray,QIODevice
from PySide6.QtGui import QDesktopServices
from companion.protocol import response,fingerprint
from .desktop import reveal_file

MEDIA={'.mp4','.mkv','.webm','.mov','.avi','.m4v','.mp3','.m4a','.aac','.flac','.wav','.ogg','.opus','.wma','.3gp','.ts','.mts','.m2ts'}

def available_file(window,item):
    if item['status']!='completed' or not item.get('path'):return None
    try:
        path=Path(item['path']).resolve()
        if path.is_dir() and item.get('manifest'):
            prefix=str(path)+os.sep  # r5: was a hard-coded Windows backslash; never matched on macOS
            escaped=prefix.replace('\\','\\\\').replace('%','\\%').replace('_','\\_')+'%'
            row=window.store.db.execute("SELECT path,size_bytes FROM history WHERE path LIKE ? ESCAPE '\\' LIMIT 1",(escaped,)).fetchone()
            if row:
                media=Path(row[0]).resolve()
                if media.is_relative_to(path) and media.is_file() and row[1] and media.stat().st_size==row[1]:return path
            return None
        if path.suffix.lower() not in MEDIA or not path.is_file():return None
        row=window.store.db.execute('SELECT size_bytes FROM history WHERE path=?',(str(path),)).fetchone()
        if not row or not row[0] or path.stat().st_size!=row[0]:return None
        return path
    except OSError:return None

def task_snapshot(window,item):
    q=window.download_queue;active=item['id']==q.active_id
    state=item['status'];percent=None
    if state=='pending':state='waiting' if item.get('resolution') or item.get('job',{}).get('action')!='queued_download' else 'pending_analysis'
    elif state=='running':
        state={'analyzing':'analyzing','prepared':'waiting','starting':'waiting','downloading':'downloading','processing':'processing','finishing':'finishing'}.get(q.phase,'waiting')
        value=item.get('percent')
        if active and state=='downloading' and isinstance(value,(int,float)) and math.isfinite(value):percent=max(0,min(99,float(value)))
        # v1.0.3: the work after the transfer is hidden; the card stays full until the green pass
        if active and state=='downloading' and getattr(q,'tail',False):percent=100.0
    file=available_file(window,item)
    # No paths, signed URLs, raw extractor messages or credentials leave the GUI.
    title=item.get('title') or ''
    if title==item['url']:title=''
    result=dict(id=item['id'],title=title[:300],state=state,percent=percent,
        format=item['job'].get('container','').upper(),resolution=(item.get('resolution') or item['job'].get('height')) if item['job'].get('kind')=='video' else None,
        size_bytes=file.stat().st_size if file and file.is_file() else None,available=bool(file),
        missing=state=='completed' and not file,
        actions=(['reveal','play','retry','task_open'] if file else ['retry','task_open'] if state in ('completed','failed','cancelled') else ['cancel','task_open']))
    if file and file.is_dir():result['actions']=['reveal','retry','task_open']
    if state=='completed':result['percent']=100
    # r6 (03/11): the card stays full while the finished file is checked
    if active and state=='finishing':result['filled']=True
    if state=='failed':result['error']='DOWNLOAD_FAILED'
    image=window.thumbnails.cached(item.get('thumbnail'))
    if not image.isNull():
        small=image.scaledToWidth(120);data=QByteArray();buffer=QBuffer(data);buffer.open(QIODevice.OpenModeFlag.WriteOnly);small.save(buffer,'PNG')
        if len(data)<20000:result['thumbnail']='data:image/png;base64,'+base64.b64encode(bytes(data)).decode('ascii')
    return result

def handle_task(window,request,common):
    q=window.download_queue;item=q.model.get(request['task_id'])
    if not item:return response(request,False,'TASK_NOT_FOUND',**common)
    command=request['command']
    if command=='status':return response(request,True,'TASK_STATUS',task=task_snapshot(window,item),**common)
    if command=='retry':
        # Fresh extraction, same queue/policy machinery, durable receipt.
        digest=fingerprint(request);previous=q.model.external_receipts.get(request['id'])
        if previous:
            if previous['fingerprint']!=digest:raise ValueError('REQUEST_CONFLICT')
            return response(request,True,'ACCEPTED',duplicate=True,task_ids=previous['ids'],**common)
        if item['status'] not in ('failed','cancelled','completed'):return response(request,False,'TASK_NOT_READY',**common)
        job={k:item['job'][k] for k in ('kind','container','height','destination')};job['action']='queued_download'
        if item['job'].get('scope'):job['scope']=item['job']['scope']
        if item['job'].get('mix_limit'):job['mix_limit']=item['job']['mix_limit']
        if item['job'].get('audio_language'):job['audio_language']=item['job']['audio_language']
        auto=not q.user_paused  # r6: always automatic
        ids=q.add([item['url']],job,external_request=(request['id'],digest),start=None,hold=False)  # r6: the queue always starts by itself
        if auto:q.auto_run=True;q.refresh();q.schedule()
        common['pending']=sum(i['status']=='pending' for i in q.model.items)
        return response(request,True,'ACCEPTED',duplicate=False,task_ids=ids,**common)
    if command=='cancel':
        if item['status']=='pending':q.model.update(item['id'],status='cancelled',percent=None);q.refresh()
        elif item['status']=='running' and item['id']==q.active_id:window.cancel()
        elif item['status']!='cancelled':return response(request,False,'TASK_NOT_READY',**common)
        common['pending']=sum(i['status']=='pending' for i in q.model.items)
        return response(request,True,'CANCEL_REQUESTED',**common)
    if command=='task_open':
        from .companion_bridge import focus_window
        focus_window(window);window.navigate('download');window.url.setText(item['url']);window.auto_timer.stop()
        window.download_scroll.ensureWidgetVisible(q,0,20)
        return response(request,True,'OPENED',**common)
    file=available_file(window,item)
    if not file:return response(request,False,'FILE_UNAVAILABLE',**common)
    if command=='reveal':
        try:
            if file.is_dir():
                from .explorer import reveal
                result=reveal(file)
            else:result=reveal_file(file)
        except OSError:return response(request,False,'FILE_UNAVAILABLE',**common)
        return response(request,True,'FILE_OPENED',focused=isinstance(result,dict) and result.get('focused',False),**common)
    elif command=='play':
        if file.is_dir():return response(request,False,'TASK_NOT_READY',**common)
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(file))):return response(request,False,'PLAYER_UNAVAILABLE',**common)
    return response(request,True,'FILE_OPENED',**common)
