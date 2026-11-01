import json,sys,time,resource,runpy
from ai_cuts import __main__ as engine
variant=sys.argv.pop(1)
if variant=='experimental':
 from ai_cuts_experiment.__main__ import run
 engine.run=run
Original=engine.MLX
class Measured(Original):
 def __init__(self,*a,**k):
  super().__init__(*a,**k);self.mx.reset_peak_memory();self.n=0
 def ask(self,prompt,deadline):
  self.n+=1;t=time.monotonic()
  try:
   out=super().ask(prompt,deadline)
   print(json.dumps(dict(event='llm_response',call=self.n,seconds=time.monotonic()-t,response=out),ensure_ascii=False),file=sys.stderr,flush=True)
   return out
  finally:
   print(json.dumps(dict(event='memory',call=self.n,mlx_peak_bytes=self.mx.get_peak_memory(),process_peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)),file=sys.stderr,flush=True)
engine.MLX=Measured
sys.exit(engine.main())
