import sys,os,json,ssl,urllib.request,urllib.error
from pathlib import Path
I=Path(sys.argv[1]);O=Path(sys.argv[2]);sys.path.insert(0,str(I/'advanced-runtime'))
for k in ('SSL_CERT_FILE','REQUESTS_CA_BUNDLE','CURL_CA_BUNDLE','NODE_EXTRA_CA_CERTS','PYTHONHOME','PYTHONPATH'):os.environ.pop(k,None)
from app.installation import configure_environment
configure_environment(I)
ca=Path(os.environ['SSL_CERT_FILE']);context=ssl.create_default_context(cafile=str(ca));report=dict(passed=False,python=sys.executable,ca_bundle=str(ca),explicit_bundled_ca_only=True,verification_required=context.verify_mode==ssl.CERT_REQUIRED)
try:
 try:
  with urllib.request.urlopen('https://example.org/',context=context,timeout=45) as response:report['http_status']=response.status
 except urllib.error.HTTPError as error:report['http_status']=error.code
 report['tls_verified']=True;report['passed']=True
except Exception as e:report['error']=str(e)
(O/'tls.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report));raise SystemExit(not report['passed'])
