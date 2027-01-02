/** Real Chromium viewport checks against the production build, using synthetic data only. */
import {createServer} from 'node:http'
import {spawn} from 'node:child_process'
import {existsSync,readFileSync,mkdtempSync,rmSync,writeFileSync,mkdirSync} from 'node:fs'
import {resolve,join,extname,dirname,basename} from 'node:path'
import {tmpdir} from 'node:os'
import {fileURLToPath} from 'node:url'
import {installFixtures} from './responsive-fixtures.mjs'
const root=resolve(dirname(fileURLToPath(import.meta.url)),'..'),dist=join(root,'dist'),artifacts=join(root,'.responsive-artifacts')
const binary=process.env.BROWSER_BIN||['C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe','/usr/bin/chromium','/usr/bin/google-chrome'].find(existsSync)
if(!binary||!existsSync(join(dist,'index.html')))throw new Error('Build frontend first and set BROWSER_BIN when Chromium is not installed in a standard location.')
const server=createServer((req,res)=>{let path=resolve(dist,'.'+decodeURIComponent(new URL(req.url,'http://localhost').pathname));if(!path.startsWith(dist+ '/')&&!path.startsWith(dist+'\\'))path=join(dist,'index.html');if(!existsSync(path)||!extname(path))path=join(dist,'index.html');try{const data=readFileSync(path);res.setHeader('Content-Type',({'.js':'application/javascript','.css':'text/css','.jpg':'image/jpeg','.png':'image/png','.html':'text/html'})[extname(path)]||'application/octet-stream');res.end(data)}catch{res.statusCode=404;res.end()}})
await new Promise(done=>server.listen(0,'127.0.0.1',done));const base=`http://127.0.0.1:${server.address().port}`
const profile=mkdtempSync(join(tmpdir(),'CampusOS-responsive-'))
const browser=spawn(binary,['--headless=new','--disable-gpu','--no-sandbox','--disable-dev-shm-usage','--renderer-process-limit=2','--no-first-run','--disable-background-networking','--disable-extensions','--remote-debugging-port=0',`--user-data-dir=${profile}`],{windowsHide:true,stdio:['ignore','ignore','pipe']})
let ws
try{
 const address=await new Promise((done,fail)=>{let text='';const timer=setTimeout(()=>fail(new Error('Browser did not start')),15000);browser.stderr.on('data',data=>{text+=data;const match=text.match(/DevTools listening on (ws:\/\/[^\s]+)/);if(match){clearTimeout(timer);done(match[1])}});browser.once('error',fail)})
 ws=new WebSocket(address);await new Promise((done,fail)=>{ws.onopen=done;ws.onerror=fail})
 let next=0;const pending=new Map(),errors=[]
 ws.onmessage=event=>{const message=JSON.parse(event.data);if(message.id){const entry=pending.get(message.id);if(entry){pending.delete(message.id);clearTimeout(entry.timer);message.error?entry.fail(new Error(message.error.message)):entry.done(message.result)}}else if(message.method==='Runtime.exceptionThrown')errors.push(message.params.exceptionDetails.exception?.description||message.params.exceptionDetails.text)}
 const send=(method,params={},sessionId)=>new Promise((done,fail)=>{const id=++next,timer=setTimeout(()=>{pending.delete(id);fail(new Error(`Browser command timed out: ${method}`))},30000);pending.set(id,{done,fail,timer});ws.send(JSON.stringify({id,method,params,...(sessionId?{sessionId}:{})}))})
 const {targetId}=await send('Target.createTarget',{url:'about:blank'}),{sessionId}=await send('Target.attachToTarget',{targetId,flatten:true})
 const call=(method,params)=>send(method,params,sessionId),evaluate=async(expression)=>{const value=await call('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(value.exceptionDetails)throw new Error(value.exceptionDetails.exception?.description||value.exceptionDetails.text);return value.result.value}
 await call('Page.enable');await call('Runtime.enable');await call('Network.enable');await call('Network.setBlockedURLs',{urls:['*fonts.googleapis.com*','*fonts.gstatic.com*']});await call('Page.addScriptToEvaluateOnNewDocument',{source:`(${installFixtures.toString()})()`})
 const searchOnly=process.argv.includes('--search-only')
 const pages=searchOnly?['/students','/subjects','/teachers','/admissions','/fees','/attendance','/audit-logs','/data-explorer']:['/dashboard','/sessions','/classes','/subjects','/teachers','/teachers/teacher','/teachers/teacher?tab=documents','/admissions','/students','/students/student','/students/student?tab=documents','/students/student?tab=attendance','/teachers/teacher?tab=schedule','/teachers/teacher?tab=experience','/students/student?tab=academics','/students/student?tab=fees','/students/student?tab=marks','/fees','/fees/structures','/attendance','/timetable','/events','/certificates','/sessions/rollover','/settings','/profile','/data-explorer','/data-migration','/audit-logs']
 const checks=[];let count=0
 async function visit(path,width,role='GLOBAL_ADMIN',modal,stage){
  errors.length=0
  await call('Emulation.setDeviceMetricsOverride',{width,height:820,deviceScaleFactor:1,mobile:width<1024});await call('Emulation.setTouchEmulationEnabled',{enabled:width<1024})
  await call('Page.navigate',{url:base+path+(path.includes('?')?'&':'?')+'qa_role='+role})
  await evaluate('new Promise(resolve=>setTimeout(resolve,450))')
  if(modal){const opened=await evaluate(`(()=>{const b=[...document.querySelectorAll('button')].find(b=>getComputedStyle(b).visibility!=='hidden'&&[b.textContent.trim().replace('+','').trim(),b.getAttribute('aria-label')].includes(${JSON.stringify(modal)}));b?.click();return !!b})()`);if(!opened)throw new Error(`Missing modal action ${modal} on ${path}`);await evaluate('new Promise(resolve=>setTimeout(resolve,150))')}
  if(stage){
   const action=stage==='individual'?`document.querySelectorAll('button')`:`document.querySelector('input[type=file]')`
   await evaluate(`(()=>{if(${JSON.stringify(stage)}==='individual'){[...document.querySelectorAll('button')].find(button=>button.textContent.trim()==='Per-entity files')?.click();return}const input=${action};const items=new DataTransfer();items.items.add(new File(['synthetic workbook'],'migration.xlsx',{type:'application/octet-stream'}));input.files=items.files;input.dispatchEvent(new Event('change',{bubbles:true}))})()`)
   await evaluate('new Promise(resolve=>setTimeout(resolve,100))')
   if(stage!=='individual'){
    await evaluate(`([...document.querySelectorAll('button')].find(button=>button.textContent.trim()==='Validate files')).click()`)
    await evaluate('new Promise(resolve=>setTimeout(resolve,200))')
    if(stage==='confirm'||stage==='complete'){
     await evaluate(`([...document.querySelectorAll('button')].find(button=>button.textContent.trim()==='Confirm & import')).click()`)
     await evaluate('new Promise(resolve=>setTimeout(resolve,100))')
    }
    if(stage==='complete'){
     await evaluate(`([...document.querySelectorAll('button')].find(button=>button.textContent.trim()==='Import records')).click()`)
     await evaluate('new Promise(resolve=>setTimeout(resolve,200))')
    }
   }
  }
  if(stage){const expected={preview:'Validation preview',errors:'Row-level errors',confirm:'Import these school records?',complete:'Import complete',individual:'Classes & sections'}[stage];const found=await evaluate(`document.body.textContent.includes(${JSON.stringify(expected)})`);if(!found)throw new Error('Migration workflow stage did not render: '+stage)}
  if(searchOnly)await evaluate(`new Promise(resolve=>{const started=Date.now();function ready(){if(document.querySelector('[data-search-field]')||Date.now()-started>5000)resolve();else setTimeout(ready,50)}ready()})`)
  const result=await evaluate(`(()=>{const width=${width},main=document.querySelector('[data-app-main]'),dialog=[...document.querySelectorAll('[role=dialog]')].at(-1),panel=dialog?.firstElementChild;const overflowing=[...document.querySelectorAll('[data-app-main] *')].filter(node=>{const r=node.getBoundingClientRect();if(r.width===0||getComputedStyle(node).visibility==='hidden')return false;return r.right>width+1&&!node.closest('.overflow-x-auto')}).slice(0,5).map(node=>({tag:node.tagName,class:node.className,right:Math.round(node.getBoundingClientRect().right)}));return {searchWidths:[...document.querySelectorAll('[data-search-field]')].filter(node=>node.getClientRects().length).map(node=>Math.round(node.getBoundingClientRect().width)),width,scroll:Math.max(document.body.scrollWidth,document.documentElement.scrollWidth),main:!!main,dialog:panel?{width:Math.round(panel.getBoundingClientRect().width),height:Math.round(panel.getBoundingClientRect().height)}:null,overflowing,text:document.body.innerText.slice(-250)}})()`)
  if(searchOnly&&!result.searchWidths.length||width>=640&&result.searchWidths.some(value=>Math.abs(value-240)>1)||result.scroll>width+1||errors.length||role!=='LOGIN'&&!result.main){mkdirSync(artifacts,{recursive:true});const shot=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});writeFileSync(join(artifacts,`failure-${count}.png`),Buffer.from(shot.data,'base64'));throw new Error(JSON.stringify({path,width,role,modal,result,errors:errors.slice(0,2)}))}
  if(width<1024&&path==='/dashboard'&&!modal){const navigation=await evaluate(`(()=>{document.querySelector('[aria-label="Open navigation"]')?.click();return new Promise(resolve=>setTimeout(()=>{const panel=document.querySelector('#app-navigation');const r=panel.getBoundingClientRect();const ok=r.left>=-1&&r.right<=innerWidth&&document.body.style.overflow==='hidden';panel.querySelector('[aria-label="Close navigation"]')?.click();resolve({ok,left:r.left,right:r.right,overflow:document.body.style.overflow})},300))})()`);if(!navigation.ok)throw new Error('Mobile navigation did not fit or freeze the background: '+JSON.stringify(navigation))}
  checks.push({path,width,role,modal:modal||null,stage:stage||null,searchWidths:result.searchWidths});if(++count%10===0)console.log(`Checked ${count} responsive pages/modals`)
 }
 for(const width of [320,375,768,1024,1440])for(const path of pages)await visit(path,width)
 if(!searchOnly){
 for(const role of ['CLASS_TEACHER','OFFICE_CLERK','FEE_COLLECTOR','ACADEMIC_CONTROLLER','VIEWER'])for(const width of [375,768])await visit('/dashboard',width,role)
 for(const width of [320,768,1440]){
  for(const [path,modal] of [['/sessions','Add'],['/classes','Add class'],['/subjects','Add subject'],['/teachers','Add teacher'],['/admissions','Enroll student'],['/fees/structures','Add component'],['/events','Add event'],['/certificates','Issue document'],['/students/student?tab=marks','Add result'],['/students/student?tab=documents','Upload document'],['/timetable','Edit Class 5 / A Monday period 1']])await visit(path,width,'GLOBAL_ADMIN',modal)
  for(const stage of ['preview','errors','confirm','complete','individual'])await visit('/data-migration'+(stage==='errors'?'?qa_import=errors':''),width,'GLOBAL_ADMIN',undefined,stage)
  for(const path of ['/root/dashboard','/root/schools','/root/schools/manage','/root/profile','/root/audit-logs'])await visit(path,width,'ROOT')
  await visit('/root/schools',width,'ROOT','Create school');await visit('/login',width,'LOGIN');await visit('/root/login',width,'LOGIN')
 }
 }
 mkdirSync(artifacts,{recursive:true});writeFileSync(join(artifacts,'report.json'),JSON.stringify({checks,passed:checks.length},null,2));console.log(searchOnly?`PASS: ${checks.length} real Chromium search-width checks across mobile, tablet and desktop.`:`PASS: ${checks.length} real Chromium responsive checks across mobile, tablet, desktop, role dashboards and modals.`)
 await send('Browser.close')
}finally{ws?.close();browser.kill();server.close();await new Promise(done=>setTimeout(done,400));const resolved=resolve(profile);if(dirname(resolved)===resolve(tmpdir())&&basename(resolved).startsWith('CampusOS-responsive-')){try{rmSync(resolved,{recursive:true,force:true,maxRetries:3,retryDelay:100})}catch{/* Browser may still be shutting down on Windows. */}}}
