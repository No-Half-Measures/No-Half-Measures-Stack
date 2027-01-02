// Game development views. All project text goes through textContent.
function ui(parent,tag,cls,text){
 const el=add(parent,tag,text)
 if(cls)el.className=cls
 return el
}
function act(parent,label,fn,cls=''){
 const button=ui(parent,'button',cls,label)
 button.type='button';button.onclick=fn
 return button
}
function showReplay(parent,id){
 const r=d.items[id].replay
 if(!r)return
 const block=ui(parent,'details','repro')
 ui(block,'summary','', 'Bug replay'+(r.build?' · '+r.build:''))
 ui(block,'p','',r.steps)
 if(r.clip)act(block,'▶ Play recording',()=>playClip(r.clip,d.items[id].title,id))
 if(r.logs)ui(block,'pre','',r.logs)
 return block
}
const devViews={
 Board:['Work board','M3 4h18v16H3zM9 4v16m6-16v16'],
 Test:['Playtest','M8 5h8m-8 0V3h8v2m1 0h3v16H4V5h3m1 8 3 3 5-6'],
 Issues:['Known issues','M12 3 2 20h20ZM12 9v5m0 3v.2'],
 Goals:['Milestones','M5 22V3m0 1c6-5 9 5 15 0v10c-6 5-9-5-15 0'],
 Builds:['Build history','m3 7 9-5 9 5v10l-9 5-9-5ZM3 7l9 5 9-5m-9 5v10M8 4l9 5'],
 Health:['Game health','M2 12h5l3-9 4 18 3-9h5'],
 Compare:['Before & after','M12 2v20M8 5H3v14h5m8-14h5v14h-5'],
 Wiki:['Design wiki','M12 6C9 4 5 4 2 5v14c4-1 7-1 10 1 3-2 6-2 10-1V5c-3-1-7-1-10 1v14'],
 Assets:['Asset library','M3 3h7v7H3zm11 0h7v7h-7zM3 14h7v7H3zm11 0h7v7h-7z']
}
const devRoot=$('#studio'),rail=$('#rail')
let devPage='Board',comparePair='',splitAt=50,assetKind='',assetQuery='',wikiQuery='',issueKind='',wikiPage=''
function goDev(key){
 devPage=key
 $('#original').hidden=key!=='Board'
 devRoot.hidden=key==='Board'
 for(const b of rail.querySelectorAll('[data-page]'))b.setAttribute('aria-pressed',String(b.dataset.page===key))
 closeSections()
 refreshStudio()
}
function closeSections(){
 const toggle=$('#sectionToggle'),menu=$('#sectionMenu')
 if(!toggle)return
 const current=menu.querySelector('[aria-pressed=true]')
 const focus=menu.contains(document.activeElement)
 toggle.firstElementChild.textContent=current?devViews[devPage][0]:'More'
 toggle.classList.toggle('selected',!!current)
 toggle.setAttribute('aria-expanded','false')
 if(focus)toggle.focus({preventScroll:true})
}
function customizeDashboard(apply){
 const modal=devBox()
 modal.id='layoutSettings'
 modal.setAttribute('aria-labelledby','layoutTitle')
 ui(modal,'h2','','Customize dashboard').id='layoutTitle'
 ui(modal,'p','',d.demo?'Choose what to show in the demo. Reload to reset the layout.':'Choose what to show for this project in this browser. Hidden sections keep their data. Running agents continue working.')
 const checks=new Map()
 function group(title,entries){
  const box=ui(modal,'fieldset')
  ui(box,'legend','',title)
  for(const [key,name] of entries){
   if(d.demo&&key==='Agents')continue
   const label=ui(box,'label')
   const input=ui(label,'input')
   input.type='checkbox';input.value=key;input.checked=!hiddenParts.has(key)
   label.append(name)
   checks.set(key,input)
  }
  return box
 }
 group('Navigation',Object.entries(devViews).filter(([key])=>key!=='Board').map(([key,[name]])=>[key,name]))
 group('Work board',[['Play',d.demo?'Review clip button':'Play game button'],['Agents','Agent sessions and badges'],['Gallery','Screenshots sidebar'],['Changes','Recent changes']])
 const master=checks.get('Agents'),modes=new Map()
 if(master){
  const agents=group('Agents',[])
  agents.id='agentModes'
  ui(agents,'small','',document.body.dataset.token
   ?'Auto checks for installed agents on reload. Choose Show for setup help.'
   :'Open dashboard.cmd checks for installed agents. In this file, Auto hides agents. Choose Show to display one.')
  const choices=Object.entries(localProviders).map(([key,p])=>[key,p.name])
  for(const [id,name] of [['t3','T3 Code'],...choices]){
   const label=ui(agents,'label','',name)
   const select=ui(label,'select')
   select.name=id
   const status=!document.body.dataset.token?'offline':installedAgents.has(id)?'detected':'not found'
   select.add(new Option('Auto · '+status,'auto'))
   select.add(new Option('Show','show'))
   select.add(new Option('Hide','hide'))
   select.value=agentMode(id)
   modes.set(id,select)
  }
  act(agents,'Use Auto for all agents',()=>modes.forEach(select=>select.value='auto'))
  master.onchange=()=>{agents.hidden=!master.checked}
  master.onchange()
 }
 const error=ui(modal,'div','devError')
 error.setAttribute('role','alert')
 const actions=ui(modal,'div','devLine')
 act(actions,'Show all',()=>{
  checks.forEach(input=>input.checked=true)
  modes.forEach(select=>select.value='show')
  if(master)master.onchange()
 })
 act(actions,'Cancel',()=>modal.close())
 act(actions,d.demo?'Apply layout':'Save layout',()=>{
  const hidden=[...checks.keys()].filter(key=>!checks.get(key).checked)
  for(const [id,select] of modes){
   if(select.value==='hide')hidden.push('agent:'+id)
   if(select.value==='show')hidden.push('showAgent:'+id)
  }
  try{if(!d.demo)localStorage.setItem(layoutKey,JSON.stringify(hidden))}
  catch{error.textContent='Could not save the layout. Allow storage for this site and try again.';return}
  hiddenParts=new Set(hidden)
  modal.close()
  apply()
 },'primary')
 modal.showModal()
}
function initStudio(){
 if(d.demo)return
 rail.hidden=false
 $('#shell').classList.add('withRail')
 rail.setAttribute('role','navigation');rail.setAttribute('aria-label','Game development')
 for(const [key,[name,path]] of Object.entries(devViews)){
 if(['Board','Builds','Wiki'].includes(key))ui(rail,'small','',{Board:'Production',Builds:'Release',Wiki:'Resources'}[key])
 const btn=act(rail,'',()=>goDev(key))
 btn.dataset.page=key
 btn.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="'+path+'"/></svg>'
 ui(btn,'span','',name)
 ui(btn,'span','railCount')
 }
 const play=act(rail,'▶  Play game',()=>launchBuild(d.studio?.builds?.[0]),'primary')
 play.id='playGame'
 const sections=[...rail.children].filter(el=>el!==play)
 const toggle=act(rail,'',()=>{
 const open=toggle.getAttribute('aria-expanded')==='true'
 toggle.setAttribute('aria-expanded',String(!open))
 })
 toggle.id='sectionToggle'
 toggle.setAttribute('aria-controls','sectionMenu')
 ui(toggle,'span')
 toggle.insertAdjacentHTML('beforeend','<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>')
 const menu=ui(rail,'div')
 menu.id='sectionMenu'
 const customize=act(rail,'Customize dashboard',()=>customizeDashboard(()=>{
  layout()
  goDev(hiddenParts.has(devPage)?'Board':devPage)
  draw()
  pollAgents();refreshThreads()
  const trigger=compact.matches?toggle:customize
  trigger.focus()
 }))
 customize.id='customize'
 const compact=matchMedia('(max-width:1140px)'),medium=matchMedia('(min-width:850px)'),small=matchMedia('(min-width:600px)')
 function layout(){
 const direct=medium.matches?['Board','Test','Issues','Goals']:small.matches?['Board','Test']:[]
 const focused=document.activeElement
 const hadFocus=rail.contains(focused)
 rail.replaceChildren()
 menu.replaceChildren()
 $('#original section').classList.toggle('noGallery',hiddenParts.has('Gallery'))
 $('#log').parentElement.hidden=hiddenParts.has('Changes')
 if(compact.matches)rail.append(play)
 let heading
 for(const el of sections){
 if(el.tagName==='SMALL'){heading=el;continue}
 const key=el.dataset.page
 el.hidden=hiddenParts.has(key)
 const target=compact.matches&&!direct.includes(key)?menu:rail
 if(heading&&!el.hidden&&(!compact.matches||target===menu)){target.append(heading);heading=null}
 target.append(el)
 }
 if(compact.matches){menu.append(customize);rail.append(toggle,menu)}
 else rail.append(play,customize)
 closeSections()
 if(hadFocus){
 let next=focused
 if(menu.contains(focused))next=toggle
 if(focused===toggle&&!compact.matches)next=rail.querySelector('[aria-pressed=true]')
 next?.focus({preventScroll:true})
 }
 }
 for(const query of [compact,medium,small])query.addEventListener('change',layout)
 function dismiss(e){
 if(toggle.getAttribute('aria-expanded')==='true'&&!menu.contains(e.target)&&!toggle.contains(e.target))closeSections()
 }
 document.addEventListener('click',dismiss)
 document.addEventListener('focusin',dismiss)
 rail.addEventListener('keydown',e=>{
 if(e.key==='Escape'&&toggle.getAttribute('aria-expanded')==='true'){
 e.preventDefault();closeSections()
 }
 })
 layout()
 goDev('Board')
}
async function studioRequest(path,body){
 const res=await fetch('/'+path,{method:'POST',headers:{'Content-Type':'application/json','X-Board':token},body:JSON.stringify({...body,projectId:d.projectId})})
 if(!res.ok)throw Error('Could not save. Check the launcher and the selected project.')
 const result=await res.json()
 if(result.error)throw Error(result.error)
 return result
}
function devBox(){
 const modal=ui(document.body,'dialog','devBox')
 modal.onclose=()=>modal.remove()
 return modal
}
function launchBuild(build){
 if(!build){goDev('Builds');return}
 const modal=devBox()
 ui(modal,'h2','','Play '+build.name+'?')
 ui(modal,'p','',build.path)
 const count=knownIssues().length
 if(count&&!hiddenParts.has('Issues'))act(modal,'Review '+count+' known issue'+(count===1?'':'s'),()=>{modal.close();goDev('Issues')})
 ui(modal,'p','',token?'This runs the game on your computer. Only launch builds you trust.':'Launch builds from Open dashboard.cmd.')
 const error=ui(modal,'p','devError')
 const actions=ui(modal,'div','devLine')
 act(actions,'Cancel',()=>modal.close())
 if(token){
 const start=act(actions,'▶ Launch build',async()=>{
 start.disabled=true
 try{await studioRequest('play',{id:build.id,digest:build.digest});modal.close()}
 catch(e){error.textContent=e.message;start.disabled=false}
 },'primary')
 }
 modal.showModal()
}
function taskLine(parent,id){
 const item=d.items[id]
 if(!item)return
 const row=ui(parent,'div','devLine taskLine')
 add(row,'i',labels[item.status],item.status)
 taskAnchor(row,id,item.title)
 return row
}
function studioEditor(kind,record={},id=''){
 const modal=devBox(),form=ui(modal,'form'),revision=d.revision
 ui(form,'h2','',{wiki:'Design page',milestone:'Milestone',health:'Record measurements',replay:'Bug replay'}[kind])
 const fields={}
 function field(key,label,type='text',max=160){
 const wrap=ui(form,'label','',label)
 const box=ui(wrap,type==='area'?'textarea':type==='select'?'select':'input')
 box.name=key;box.maxLength=max
 if(type==='number'){box.type='number';box.min='0';box.step=key==='errors'?'1':'any'}
 if(type==='area')box.rows=kind==='wiki'?10:4
 box.value=record[key]??''
 fields[key]=box
 return box
 }
 if(['wiki','milestone'].includes(kind)){
 const title=field('name','Title');title.required=true;title.readOnly=!!record.name
 field('text',kind==='wiki'?'Design notes':'Goal','area',32000).required=kind==='wiki'
 if(kind==='milestone'){
 ui(form,'strong','','Included tasks')
 const box=ui(form,'div','devChecks')
 if(!rows.length)ui(box,'p','','Add tasks to the board first, then choose which belong to this milestone.')
 for(const [key,t] of rows){
 const line=ui(box,'label'),check=ui(line,'input')
 check.type='checkbox';check.value=key;check.checked=!!record.items?.includes(key)
 line.append(t.title)
 }
 }
 }else{
 const version=field('build','Game version')
 if(!record.build)version.value=d.studio?.builds?.[0]?.name||''
 if(kind==='replay'){
 field('steps','Steps to reproduce','area',6000).required=true
 field('logs','Log excerpt · remove private information','area',24000)
 const select=field('clip','Recording','select')
 select.add(new Option('No clip',''))
 const sources=new Set()
 for(const item of [d.items[id],...(threads[id]||[])])for(const src of item.clips||[]){
 if(sources.has(src))continue
 sources.add(src)
 select.add(new Option(item.clipDetails?.[src]?.caption||'Clip '+sources.size+' · '+(item.text||'Task').slice(0,50),src))
 }
 select.value=record.clip||''
 ui(form,'p','','Attach a clip to your task feedback first.')
 }else{
 field('scenario','Test scenario and device').value='Gameplay'
 for(const [key,label] of Object.entries(metricNames))field(key,label,'number')
 ui(form,'p','','Leave unmeasured fields blank. Use the same scenario and device for comparisons.')
 }
 }
 const error=ui(form,'p','devError');error.setAttribute('role','alert')
 const footer=ui(form,'div','devLine')
 act(footer,'Cancel',()=>modal.close())
 const save=ui(footer,'button','primary','Save')
 form.onsubmit=async e=>{
 e.preventDefault()
 const change={kind,revision,...Object.fromEntries(Object.entries(fields).map(([k,v])=>[k,v.value]))}
 if(kind==='milestone')change.item=Array.from(form.querySelectorAll('input:checked'),el=>el.value)
 if(kind==='replay')change.item=id
 if(!record.name&&change.name&&d.studio?.[kind]?.some(r=>r.name.toLowerCase()===change.name.trim().toLowerCase())){
 error.textContent='That title already exists. Edit the existing entry or choose another title.';return
 }
 save.disabled=true
 try{
 const next=await studioRequest('studio',change)
 if(kind==='wiki'){wikiPage=change.name.trim();wikiQuery=''}
 syncBoard(next);modal.close()
 }catch(e){error.textContent=e.message;save.disabled=false}
 }
 modal.showModal()
}
function devEmpty(text,command){
 const box=ui(devRoot,'div','devEmpty')
 ui(box,'p','',text)
 if(command)ui(box,'code','',command)
}
function knownIssues(){
 return rows.filter(([,t])=>['bug','issue'].includes(t.kind)&&t.status!=='done')
}
function tests(){
 return rows.filter(([key,t])=>{
 if(!threads[key]?.length)return t.status==='review'
 return ['Your turn','Retest requested'].includes(taskState(key))
 })
}
function playtests(){
 const pending=tests()
 if(!pending.length)devEmpty('No tests pending. Ask your agent to send you a playtest request.')
 for(const [id,t] of pending){
 const card=ui(devRoot,'div','devCard')
 taskLine(card,id)
 renderNote(card,threads[id]?.at(-1)?.text||t.note||'Check this task in the game.')
 const controls=ui(card,'div','devLine')
 for(const result of ['Passed','Problem','Blocked','Comment']){
 act(controls,result==='Problem'?'Failed':result==='Comment'?'Feedback':result,()=>{
 openThread(id);$('#outcome').value=result
 if(result!=='Comment')$('#comment').value=({Passed:'Playtest passed.',Problem:'Playtest failed.',Blocked:'Playtest blocked.'})[result]
 $('#comment').focus();$('#comment').scrollIntoView({block:'nearest'})
 },result==='Passed'?'pass':'')
 }
 }
}
function issues(head){
 const select=ui(head,'select');select.setAttribute('aria-label','Filter issues')
 for(const k of ['','critical','high','normal','low'])select.add(new Option(k||'All priorities',k))
 select.value=issueKind;select.onchange=()=>{issueKind=select.value;refreshStudio()}
 const items=knownIssues().filter(([,t])=>!issueKind||t.priority===issueKind)
 if(!items.length)devEmpty(issueKind?'No matches. Try All priorities.':'No open bugs or issues.')
 for(const [id,t] of items){
 const card=ui(devRoot,'div','devCard')
 const line=taskLine(card,id)
 add(line,'em',t.priority,t.priority==='critical'?'bug':'issue')
 renderNote(card,t.note)
 const replay=showReplay(card,id)
 if(replay)replay.open=true
 if(token)act(card,replay?'Edit replay':'Add replay',()=>studioEditor('replay',t.replay,id))
 }
}
function milestones(st){
 if(!st.milestone?.length)devEmpty('Create a milestone for a playable goal, such as finishing the first level.')
 for(const record of st.milestone||[]){
 const box=ui(devRoot,'div','devCard'),line=ui(box,'div','devLine')
 ui(line,'h3','',record.name)
 if(token)act(line,'Edit',()=>studioEditor('milestone',record))
 ui(box,'p','',record.text)
 const done=record.items.filter(id=>d.items[id]?.status==='done').length
 ui(box,'small','',done+' of '+record.items.length+' complete')
 const bar=ui(box,'progress');bar.max=record.items.length||1;bar.value=done;bar.setAttribute('aria-label',record.name)
 for(const id of record.items)taskLine(box,id)
 }
}
function builds(st){
 if(!st.builds?.length)devEmpty('Register a build from the game folder. Keep each version in a separate folder so you can replay older builds.','python $board build "Builds/v1/index.html" --name v1 --notes "First playable"')
 for(const [i,b] of (st.builds||[]).entries()){
 const card=ui(devRoot,'div','devCard'),line=ui(card,'div','devLine')
 ui(line,'h3','',b.name)
 if(!i)ui(line,'small','', 'LATEST')
 act(line,'▶ Play',()=>launchBuild(b),'primary')
 ui(card,'time','',date(b.updated)+'  ·  '+b.size+' MiB '+(b.entryOnly?'entry file':'build'))
 ui(card,'p','',b.notes)
 ui(card,'code','',b.path)
 const shots=b.shots.map(src=>d.shots.find(s=>s.src===src)).filter(Boolean)
 const strip=ui(card,'div','buildShots')
 shots.forEach((s,n)=>{
 const btn=act(strip,'',()=>openSlides(shots,n))
 const img=ui(btn,'img');img.src=s.src;img.alt=s.caption
 })
 for(const key of b.items)taskLine(card,key)
 }
}
const metricNames={fps:'FPS',memory:'Memory (MiB)',size:'Build size (MiB)',errors:'Console errors'}
function health(st){
 const samples=st.health||[]
 const buildsWithSize=(st.builds||[]).filter(b=>!b.entryOnly)
 if(buildsWithSize.length){
 const latest=buildsWithSize[0]
 ui(devRoot,'p','devHelp','Latest measured build · '+latest.name+' · '+latest.size+' MiB')
 }
 if(!samples.length)devEmpty('Record a sample, then repeat the same test on the same device to compare results.')
 for(const [i,s] of samples.entries()){
 const card=ui(devRoot,'div','devCard'),line=ui(card,'div','devLine')
 ui(line,'h3','',[s.scenario,s.build].filter(Boolean).join(' · '))
 ui(line,'time','',date(s.updated))
 const grid=ui(card,'div','metricGrid')
 for(const [key,label] of Object.entries(metricNames)){
 const metric=ui(grid,'div')
 ui(metric,'small','',label)
 const v=s[key]
 ui(metric,'strong','',v??'—')
 const previous=samples.slice(i+1).find(row=>row.scenario===s.scenario&&row[key]!=null)
 if(v==null||!previous)continue
 const delta=Number((v-previous[key]).toFixed(3))
 const bad=key==='fps'?delta<0:delta>0
 const change=ui(metric,'span',bad?'devError':delta?'pass':'',delta?(delta>0?'+':'')+delta:'Unchanged')
 change.title='Compared with '+(previous.build||date(previous.updated))
 if(delta)change.append(' vs '+(previous.build||date(previous.updated)))
 }
 }
}

function taskCompare(shots){
 const modal=devBox()
 modal.classList.add('taskComparison')
 const top=ui(modal,'div','devLine')
 ui(top,'h3','','Before & after')
 act(top,'Close',()=>modal.close())
 compareShots(modal,shots)
 modal.showModal()
}
function comparisonPairs(shots){
 const bySrc=new Map(shots.map(s=>[s.src,s]))
 const pairs=[]
 for(const after of shots){
 const before=bySrc.get(after.before)
 if(before&&before!==after&&(before.id??null)===(after.id??null))pairs.push({before,after})
 }
 return pairs
}
function pairEditor(){
 const modal=devBox(),form=ui(modal,'form'),revision=d.revision
 ui(form,'h2','','Pair screenshots')
 ui(form,'p','','Choose two shots of the same scene from the same angle. Use one task or choose Project screenshots.')
 const options=new Map()
 for(const shot of d.shots){
 const key=shot.id||''
 if(!options.has(key))options.set(key,[])
 options.get(key).push(shot)
 }
 function picker(label){
 const box=ui(form,'label','',label),select=ui(box,'select')
 select.required=true
 return select
 }
 const scope=picker('Task'),tools=ui(form,'div','compareTools')
 for(const [id,shots] of options)if(shots.length>1)scope.add(new Option(id?id+' · '+(d.items[id]?.title||''):'Project screenshots',id||''))
 scope.required=false
 const [before,after]=['Before','After'].map(title=>{
 const select=picker(title),box=select.parentNode
 tools.append(box)
 const preview=ui(box,'img','pairPreview')
 preview.alt=title+' preview'
 select.onchange=()=>{
 preview.hidden=!select.value
 if(select.value)preview.src=select.value
 else preview.removeAttribute('src')
 }
 return select
 })
 function fill(select,shots){
 select.replaceChildren(new Option('Choose screenshot',''))
 for(const shot of shots)select.add(new Option(shot.caption+' · '+date(shot.updated),shot.src))
 select.onchange()
 }
 const previewBefore=before.onchange
 before.onchange=()=>{
 previewBefore()
 const shots=options.get(scope.value)||[]
 const first=shots.find(s=>s.src===before.value)
 fill(after,shots.filter(s=>first&&s!==first&&!s.before&&s.src!==first.before))
 after.disabled=after.options.length===1
 save.disabled=after.disabled
 error.textContent=first&&after.disabled?'No matching after shot available. Unlink an existing pair to reuse its after shot.':''
 }
 scope.onchange=()=>fill(before,options.get(scope.value)||[])
 const error=ui(form,'p','devError'),actions=ui(form,'div','devLine')
 act(actions,'Cancel',()=>modal.close())
 const save=ui(actions,'button','primary','Save pair')
 scope.onchange()
 form.onsubmit=async e=>{
 e.preventDefault()
 if(!after.value){error.textContent='Choose an available after shot.';return}
 save.disabled=true
 try{
 const next=await studioRequest('studio',{kind:'compare',revision,before:before.value,after:after.value})
 comparePair=after.value;syncBoard(next);modal.close()
 }catch(e){error.textContent=e.message;save.disabled=false}
 }
 modal.showModal()
}
function compareShots(parent=devRoot,shots=d.shots){
 const pairs=comparisonPairs(shots),main=parent===devRoot
 if(!pairs.length){devEmpty('No saved comparisons yet. Pair two views of the same scene to see what changed.');return}
 const controls=ui(parent,'div','compareTools')
 const choice=ui(ui(controls,'label','','Saved comparison'),'select')
 for(const {before,after} of pairs)choice.add(new Option([after.id,before.caption+' → '+after.caption,date(after.updated)].filter(Boolean).join(' · '),after.src))
 if(main&&pairs.some(p=>p.after.src===comparePair))choice.value=comparePair
 const stage=ui(parent,'div','wipe')
 const newer=ui(stage,'img'),older=ui(stage,'img','before')
 const edge=ui(stage,'div','split')
 ui(stage,'span','leftLabel','Before');ui(stage,'span','rightLabel','After')
 const slider=ui(stage,'input')
 slider.type='range';slider.min=0;slider.max=100;slider.value=splitAt
 slider.setAttribute('aria-label','Reveal before or after')
 slider.oninput=()=>{splitAt=slider.value;stage.style.setProperty('--split',splitAt+'%')}
 slider.oninput()
 const selected=()=>pairs[choice.selectedIndex]
 function show(){
 const {before,after}=selected()
 older.src=before.src;older.alt=before.caption
 newer.src=after.src;newer.alt=after.caption
 }
 choice.onchange=()=>{if(main)comparePair=choice.value;show()}
 show()
 if(main&&token)act(controls,'Unlink pair',async()=>{
 const {before,after}=selected()
 if(!confirm('Unlink this comparison? Both screenshots will stay in the gallery.'))return
 try{syncBoard(await studioRequest('studio',{kind:'compare',revision:d.revision,before:before.src,after:after.src,remove:true}))}
 catch(e){alert(e.message)}
 })
}
function searchField(head,placeholder,value,change){
 const el=ui(head,'input');el.type='search';el.placeholder=placeholder;el.value=value
 el.setAttribute('aria-label',placeholder)
 el.oninput=()=>change(el.value)
 return el
}
function wiki(st,head){
 const pages=st.wiki||[]
 if(!pages.length){devEmpty('Create a page to explain a game rule or document the controls.');return}
 searchField(head,'Search design notes',wikiQuery,q=>{wikiQuery=q;render()})
 const grid=ui(devRoot,'div','wikiGrid')
 function render(){
 grid.replaceChildren()
 const menu=ui(grid,'div','pageList'),content=ui(grid,'div','devCard')
 const visible=pages.filter(p=>(p.name+' '+p.text).toLowerCase().includes(wikiQuery.toLowerCase()))
 const page=visible.find(p=>p.name===wikiPage)||visible[0]
 if(!page){ui(content,'p','','No matching pages.');return}
 for(const r of visible){
 const btn=act(menu,r.name,()=>{wikiPage=r.name;render()})
 btn.setAttribute('aria-pressed',String(r===page))
 }
 const line=ui(content,'div','devLine')
 ui(line,'h3','',page.name)
 if(token)act(line,'Edit',()=>studioEditor('wiki',page))
 ui(content,'time','',date(page.updated))
 ui(content,'p','wikiText',page.text)
 }
 render()
}
function assets(st,head){
 const items=st.assets||[]
 if(!items.length){devEmpty('Ask your agent to index an asset folder. You can add a preview image or clip for a model or animation.','python $board assets Assets');return}
 searchField(head,'Search asset paths',assetQuery,q=>{assetQuery=q;render()})
 const filter=ui(head,'select')
 filter.setAttribute('aria-label','Asset type')
 filter.add(new Option('All types',''))
 for(const k of [...new Set(items.map(a=>a.kind))].sort())filter.add(new Option(k,k))
 filter.value=assetKind;filter.onchange=()=>{assetKind=filter.value;render()}
 const count=ui(devRoot,'p'),grid=ui(devRoot,'div','assetGrid')
 const more=act(devRoot,'Show more',()=>render(true))
 let offset=0
 function render(append=false){
 if(!append){grid.replaceChildren();offset=0}
 const visible=items.filter(a=>(!assetKind||a.kind===assetKind)&&a.path.toLowerCase().includes(assetQuery.toLowerCase()))
 count.textContent=visible.length+' of '+items.length+' assets'
 for(const item of visible.slice(offset,offset+36)){
 const box=ui(grid,'div','assetBox')
 const preview=ui(box,'div','assetThumb')
 const kind=item.preview?(/\.(webm|mp4)$/i.test(item.preview)?'Video':'Image'):item.kind
 const url='/asset/'+item.id
 if(token&&kind==='Image'){
 const button=act(preview,'',()=>{
 const dialog=devBox()
 const large=ui(dialog,'img');large.src=url;large.alt=item.path
 ui(dialog,'p','',item.path)
 act(dialog,'Close',()=>dialog.close());dialog.showModal()
 })
 const img=ui(button,'img')
 img.loading='lazy';img.alt=item.path;img.src=url
 img.onerror=()=>{preview.textContent='Preview unavailable'}
 }else if(token&&['Sound','Video'].includes(kind)){
 const media=ui(preview,kind==='Sound'?'audio':'video')
 media.controls=true;media.preload='metadata';media.src=url
 media.onerror=()=>{preview.textContent='Preview unavailable'}
 }else preview.textContent=item.path.split('.').pop().toUpperCase()
 ui(box,'small','',item.kind+' · '+(item.size/1048576).toFixed(2)+' MiB')
 ui(box,'strong','',item.path.split('/').pop())
 ui(box,'p','',item.path)
 act(box,'Copy path',async e=>{
 const btn=e.currentTarget
 try{await navigator.clipboard.writeText(item.path);btn.textContent='Copied'}catch{prompt('Asset path',item.path)}
 })
 }
 offset+=36;more.hidden=visible.length<=offset
 }
 render()
}
function refreshStudio(){
 if(d.demo)return
 const st=d.studio||{}
 const counts={Test:tests().length,Issues:knownIssues().length,Goals:st.milestone?.length,Assets:st.assets?.length}
 for(const [key,n] of Object.entries(counts))rail.querySelector('[data-page="'+key+'"] .railCount').textContent=n||''
 $('#playGame').hidden=hiddenParts.has('Play')||(!st.builds?.length&&hiddenParts.has('Builds'))
 $('#playGame').classList.toggle('noBuild',!st.builds?.length)
 $('#playGame').title=st.builds?.[0]?.name||'Set up a build'
 if(devPage==='Board'){devRoot.replaceChildren();return}
 const focus=devRoot.contains(document.activeElement)?document.activeElement:null
 const activeSearch=focus?.type==='search'?focus.getAttribute('aria-label'):null
 const caret=activeSearch?focus.selectionStart:0
 if(devPage==='Assets'&&devRoot.querySelector('audio,video')&&[...devRoot.querySelectorAll('audio,video')].some(v=>!v.paused))return
 devRoot.replaceChildren()
 const head=ui(devRoot,'div','devLine devHeader')
 ui(head,'h2','',devViews[devPage][0])
 if(!token)ui(devRoot,'p','devHelp','Run Open dashboard.cmd to edit entries, launch builds or preview assets.')
 const action={Goals:['Milestone','milestone'],Wiki:['Page','wiki'],Health:['Sample','health']}[devPage]
 if(action&&token)act(head,'＋ '+action[0],()=>studioEditor(action[1]),'primary')
 switch(devPage){
 case 'Builds':builds(st);break
 case 'Health':health(st);break
 case 'Goals':milestones(st);break
 case 'Wiki':wiki(st,head);break
 case 'Test':playtests();break
 case 'Issues':issues(head);break
 case 'Compare':{
 if(token){
 const ids=new Set()
 const available=d.shots.some(s=>{const key=s.id||'';if(ids.has(key))return true;ids.add(key);return false})
 if(available)act(head,'＋ Pair screenshots',pairEditor,'primary')
 else {
 devEmpty('No saved comparisons yet. Attach two views of the same scene to one task, or add both as project screenshots.')
 break
 }
 }
 compareShots();break
 }
 case 'Assets':assets(st,head);break
 }
 if(activeSearch){
 const search=devRoot.querySelector('input[type=search]')
 if(search){search.focus({preventScroll:true});search.setSelectionRange(caret,caret)}
 }
}
initStudio()



// Bounded Markdown subset. Only construct DOM nodes, never interpret user HTML.
function noteInline(parent,text){
 const marks=/\x60([^\x60\n]+)\x60|\*\*([^*\n]+)\*\*|\*([^*\n]+)\*/g
 let offset=0
 for(const m of text.matchAll(marks)){
 parent.append(text.slice(offset,m.index))
 add(parent,m[1]?'code':m[2]?'strong':'em',m[1]||m[2]||m[3])
 offset=m.index+m[0].length
 }
 parent.append(text.slice(offset))
}
function renderNote(parent,source,compact=false){
 if(!source)return
 const box=ui(parent,'div','taskNote')
 let text=source.replace(/\r\n?/g,'\n').trim()
 // Preserve stored prose. Break up dense legacy descriptions only in the display.
 if(!text.includes('\n')&&!/^(?:#{1,6} |[-*] |\d+\. |>)|(\x60|\*\*)/.test(text)){
 text=text.replace(/(^|[.!?]\s+)(User feedback(?: \d{4}-\d\d-\d\d)?|To decide|Open question|Expected(?: result)?|Actual(?: result)?|Steps to reproduce|Next steps|Acceptance criteria|Verification|Requested change|Context|Repro|Fix|Notes):\s+/gi,'$1\n## $2\n')
 text=text.split('\n').map(line=>{
 if(line.length<140||line.startsWith('## '))return line
 return line.replace(/([.!?])\s+(?=[A-Z][a-z]{2,}\b)/g,'$1\n')
 }).join('\n')
 }
 let list=null,pre=null
 for(const line of text.split('\n')){
 const plain=line.trim()
 if(plain.startsWith('\x60\x60\x60')){
 pre=pre?null:add(box,'pre');list=null;continue
 }
 if(pre){pre.append(line+'\n');continue}
 const bullet=plain.match(/^([-*+]|\d+[.)])\s+(?:\[([ xX])\]\s+)?(.+)$/)
 if(bullet){
 const tag=bullet[1].length>1?'ol':'ul'
 if(!list||list.localName!==tag){
 list=add(box,tag)
 if(tag==='ol')list.start=parseInt(bullet[1],10)
 }
 const li=add(list,'li')
 if(bullet[2]){
 const checked=bullet[2]!==' '
 li.className=checked?'checkedStep':'checkStep'
 const mark=add(li,'span',checked?'✓':'□')
 mark.setAttribute('aria-label',checked?'Complete':'Pending')
 }
 noteInline(li,bullet[3]);continue
 }
 list=null
 if(!plain)continue
 const heading=plain.match(/^#{1,6}\s+(.+)$/)
 const quote=plain.startsWith('> ')
 const el=add(box,heading?'h4':quote?'blockquote':'p')
 noteInline(el,heading?heading[1]:quote?plain.slice(2):plain)
 }
 if(compact&&(source.length>210||box.children.length>3||box.querySelectorAll('li').length>3)){
 box.classList.add('shortNote')
 const expand=act(parent,'Show more',()=>{
 const short=box.classList.toggle('shortNote')
 expand.textContent=short?'Show more':'Show less'
 expand.setAttribute('aria-expanded',String(!short))
 },'expandNote')
 expand.setAttribute('aria-expanded','false')
 }
 return box
}
function noteTools(field){
 const bar=ui(field.parentElement,'div','noteTools')
 field.before(bar)
 const preview=ui(field.parentElement,'div','notePreview')
 preview.hidden=true
 const tick=String.fromCharCode(96)
 for(const [label,prefix,suffix,hint] of [['Heading','## ','','Section'],['Bold','**','**','Important'],['Italic','*','*','Emphasis'],['Code',tick,tick,'Key'],['Bullets','- ','','Item'],['Steps','1. ','','Step'],['Checklist','- [ ] ','','Check']]){
 const btn=act(bar,label,()=>{
 const value=field.value
 let a=field.selectionStart,b=field.selectionEnd
 if(!suffix)a=value.lastIndexOf('\n',a-1)+1
 const selected=value.slice(a,b)||hint
 const replacement=suffix?prefix+selected+suffix:selected.split('\n').map((line,i)=>(label==='Steps'?(i+1)+'. ':prefix)+line).join('\n')
 if(value.length+replacement.length-(b-a)>field.maxLength)return
 field.setRangeText(replacement,a,b,'end')
 field.focus()
 if(a===b||suffix)field.setSelectionRange(a+prefix.length,a+prefix.length+selected.length)
 field.dispatchEvent(new Event('input',{bubbles:true}))
 })
 btn.title='Format as '+label.toLowerCase()
 }
 function toggle(on){
 preview.hidden=!on;field.hidden=on
 for(const btn of bar.querySelectorAll('button'))btn.disabled=on
 switcher.disabled=false;switcher.textContent=on?'Write':'Preview'
 preview.replaceChildren()
 if(on){if(field.value.trim())renderNote(preview,field.value);else preview.textContent='Nothing to preview yet.'}
 }
 const switcher=act(bar,'Preview',()=>toggle(preview.hidden))
 field.form.addEventListener('reset',()=>toggle(false))
}
function editNote(id){
 const item=d.items[id],modal=devBox(),form=ui(modal,'form'),revision=d.revision
 ui(form,'h2','','Edit description')
 ui(form,'p','',item.title)
 const group=ui(form,'div')
 const field=add(group,'textarea')
 field.setAttribute('aria-label','Task description')
 field.rows=10;field.maxLength=Math.max(12000,item.note?.length||0);field.value=item.note||''
 noteTools(field)
 const error=ui(form,'p','devError');error.setAttribute('role','alert')
 const footer=ui(form,'div','devLine')
 act(footer,'Cancel',()=>modal.close())
 const save=ui(footer,'button','primary','Save description')
 form.onsubmit=async e=>{
 e.preventDefault();save.disabled=true
 try{
 const next=await studioRequest('studio',{kind:'description',item:item.guid,revision,text:field.value})
 syncBoard(next);modal.close()
 }catch(err){error.textContent=err.message;save.disabled=false}
 }
 modal.showModal()
}
noteTools(form.querySelector('[name=note]'))

