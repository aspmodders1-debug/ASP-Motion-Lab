"use strict";
// V7 front-end validation: data only; GitHub's Python validator is authoritative.
function validateV7(p,cat){
 const bad=m=>{throw Error(m)};
 const txt=(v,n,k)=>{if(typeof v!=="string"||!v.trim()||v.length>n)bad("Invalid "+k);};
 const num=(v,a,b,k)=>{if(typeof v!=="number"||!Number.isFinite(v)||v<a||v>b)bad(k+" must be "+a+"–"+b);};
 const arr=(v,a,b,k)=>{if(!Array.isArray(v)||v.length<a||v.length>b)bad(k+" must have "+a+"–"+b+" items");};
 const pos=(v,k)=>{arr(v,2,2,k);num(v[0],45,595,k+" x");num(v[1],275,812,k+" y")};
 const id=v=>typeof v==="string"&&/^[a-z][a-z0-9_]{0,19}$/.test(v);
 const allowed=(v,list,k)=>{if(!list.includes(v))bad("Unsupported "+k+": "+v)};
 if(!p||p.version!==7||p.silent!==true)bad("V7 silent story plan required");
 txt(p.title,100,"title");txt(p.story,1400,"story");txt(p.lesson,200,"lesson");allowed(p.music,["soft","none"],"music");
 arr(p.scenes,5,12,"scenes");let sum=0,last=null;
 for(let i=0;i<p.scenes.length;i++){
  const s=p.scenes[i],k="Scene "+(i+1);allowed(s.world,cat.worlds,k+" world");num(s.seconds,1.6,7,k+" seconds");sum+=s.seconds;
  txt(s.beat,260,k+" visual beat");txt(s.change,200,k+" story change");if(last===s.change)bad(k+" repeats previous change");last=s.change;
  arr(s.actors,1,5,k+" actors");arr(s.objects||[],0,10,k+" objects");arr(s.actions,1,12,k+" actions");arr(s.focus,1,5,k+" focus");
  const actors=new Map(),props=new Map();for(const a of s.actors){if(!id(a.id)||actors.has(a.id))bad(k+" invalid/duplicate actor");allowed(a.kind,cat.cast,k+" actor kind");pos(a.pos,k+" actor pos");actors.set(a.id,a);}
  for(const a of s.objects||[]){if(!id(a.id)||actors.has(a.id)||props.has(a.id))bad(k+" invalid/duplicate object");allowed(a.kind,cat.props,k+" object kind");pos(a.pos,k+" object pos");props.set(a.id,a);}
  const ids=new Set([...actors.keys(),...props.keys()]);if(s.focus.some(f=>!ids.has(f)))bad(k+" focus ID missing");
  const busy=new Map();
  for(const a of s.actions){if(!actors.has(a.actor))bad(k+" missing action actor");allowed(a.verb,cat.actions,k+" action");num(a.at,0,s.seconds-.14,k+" action start");num(a.dur,.18,s.seconds,k+" action length");if(a.at+a.dur>s.seconds+.004)bad(k+" action runs after scene");
   const intervals=busy.get(a.actor)||[];if(intervals.some(([x,y])=>a.at<y-.004&&a.at+a.dur>x+.004))bad(k+" overlapping actions for "+a.actor);busy.set(a.actor,[...intervals,[a.at,a.at+a.dur]]);
   if(["walk","run","jump","slide","climb","fall","fly","drag","recoil","push","pull"].includes(a.verb))pos(a.to,k+" movement target");
   if(["attack","pickup","drop","give","press","open","push","pull","drag","catch","reveal","climb","block"].includes(a.verb)&&!ids.has(a.target))bad(k+" named target required");
   if(a.emotion)allowed(a.emotion,cat.emotions,k+" emotion");if(a.verb==="attack")allowed(a.power||"punch",cat.powers,k+" power");
   if(a.verb==="give"&&!actors.has(a.recipient))bad(k+" missing recipient");
   for(const e of a.effect||[]){if(!ids.has(e.target))bad(k+" missing effect target");allowed(e.state,cat.states,k+" effect state")}
  }
  if(i===0&&!s.actions.some(a=>a.at<=1&&!["idle","look","talk","think","cheer"].includes(a.verb)))bad("Need immediate visible action in first second");
 }
 if(sum<23.99||sum>60.01)bad("Total duration must be 24–60 seconds");
 if(JSON.stringify(p).length>58000)bad("Plan too large for GitHub workflow. Shorten the story.");
 return p;
}
if(typeof module!=="undefined")module.exports={validateV7};
