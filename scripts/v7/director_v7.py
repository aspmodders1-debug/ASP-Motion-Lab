"""Optional free-provider Story -> strict V7 JSON, no secrets or HTTP bodies logged."""
import os,json,urllib.request,urllib.error,argparse
from urllib.parse import urlsplit
from pathlib import Path
from plan_v7 import GUIDE,validate
def call(prompt):
 key=os.environ.get('DIRECTOR_API_KEY','').strip();model=os.environ.get('DIRECTOR_MODEL','').strip();provider=os.environ.get('DIRECTOR_PROVIDER','gemini').strip()
 if not key or not model:raise RuntimeError('No AI key/model configured. Use Studio with your own free provider or import an already authored plan.')
 if provider=='gemini':
  if not all(c.isalnum() or c in '-_.' for c in model):raise ValueError('Bad Gemini model identifier')
  url='https://generativelanguage.googleapis.com/v1beta/models/'+model+':generateContent'
  body={'contents':[{'parts':[{'text':prompt}]}],'generationConfig':{'temperature':.65,'maxOutputTokens':10000,'responseMimeType':'application/json'}};header={'x-goog-api-key':key}
 elif provider=='openai-compatible':
  url=os.environ.get('DIRECTOR_ENDPOINT','').strip();u=urlsplit(url)
  if u.scheme!='https' or not u.hostname or u.username or u.password or u.query or u.fragment or not u.path.endswith('/chat/completions'):raise ValueError('Invalid HTTPS Chat Completions endpoint')
  body={'model':model,'messages':[{'role':'user','content':prompt}],'temperature':.65,'max_tokens':10000};header={'Authorization':'Bearer '+key}
 else:raise ValueError('Unsupported provider')
 req=urllib.request.Request(url,data=json.dumps(body).encode(),headers={'Content-Type':'application/json',**header})
 class NoRedirect(urllib.request.HTTPRedirectHandler):
  def redirect_request(self,*a,**k):return None
 try:
  with urllib.request.build_opener(NoRedirect()).open(req,timeout=90) as r:result=json.loads(r.read(2500000))
 except urllib.error.HTTPError as e:raise RuntimeError('AI provider HTTP '+str(e.code)+'; check free-tier quota/model/key') from None
 except urllib.error.URLError:raise RuntimeError('AI provider network error') from None
 answer=''.join(p.get('text','') for p in result['candidates'][0]['content']['parts'] if not p.get('thought')) if provider=='gemini' else result['choices'][0]['message']['content']
 answer=answer.strip()
 if answer.startswith('```'):answer=answer.split('\n',1)[1].rsplit('```',1)[0]
 return json.loads(answer)
def make(story):
 p=GUIDE+'\nThe exact user story follows. Keep central goal, cast, causal action and ending, with no dialogue. Do not replace the requested story with a generic template.\n'+story
 data=call(p)
 try:return validate(data)
 except ValueError as e:
  fixed=call(GUIDE+'\nFix ONLY the invalid plan to meet constraints. Error: '+str(e)+'\nOriginal story: '+story+'\nPlan: '+json.dumps(data,ensure_ascii=False)[:45000])
  return validate(fixed)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--story-file',type=Path,required=True);a=p.parse_args()
 try:a.out.write_text(json.dumps(make(a.story_file.read_text()),ensure_ascii=False,indent=2))
 except Exception as e:raise SystemExit(str(e)[:500])
