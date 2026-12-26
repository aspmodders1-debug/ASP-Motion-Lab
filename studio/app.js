"use strict";
const $=id=>document.getElementById(id);
const REPO="aspmodders1-debug/ASP-Motion-Lab", GH="https://api.github.com/repos/"+REPO;
const WEB="https://github.com/"+REPO, PROVIDERS={
 gemini:{model:"gemini-3.5-flash-lite",url:"",keyUrl:"https://aistudio.google.com/apikey",hint:"Gemini native: text and image inputs. Account-specific free quota."},
 openrouter:{model:"",url:"https://openrouter.ai/api/v1/chat/completions",keyUrl:"https://openrouter.ai/keys",hint:"Choose an available free model ID. Reference mode requires vision support."},
 groq:{model:"",url:"https://api.groq.com/openai/v1/chat/completions",keyUrl:"https://console.groq.com/keys",hint:"Choose your account's free model ID. Reference mode requires vision support."},
 custom:{model:"",url:"",keyUrl:"",hint:"Supports HTTPS OpenAI-compatible Chat Completions endpoints with browser CORS. Other API protocols need an adapter."}
};
let mode="auto",cat=null,cat7=null,plan=null,busy=false,frames=[],ticket=null;
const catalogReady=fetch("catalog.json",{cache:"no-store"}).then(r=>{if(!r.ok)throw Error("Catalogue unavailable");return r.json()}).then(c=>{cat=c;return c});
const v7Ready=fetch("catalog-v7.json",{cache:"no-store"}).then(r=>{if(!r.ok)throw Error("V7 catalogue unavailable");return r.json()}).then(c=>{cat7=c;return c});
function status(msg,progress=0,error=false){$("status").textContent=msg;$("status").classList.toggle("error",error);$("progress").style.width=progress+"%";}
function setBusy(on){busy=on;for(const id of ["generate","plan-only","test-ai","test-github","fallback","apply-plan","sample-plan"])$(id).disabled=on;$("render").disabled=on||!plan;}
function errorMsg(e){return e instanceof Error?e.message:"Unexpected error";}
function safeLink(label,url){const a=document.createElement("a");a.textContent=label;a.className="secondary";a.target="_blank";a.rel="noopener noreferrer";a.href=url;return a}
function linkResult(label,url){$("result").replaceChildren(safeLink(label,url))}
function sleep(ms){return new Promise(resolve=>setTimeout(resolve,ms))}
function modeSet(m){mode=m;document.querySelectorAll("[data-mode]").forEach(b=>{b.classList.toggle("active",b.dataset.mode===m);b.setAttribute("aria-selected",String(b.dataset.mode===m))});$("reference-box").hidden=m!=="reference";$("mode-info").textContent=m==="auto"?"AI जुड़ा है तो नई कहानी plan होगी। बिना key दो authored examples उपलब्ध हैं।":m==="story"?"अपनी कहानी हिंदी या English में लिखें। AI उपलब्ध actions के अनुसार इसे adapt करेगा।":"अपनी reference video चुनें। AI sampled frames की timing, action और framing से एक नया original plot बनाएगा।";}
document.querySelectorAll("[data-mode]").forEach(b=>b.addEventListener("click",()=>modeSet(b.dataset.mode)));
function invalidatePlan(){plan=null;$("render").disabled=true;$("plan-view").hidden=true;$("plan-empty").hidden=false;$("plan-empty").textContent="Story changed. Generate or validate a fresh action plan.";$("duration").textContent="— SEC";$("plan-count").textContent="";}
$("story").addEventListener("input",invalidatePlan);
let profiles=Object.create(null),activeProvider="gemini",lastEndpoint="",vaultLoading=true,saveRevision=0;
function vaultStatus(message,error=false){$("vault-status").textContent=message;$("vault-status").classList.toggle("vault-error",error)}
function captureProfile(){profiles[activeProvider]={key:$("key").value.trim(),model:$("model").value.trim(),endpoint:$("endpoint").value.trim()}}
function restoreProvider(id){if(!Object.hasOwn(PROVIDERS,id))id="gemini";activeProvider=id;$("provider").value=id;
 const p=PROVIDERS[id],stored=profiles[id]||{};$("model").value=typeof stored.model==="string"?stored.model:p.model;
 $("endpoint").value=typeof stored.endpoint==="string"?stored.endpoint:p.url;lastEndpoint=$("endpoint").value.trim();
 $("endpoint-box").hidden=id==="gemini";$("key").value=typeof stored.key==="string"?stored.key:"";$("provider-hint").textContent=p.hint;$("key-link").hidden=!p.keyUrl;if(p.keyUrl)$("key-link").href=p.keyUrl;
}
function vaultState(){captureProfile();return{version:1,provider:activeProvider,profiles,token:$("token").value.trim()}}
function rememberFlag(on){try{localStorage.setItem("asp-studio-remember-v1",on?"yes":"no")}catch{}}
function saveConnections(){if(vaultLoading||!$("remember").checked)return Promise.resolve(false);const revision=++saveRevision;rememberFlag(true);vaultStatus("Saving encrypted keys…");
 return StudioVault.save(vaultState()).then(()=>{if(revision===saveRevision)vaultStatus("✓ Saved on this device. Safe to refresh.");return true}).catch(()=>{if(revision===saveRevision)vaultStatus("Could not save in this browser. Open Studio in normal Chrome (not incognito).",true);return false});
}
function providerSet(){captureProfile();restoreProvider($("provider").value);saveConnections();status("Provider changed. Saved credentials restored if available.");}
const vaultReady=(async()=>{
 for(const id of ["provider","model","endpoint","key","token","remember","save-keys","forget-keys"])$(id).disabled=true;
 try{let remember=true;try{remember=localStorage.getItem("asp-studio-remember-v1")!=="no"}catch{}$("remember").checked=remember;
  const saved=remember?await StudioVault.load():null;
  if(saved?.version===1 && saved.profiles&&typeof saved.profiles==="object"){for(const id of Object.keys(PROVIDERS)){const v=saved.profiles[id];if(v&&typeof v==="object")profiles[id]={key:typeof v.key==="string"?v.key:"",model:typeof v.model==="string"?v.model:PROVIDERS[id].model,endpoint:typeof v.endpoint==="string"?v.endpoint:PROVIDERS[id].url}}
   restoreProvider(saved.provider);$("token").value=typeof saved.token==="string"?saved.token:"";vaultStatus("✓ Saved connections restored from this device.");
  }else{restoreProvider("gemini");vaultStatus(remember?"Enter your keys once; they will save here automatically.":"Remember is off. Keys will not be saved.");}
 }catch{restoreProvider("gemini");vaultStatus("Saved connections could not be opened. You can enter and save them again.",true)}
 finally{vaultLoading=false;for(const id of ["provider","model","endpoint","key","token","remember","save-keys","forget-keys"])$(id).disabled=false}
})();
for(const id of ["key","model","token"])$(id).addEventListener("input",()=>{saveConnections()});
$("endpoint").addEventListener("input",()=>{const current=$("endpoint").value.trim();if(current!==lastEndpoint){if($("key").value){$("key").value="";vaultStatus("Endpoint changed; re-enter the key for this endpoint.")}lastEndpoint=current;}saveConnections()});
$("save-keys").onclick=()=>{if(!$("remember").checked){$("remember").checked=true;}saveConnections()};
$("remember").onchange=async()=>{const revision=++saveRevision;if($("remember").checked){await saveConnections();return}rememberFlag(false);try{await StudioVault.clear();if(revision===saveRevision)vaultStatus("Remember off. Saved keys removed; current tab still works.")}catch{if(revision===saveRevision)vaultStatus("Could not remove saved keys. Clear this site's browser data.",true)}};
$("forget-keys").onclick=async()=>{const revision=++saveRevision;profiles=Object.create(null);$("key").value="";$("token").value="";restoreProvider(activeProvider);try{await StudioVault.clear();if(revision===saveRevision)vaultStatus("✓ All saved credentials removed.")}catch{if(revision===saveRevision)vaultStatus("Could not remove saved keys. Clear this site's browser data.",true)}};

$("provider").addEventListener("change",providerSet);
document.querySelectorAll(".toggle").forEach(b=>b.onclick=()=>{const x=$(b.dataset.for);x.type=x.type==="password"?"text":"password";b.textContent=x.type==="password"?"Show":"Hide"});
function cfg(){const p=$("provider").value,key=$("key").value.trim(),model=$("model").value.trim();if(!key)throw Error("AI API key डालें।");if(!model)throw Error("Provider के dashboard से exact model ID डालें।");let url;
 if(p==="gemini"){if(!/^[\w.-]+$/.test(model))throw Error("Invalid Gemini model ID");url="https://generativelanguage.googleapis.com/v1beta/models/"+model+":generateContent"}
 else{try{url=new URL($("endpoint").value.trim());if(url.protocol!=="https:"||url.username||url.password||url.hash||url.search||!url.pathname.endsWith("/chat/completions"))throw Error();url=url.toString()}catch{throw Error("Valid HTTPS /chat/completions URL डालें।")}}
 return {p,key,model,url};
}
async function fetchJSON(url,opts,timeout=85000){let res;try{res=await fetch(url,{...opts,redirect:"error",cache:"no-store",referrerPolicy:"no-referrer",signal:AbortSignal.timeout(timeout)});}catch(e){throw Error(e.name==="TimeoutError"?"Request timeout. Retry once or change provider.":"Network/CORS failure. This provider may block browser API requests.");}
 if(!res.ok){if(res.status===429)throw Error("AI/Service rate limit (429). Wait or switch free provider.");if(res.status===401||res.status===403)throw Error("Access denied ("+res.status+"). Check key, model and permissions.");if(res.status===404)throw Error("Model, API endpoint or workflow not found (404).");throw Error("Service error ("+res.status+"). Check provider/model access.");}
 if(res.status===204)return null;return res.json();
}
async function aiCall(text,images=[],testing=false){const c=cfg(),body=c.p==="gemini"?{contents:[{parts:[{text},...images.flatMap(f=>[{text:"Reference frame at "+f.t+" sec"},{inlineData:{mimeType:"image/jpeg",data:f.data.split(",")[1]}}])]}],generationConfig:{temperature:testing?0.1:0.85,maxOutputTokens:testing?128:10000,...(testing?{}:{responseMimeType:"application/json"})}}:{model:c.model,messages:[{role:"user",content:images.length?[{type:"text",text},...images.flatMap(f=>[{type:"text",text:"Reference frame at "+f.t+" sec"},{type:"image_url",image_url:{url:f.data}}])]:text}],temperature:testing?0.1:0.85,max_tokens:testing?128:10000};
 const headers={"Content-Type":"application/json",...(c.p==="gemini"?{"x-goog-api-key":c.key}:{Authorization:"Bearer "+c.key})};
 const r=await fetchJSON(c.url,{method:"POST",headers,body:JSON.stringify(body)});
 let answer=c.p==="gemini"?r?.candidates?.[0]?.content?.parts?.filter(x=>!x.thought).map(x=>x.text||"").join(""):r?.choices?.[0]?.message?.content;
 if(testing)return "AI connection successful";
 if(typeof answer!=="string"||!answer.trim())throw Error("Provider returned no scene plan. Try a different model.");
 return answer.trim();
}
function validate(p){if(p?.version===7){if(!cat7)throw Error("V7 catalogue still loading");return validateV7(p,cat7)}if(!cat)throw Error("Catalogue still loading");if(!p||typeof p!=="object"||Array.isArray(p))throw Error("Plan must be a JSON object");const label=(x,n,k)=>{if(typeof x!=="string"||!x.trim()||x.length>n)throw Error("Invalid "+k);return x.trim()};const int=(x,m,k)=>{if(!Number.isInteger(x)||x<0||x>=m)throw Error("Invalid "+k);return x};
 if(!Array.isArray(p.scenes)||p.scenes.length<5||p.scenes.length>9)throw Error("Need 5–9 scenes");
 const scenes=p.scenes.map((s,i)=>{if(!s||typeof s!=="object"||!cat.actions.includes(s.action)||(i===p.scenes.length-1?s.action!=="final":s.action==="final"))throw Error("Invalid action in scene "+(i+1));if(typeof s.seconds!=="number"||!Number.isFinite(s.seconds)||s.seconds<3.5||s.seconds>9)throw Error("Scene length must be 3.5–9 seconds");return{action:s.action,world:int(s.world,cat.worlds.length,"world"),seconds:Math.round(s.seconds*30)/30,beat:label(s.beat,180,"beat")}});
 const sum=scenes.reduce((a,s)=>a+s.seconds,0);if(sum<30-1e-7||sum>50+1e-7)throw Error("Total duration must be 30–50 seconds");if(new Set(scenes.slice(0,-1).map(s=>s.action)).size<3)throw Error("At least three different actions required");return{title:label(p.title,100,"title"),plot:label(p.plot,500,"plot"),palette:int(p.palette,4,"palette"),creature:int(p.creature,10,"creature"),twist:int(p.twist,5,"twist"),ending:int(p.ending,5,"ending"),scenes}
}
function parsePlan(raw){let s=raw.trim().replace(/^```(?:json)?\s*/i,"").replace(/\s*```$/,"");return validate(JSON.parse(s))}
function showPlan(p){plan=p;$("json-plan").value=JSON.stringify(p,null,2);$("plan-empty").hidden=true;$("plan-view").hidden=false;$("plan-title").textContent=p.title;$("plan-plot").textContent=p.version===7?p.story+" • सीख: "+p.lesson:p.plot;$("duration").textContent=p.scenes.reduce((a,s)=>a+s.seconds,0).toFixed(1)+" SEC";$("plan-count").textContent=p.scenes.length+" scenes";let t=0;const list=$("scene-list");list.replaceChildren();p.scenes.forEach((s,i)=>{const card=document.createElement("div");card.className="scene";const top=document.createElement("div");top.className="top";top.textContent=String(i+1).padStart(2,"0")+" · "+t.toFixed(1)+"s → "+(t+s.seconds).toFixed(1)+"s";t+=s.seconds;const name=document.createElement("strong");name.textContent=p.version===7?s.world.replaceAll("_"," ").toUpperCase():s.action.toUpperCase()+" / "+cat.worlds[s.world];const beat=document.createElement("p");beat.textContent=s.beat;card.append(top,name,beat);if(p.version===7){const result=document.createElement("p");result.textContent="Result: "+s.change;const detail=document.createElement("small");detail.textContent=s.actions.map(a=>a.at.toFixed(1)+"s "+a.actor+" "+a.verb+(a.target?" → "+a.target:"")+" ("+(a.emotion||"neutral")+")").join(" · ");card.append(result,detail)}list.append(card)});$("render").disabled=busy;}
function eventOnce(el,event,timeout=12000){return new Promise((resolve,reject)=>{const timer=setTimeout(()=>{cleanup();reject(Error("Cannot decode this video."))},timeout);const success=()=>{cleanup();resolve()};const fail=()=>{cleanup();reject(Error("Video decode failed. Try MP4 H.264."))};function cleanup(){clearTimeout(timer);el.removeEventListener(event,success);el.removeEventListener("error",fail)}el.addEventListener(event,success,{once:true});el.addEventListener("error",fail,{once:true})})}
async function sampleVideo(file){if(file.size>100*1024*1024)throw Error("Reference max 100 MB. Compress video first.");const v=document.createElement("video"),url=URL.createObjectURL(file);v.muted=true;v.preload="auto";v.playsInline=true;try{let wait=eventOnce(v,"loadeddata");v.src=url;await wait;if(!Number.isFinite(v.duration)||v.duration<1||v.duration>180)throw Error("Reference video should be 1–180 seconds.");const canvas=document.createElement("canvas"),scale=Math.min(1,480/Math.max(v.videoWidth,v.videoHeight));canvas.width=Math.round(v.videoWidth*scale);canvas.height=Math.round(v.videoHeight*scale);const c=canvas.getContext("2d");const out=[];const n=Math.min(18,Math.max(3,Math.ceil(v.duration*2)));for(let i=0;i<n;i++){const t=Math.min(v.duration-.05,(i+.3)/n*v.duration);if(Math.abs(v.currentTime-t)>.02){wait=eventOnce(v,"seeked");v.currentTime=t;await wait;}c.drawImage(v,0,0,canvas.width,canvas.height);out.push({t:t.toFixed(2),data:canvas.toDataURL("image/jpeg",.68)});$("reference-status").textContent="Frames "+(i+1)+"/"+n+" prepared";}return out}finally{v.removeAttribute("src");v.load();URL.revokeObjectURL(url)}}
$("reference").onchange=()=>{frames=[];$("reference-status").textContent=$("reference").files[0]?.name||"No file selected"};
function ghToken(){const token=$("token").value.trim();if(!token)throw Error("GitHub Actions token डालें।");return token}
async function github(path,method="GET",body){return fetchJSON(GH+path,{method,headers:{Authorization:"Bearer "+ghToken(),Accept:"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28",...(body?{"Content-Type":"application/json"}:{})},...(body?{body:JSON.stringify(body)}:{})},30000)}
async function doRender(){const p=validate(plan);ghToken();const v7=p.version===7,workflow=v7?"custom-story-v7.yml":"studio-render.yml",prefix=v7?"V7 • ":"Studio • ";ticket="studio-"+crypto.randomUUID().replaceAll("-","").slice(0,20);$("result").replaceChildren();status("Sending validated action plan to GitHub…",30);
 await github("/actions/workflows/"+workflow+"/dispatches","POST",{ref:"main",inputs:v7?{ticket,mode:"plan",plan:JSON.stringify(p)}:{ticket,plan:JSON.stringify(p)}});
 status("Render requested. Finding GitHub job…",40);linkResult("Open render workflow",WEB+"/actions/workflows/"+workflow);
 let run=null;for(let i=0;i<24;i++){await sleep(5000);const r=await github("/actions/workflows/"+workflow+"/runs?event=workflow_dispatch&per_page=20");run=r.workflow_runs?.find(x=>x.display_title===prefix+ticket);if(run)break;}
 if(!run){status("GitHub accepted the request. Open workflow to monitor.",50);return}
 const link=WEB+"/actions/runs/"+run.id;linkResult("Open this render job",link);for(let i=0;i<100;i++){const r=await github("/actions/runs/"+run.id);if(r.status==="completed"){if(r.conclusion!=="success")throw Error("Render finished: "+r.conclusion+". Open the linked job to inspect logs.");const ar=await github("/actions/runs/"+run.id+"/artifacts");const result=ar.artifacts?.find(a=>!a.expired&&a.name.startsWith(v7?"V7-Story-":"Studio-Video-"));if(!result){status("Render succeeded. Open job for artifacts.",100);return}status("Render finished. Download MP4, storyboard and QA; review before posting.",100);$("result").replaceChildren(safeLink("Download video ZIP",link+"/artifacts/"+result.id),safeLink("Open render report",link));return}status("GitHub: "+r.status+" · Rendering action, expressions and matched sound…",r.status==="in_progress"?72:50);await sleep(7000)}
 status("Render still running. Open linked job; it continues even if this tab closes.",75);
}
async function controlled(fn){if(busy)return;setBusy(true);try{await vaultReady;await catalogReady;await v7Ready;await fn()}catch(e){status(errorMsg(e),0,true);$("status").scrollIntoView({behavior:"smooth",block:"nearest"})}finally{setBusy(false)}}
async function generate(render){await controlled(async()=>{invalidatePlan();if(render)ghToken();const story=$("story").value.trim();if(mode==="story"&&!story)throw Error("Story mode में कहानी लिखें।");let images=[];if(mode==="reference"){const file=$("reference").files[0];if(!file)throw Error("Reference video चुनें।");status("Sampling video frames on this phone…",9);images=await sampleVideo(file)}
 if(mode==="auto"&&!$("key").value.trim()){const idx=(Number(localStorage.getItem("asp-v7-auto-index")||0))%cat7.demos.length;localStorage.setItem("asp-v7-auto-index",String(idx+1));showPlan(validate(cat7.demos[idx]));status("Loaded authored V7 story; without AI these are finite presets.",28);if(render)await doRender();return}
 cfg();status("AI building actual actor, object and action timeline…",15);$("result").replaceChildren();const extra=mode==="reference"?"Use the sampled frames for style/pacing only; invent an original plot.":mode==="story"?"Preserve the provided story's cast, goal, conflict and payoff in actual rendered actions.":"Invent a fresh understandable original plot with an earned twist.";
 let raw=await aiCall(cat7.guide+"\n"+extra+"\nVariation seed: "+crypto.randomUUID()+"\nUser direction: "+(story||"(none)"),images);let p;try{p=parsePlan(raw);if(p.version!==7)throw Error("V7 plan required")}catch(e){status("Fixing invalid scene plan (one retry)…",22);raw=await aiCall(cat7.guide+"\nFix the plan without replacing my story. Error: "+errorMsg(e)+"\nOriginal story: "+story+"\nPlan: "+raw.slice(0,40000)+"\nReturn valid JSON only.");p=parsePlan(raw);if(p.version!==7)throw Error("Provider failed to make a V7 plan. Edit JSON or change model.")}
 showPlan(p);status("Action plan validated. "+(render?"Starting render…":"Review every scene before rendering."),28);if(render)await doRender();
 })}
$("generate").onclick=()=>generate(true);$("plan-only").onclick=()=>generate(false);$("render").onclick=()=>controlled(doRender);
$("test-ai").onclick=()=>controlled(async()=>{status("Testing selected AI model…",10);await aiCall("Reply OK.",[],true);status("AI key/model connection successful.",18)});
$("test-github").onclick=()=>controlled(async()=>{status("Checking GitHub access…",10);const w=await github("/actions/workflows/custom-story-v7.yml");status("GitHub repository workflow found: "+w.state+". Dispatch requires Actions write permission.",18)});
$("sample-plan").onclick=()=>controlled(async()=>{showPlan(validate(cat7.demos[0]));status("Loaded V7 example action plan.",25)});
$("apply-plan").onclick=()=>controlled(async()=>{showPlan(parsePlan($("json-plan").value));status("JSON validated. Ready to render.",28)});
$("download-plan").onclick=()=>{if(!plan){status("Generate or validate a plan first.",0,true);return;}const a=document.createElement("a"),u=URL.createObjectURL(new Blob([JSON.stringify(plan,null,2)],{type:"application/json"}));a.href=u;a.download="Director-Plan.json";a.click();setTimeout(()=>URL.revokeObjectURL(u),1000)};
$("fallback").onclick=()=>controlled(async()=>{const idx=(Number(localStorage.getItem("asp-v7-auto-index")||0))%cat7.demos.length;localStorage.setItem("asp-v7-auto-index",String(idx+1));showPlan(validate(cat7.demos[idx]));await doRender()});
window.addEventListener("pagehide",()=>{frames=[]});

