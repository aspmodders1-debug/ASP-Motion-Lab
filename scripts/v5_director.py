"""Optional unattended AI planner. Keys only from runner secrets. No AI-generated executable code."""
import argparse, json, os, sys, urllib.request, urllib.error
from pathlib import Path
from urllib.parse import urlsplit
from v5_plan import GUIDE, validate

def request(url, headers, body):
    if urlsplit(url).scheme!='https' or not urlsplit(url).hostname:
        raise ValueError('Provider URL must be HTTPS')
    req=urllib.request.Request(url,data=json.dumps(body).encode(),headers={'Content-Type':'application/json',**headers})
    # Prevent redirecting credentials to a different host.
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args,**kwargs): return None
    with urllib.request.build_opener(NoRedirect()).open(req,timeout=65) as res:
        return json.loads(res.read(2_000_000))

def make_plan(prompt):
    key=os.environ.get('DIRECTOR_API_KEY','').strip()
    if not key: raise RuntimeError('No director key configured')
    provider=os.environ.get('DIRECTOR_PROVIDER','gemini').strip().lower() or 'gemini'
    model=os.environ.get('DIRECTOR_MODEL','').strip()
    text=GUIDE+'\nCreate a new episode. '+prompt
    if provider=='gemini':
        model=model or 'gemini-3.5-flash-lite'
        if not all(c.isalnum() or c in '-_.' for c in model): raise ValueError('Bad model identifier')
        r=request('https://generativelanguage.googleapis.com/v1beta/models/'+model+':generateContent',
                  {'x-goog-api-key':key},{'contents':[{'parts':[{'text':text}]}],
                    'generationConfig':{'responseMimeType':'application/json','temperature':0.85,'maxOutputTokens':3500}})
        answer=''.join(p.get('text','') for p in r['candidates'][0]['content']['parts'] if not p.get('thought'))
    elif provider=='openai-compatible':
        model=model or 'openai/gpt-oss-20b:free'
        endpoint=os.environ.get('DIRECTOR_ENDPOINT','').strip()
        if not endpoint: raise ValueError('Set DIRECTOR_ENDPOINT')
        r=request(endpoint,{'Authorization':'Bearer '+key},{'model':model,'messages':[{'role':'user','content':text}],
                  'temperature':0.85,'max_tokens':3500})
        answer=r['choices'][0]['message']['content']
    else: raise ValueError('Unknown provider')
    answer=answer.strip()
    if answer.startswith('```'): answer=answer.split('\n',1)[1].rsplit('```',1)[0]
    return validate(json.loads(answer))

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);p.add_argument('--story',default='');a=p.parse_args()
    try: plan=make_plan(a.story)
    except Exception as e:
        # Don't print raw HTTP bodies or sensitive URLs/keys.
        print(f'AI director unavailable ({type(e).__name__}); using built-in V4.',file=sys.stderr);return 1
    a.output.write_text(json.dumps(plan,ensure_ascii=False));print('Validated V5 plan created');return 0
if __name__=='__main__': sys.exit(main())
