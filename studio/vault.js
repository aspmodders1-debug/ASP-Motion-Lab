"use strict";
/* Device-local encrypted credential store. The non-extractable key lives in
   this origin's IndexedDB; this is not a defence against a compromised origin
   or a person who can unlock/use the same browser profile. Never sync secrets. */
window.StudioVault=(()=>{
 const NAME="asp-motion-lab-device-v1", STORE="vault";
 let dbPromise=null, keyPromise=null, queue=Promise.resolve();
 const enc=new TextEncoder(), dec=new TextDecoder();
 function db(){
  if(!globalThis.indexedDB||!globalThis.crypto?.subtle) return Promise.reject(Error("Secure browser storage unavailable"));
  if(!dbPromise)dbPromise=new Promise((ok,fail)=>{
   const req=indexedDB.open(NAME,1);
   req.onupgradeneeded=()=>{if(!req.result.objectStoreNames.contains(STORE))req.result.createObjectStore(STORE)};
   req.onsuccess=()=>{const d=req.result;d.onversionchange=()=>{d.close();dbPromise=null;keyPromise=null};ok(d)};
   req.onerror=()=>fail(req.error);req.onblocked=()=>fail(Error("Storage blocked by another tab"));
  }).catch(e=>{dbPromise=null;throw e});
  return dbPromise;
 }
 async function read(id){const d=await db();return new Promise((ok,fail)=>{
  const tx=d.transaction(STORE,"readonly"),r=tx.objectStore(STORE).get(id);
  r.onsuccess=()=>ok(r.result);r.onerror=()=>fail(r.error);tx.onabort=()=>fail(tx.error);
 })}
 function key(){
  if(!keyPromise)keyPromise=(async()=>{
   const existing=await read("key");if(existing)return existing;
   const candidate=await crypto.subtle.generateKey({name:"AES-GCM",length:256},false,["encrypt","decrypt"]),d=await db();
   // Resolve key creation in one read-write transaction; multiple tabs cannot
   // overwrite the winning key and invalidate ciphertext.
   return new Promise((ok,fail)=>{
    const tx=d.transaction(STORE,"readwrite"),st=tx.objectStore(STORE),r=st.get("key");let chosen;
    r.onsuccess=()=>{chosen=r.result||candidate;if(!r.result)st.put(chosen,"key")};
    tx.oncomplete=()=>ok(chosen);tx.onerror=()=>fail(tx.error);tx.onabort=()=>fail(tx.error);
   })
  })().catch(e=>{keyPromise=null;throw e});
  return keyPromise;
 }
 async function load(){
  const record=await read("data");if(!record)return null;
  const k=await read("key");if(!k)throw Error("Device vault key unavailable");
  const plain=await crypto.subtle.decrypt({name:"AES-GCM",iv:record.iv},k,record.data);
  return JSON.parse(dec.decode(plain));
 }
 function enqueue(fn){const p=queue.catch(()=>{}).then(fn);queue=p;return p;}
 function save(state){
  const value=JSON.stringify(state);
  return enqueue(async()=>{
   const k=await key(),iv=crypto.getRandomValues(new Uint8Array(12));
   const data=await crypto.subtle.encrypt({name:"AES-GCM",iv},k,enc.encode(value));
   const d=await db();
   return new Promise((ok,fail)=>{const tx=d.transaction(STORE,"readwrite");tx.objectStore(STORE).put({iv,data},"data");tx.oncomplete=ok;tx.onerror=()=>fail(tx.error);tx.onabort=()=>fail(tx.error)});
  })
 }
 function clear(){return enqueue(async()=>{const d=await db();await new Promise((ok,fail)=>{const tx=d.transaction(STORE,"readwrite");tx.objectStore(STORE).clear();tx.oncomplete=ok;tx.onerror=()=>fail(tx.error);tx.onabort=()=>fail(tx.error)});keyPromise=null;})}
 return{load,save,clear};
})();
