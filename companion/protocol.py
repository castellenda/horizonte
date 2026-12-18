"""Versioned, bounded JSON framing shared by the browser host and application."""
import hashlib
import json
import re
import struct
import time
from urllib.parse import urlsplit

VERSION=1
MAX_BYTES=65536
MAX_AGE=7*86400
HOST_NAME='com.horizonte.downloader'

def validate(message,now=None):
    if not isinstance(message,dict) or set(message)-{'v','id','created','command','url','task_id','speakers','timecodes','speakers_expected','cursor','copy_token','format','height','download_type','mix_limit','clip_start','clip_end','clip_duration','theme','images','author','video_indexes'}:
        raise ValueError('INVALID_MESSAGE')
    if type(message.get('v')) is not int or message['v']!=VERSION:raise ValueError('PROTOCOL_VERSION')
    if not isinstance(message.get('id'),str) or not re.fullmatch(r'[a-f0-9]{32}',message['id']):raise ValueError('INVALID_ID')
    current=time.time() if now is None else now
    created=message.get('created')
    if type(created) is not int or not current-MAX_AGE<=created<=current+300:raise ValueError('EXPIRED_REQUEST')
    task_commands=('status','cancel','retry','reveal','play','task_open','transcript_status','transcript_open','transcript_reveal','transcript_text','images_status','images_reveal')
    if message.get('command') not in ('ping','enqueue','open','activate','assistant','transcribe','set_theme','save_images',*task_commands):raise ValueError('INVALID_COMMAND')
    command=message['command']
    if command=='enqueue':
        if 'height' in message and message['height'] is not None and (type(message['height']) is not int or message['height'] not in (2160,1440,1080,720,480,360)):raise ValueError('INVALID_MESSAGE')
        if 'format' in message and message['format'] not in ('mp4','mkv','mp3','m4a'):raise ValueError('INVALID_MESSAGE')
        if 'download_type' in message and message['download_type'] not in ('video','playlist','mix'):raise ValueError('INVALID_MESSAGE')
        if message.get('download_type')=='mix':
            if type(message.get('mix_limit')) is not int or message['mix_limit'] not in (10,20,50,100):raise ValueError('INVALID_MESSAGE')
        elif 'mix_limit' in message:raise ValueError('INVALID_MESSAGE')
        # v1.0.4: optional clip (whole seconds) chosen in the Companion; all three or none
        clip={k:message.get(k) for k in ('clip_start','clip_end','clip_duration') if k in message}
        if clip:
            if len(clip)!=3 or any(type(v) is not int for v in clip.values()):raise ValueError('INVALID_MESSAGE')
            if not 0<=clip['clip_start']<clip['clip_end']<=clip['clip_duration']<=172800:raise ValueError('INVALID_MESSAGE')
            if message.get('download_type') not in (None,'video'):raise ValueError('INVALID_MESSAGE')
    elif {'format','height','download_type','mix_limit','clip_start','clip_end','clip_duration'}&message.keys():raise ValueError('INVALID_MESSAGE')
    if command=='set_theme':
        if message.get('theme') not in ('light','dark','pink'):raise ValueError('INVALID_MESSAGE')
    elif 'theme' in message:raise ValueError('INVALID_MESSAGE')
    if command=='transcribe':
        if any(type(message.get(key)) is not bool for key in ('speakers','timecodes')):raise ValueError('INVALID_MESSAGE')
        # r6: optional speaker count (0 = automatic, 1-4); older extensions simply omit it
        if 'speakers_expected' in message and (type(message['speakers_expected']) is not int or message['speakers_expected'] not in (0,1,2,3,4)):raise ValueError('INVALID_MESSAGE')
    elif {'speakers','timecodes','speakers_expected'}&message.keys():raise ValueError('INVALID_MESSAGE')
    if command=='transcript_text':
        if 'cursor' in message and (type(message['cursor']) is not int or not 0<=message['cursor']<=2**40):raise ValueError('INVALID_MESSAGE')
        if 'copy_token' in message and (not isinstance(message['copy_token'],str) or not re.fullmatch(r'[a-f0-9]{32}',message['copy_token'])):raise ValueError('INVALID_ID')
    elif {'cursor','copy_token'}&message.keys():raise ValueError('INVALID_MESSAGE')
    if command=='save_images':
        # v1.0.5: photo addresses collected by the Companion in the user's browser (never cookies)
        images=message.get('images')
        if not isinstance(images,list) or not 1<=len(images)<=20 or not all(image_address(item) for item in images):raise ValueError('INVALID_MESSAGE')
        if 'author' in message and (not isinstance(message['author'],str) or not re.fullmatch(r'[A-Za-z0-9._]{0,64}',message['author'])):raise ValueError('INVALID_MESSAGE')
        # positions (1-based) of the items that are videos (carousel videos, saved as MP4)
        indexes=message.get('video_indexes',[])
        if not isinstance(indexes,list) or len(set(indexes))!=len(indexes) or not all(type(i) is int and 1<=i<=len(images) for i in indexes):raise ValueError('INVALID_MESSAGE')
    elif {'images','author','video_indexes'}&message.keys():raise ValueError('INVALID_MESSAGE')
    if message['command'] in task_commands:
        if not isinstance(message.get('task_id'),str) or not re.fullmatch(r'[a-f0-9]{32}',message['task_id']):raise ValueError('INVALID_ID')
    elif 'task_id' in message:raise ValueError('INVALID_MESSAGE')
    if message['command'] in ('enqueue','open','transcribe','save_images'):
        url=message.get('url')
        if not isinstance(url,str) or not 1<=len(url)<=8192 or any(ord(c)<32 for c in url):raise ValueError('INVALID_URL')
        parsed=urlsplit(url)
        if parsed.scheme not in ('http','https') or not parsed.hostname or parsed.username or parsed.password:raise ValueError('INVALID_URL')
        try:parsed.port
        except ValueError:raise ValueError('INVALID_URL') from None
    elif 'url' in message:raise ValueError('INVALID_MESSAGE')
    return dict(message)

def image_address(value):
    if not isinstance(value,str) or not 1<=len(value)<=4096 or any(ord(c)<32 for c in value):return False
    try:parsed=urlsplit(value);host=(parsed.hostname or '').lower()
    except ValueError:return False
    return parsed.scheme=='https' and not parsed.username and not parsed.password and (host.endswith('.cdninstagram.com') or host.endswith('.fbcdn.net'))

def fingerprint(message):
    return hashlib.sha256(json.dumps(message,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def encode(message):
    payload=json.dumps(message,ensure_ascii=False,separators=(',',':')).encode('utf-8')
    if not payload or len(payload)>MAX_BYTES:raise ValueError('MESSAGE_TOO_LARGE')
    return struct.pack('<I',len(payload))+payload

def read_exact(stream,length,allow_eof=False):
    data=bytearray()
    while len(data)<length:
        chunk=stream.read(length-len(data))
        if not chunk:
            if allow_eof and not data:return None
            raise ValueError('TRUNCATED_MESSAGE')
        data.extend(chunk)
    return bytes(data)

def read_frame(stream):
    header=read_exact(stream,4,True)
    if header is None:return None
    length=struct.unpack('<I',header)[0]
    if not 0<length<=MAX_BYTES:raise ValueError('MESSAGE_TOO_LARGE')
    return json.loads(read_exact(stream,length).decode('utf-8'))

def response(request,ok,code,**values):
    return dict(v=VERSION,id=request.get('id') if isinstance(request,dict) else None,ok=ok,code=code,**values)
