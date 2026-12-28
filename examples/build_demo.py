"""Regenerate docs/game-dashboard/index.html with the Drift Ridge sample media."""
import base64
import json
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'skills/game-dashboard/scripts'))
from board import board_template


def media(name):
    file = ROOT / 'examples/drift-ridge' / name
    mime = 'video/mp4' if file.suffix == '.mp4' else 'image/' + file.suffix[1:]
    return 'data:' + mime + ';base64,' + base64.b64encode(file.read_bytes()).decode()


def fixture():
    now = '2026-02-15T14:30:00Z'
    then = '2026-02-12T11:00:00Z'
    dawn, dusk = media('morning.png'), media('dusk.png')
    clip = media('run.mp4')
    items = {}

    def task(key, title, kind, status, priority, note):
        items[key] = dict(title=title, kind=kind, status=status, priority=priority,
                          note=note, updated=now, guid=str(uuid.uuid5(uuid.NAMESPACE_URL,'demo:ridge:'+key)))
    task('DR-01','Keep the rider visible at dusk','feature','review','high',
         '## What changed\nThe new sunset palette makes the ridge darker. The rider needs to stand out against the trees.\n\n'
         '## Playtest\n- [ ] Compare the **morning** and **dusk** shots.\n- [ ] Check the jump at ~00:02.125~.\n'
         '- [ ] Mark the frame where the rider disappears.'.replace('~',chr(96)))
    task('DR-02','Helmet disappears against the pines','bug','active','high',
         'The helmet blends into the treeline just before landing. Try a brighter rim light.')
    task('DR-03','Move the second checkpoint','task','planned','normal',
         'Give new players a little more time to recover from the first jump.')
    task('DR-04','Test split-screen with two gamepads','issue','blocked','normal',
         'Waiting for a second controller to verify local co-op.')
    task('DR-05','Add parallax to the mountain range','feature','done','normal',
         'The peaks now move more slowly than the foreground trees.')
    task('DR-06','Display the race timer','feature','done','low','Show elapsed time in the top-right corner.')
    rider=items['DR-01']
    rider.update(clips=[clip], related=[items['DR-02']['guid']],
                 videoNotes=[dict(ms=2125,comment='The rider blends into the ridge here.',clipIndex=0,frame=media('marked.webp'))])
    items['DR-02'].update(related=[rider['guid']],clips=[clip],
        replay=dict(steps='1. Start the west slope at dusk.\n2. Jump at the third marker.\n3. Watch the helmet against the pines at 2.125 seconds.',
                    build='0.4.0',clip=clip,logs='West slope · checkpoint 3 · dusk preset'))
    shots=[dict(id='DR-01',src=dusk,caption='West slope at dusk',updated=now),
           dict(id='DR-01',src=dawn,caption='Morning visibility check',updated=then)]
    studio=dict(
        milestone=[dict(name='First playable descent',text='Finish one timed run with readable scenery.',items=['DR-01','DR-02','DR-05','DR-06']),
                   dict(name='Race a friend',text='Balance the route and check split-screen controls.',items=['DR-03','DR-04'])],
        wiki=[dict(name='Controls',text='Hold Down to tuck and build speed.\n\nPress Space or A to jump. Release early for a shorter arc.',updated=now),
              dict(name='Art direction',text='Layer snowy ridgelines against a warm sky. Keep the scarf bright so players can track the rider through shadow.',updated=then)],
        builds=[dict(id='dusk',name='0.4.0',notes='Dusk lighting, race timer and a new jump arc.',items=['DR-01','DR-06'],shots=[dusk],size=19,path='Builds/dusk',updated=now),
                dict(id='morning',name='0.3.0',notes='First complete mountain descent.',items=['DR-05'],shots=[dawn],size=18,path='Builds/morning',updated=then)],
        health=[dict(build='0.4.0',scenario='West slope · 1080p',fps=60,memory=185,size=19,errors=0,updated=now),
                dict(build='0.3.0',scenario='West slope · 1080p',fps=48,memory=212,size=18,errors=2,updated=then)],
        assets=[dict(path='Art/'+name,kind='Image',size=len(src)*3//4,url=src) for name,src in [('Dusk.png',dusk),('Morning.png',dawn)]]
               +[dict(path='Clips/West slope.mp4',kind='Video',size=len(clip)*3//4,url=clip)])
    return dict(name='Drift Ridge',projectId='drift-ridge-public-demo',demo=True,revision=1,
        items=items,studio=studio,shots=shots,updated=now,
        history=[dict(id=k,title=v['title'],status=v['status'],updated=now) for k,v in items.items()],
        threads={'DR-01':[dict(id='ride',author='agent',state='test',updated=now,
                               text='Can you follow the rider through the jump at dusk? Pause the clip and mark where you lose sight of the helmet.')]})

def build():
    html=board_template()
    def change(before,after):
        nonlocal html
        if before not in html:
            raise ValueError('Template changed: '+before[:60])
        html=html.replace(before,after)
    change('<meta charset="utf-8">',"""<meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data: blob:; media-src data: blob:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src data: blob:; base-uri 'none'; form-action 'none'">""")
    change("localStorage.","sandboxStorage.")
    change("const $=s=>", """const cache=new Map(),sandboxStorage={getItem:k=>cache.get(k),setItem:(k,v)=>cache.set(k,v)}
const $=s=>""")
    start=html.index('function storeMedia(')
    end=html.index('async function keepMedia(',start)
    html=html[:start]+"async function storeMedia(key,files){if(files)cache.set(key,files);return cache.get(key)}\n"+html[end:]
    change("function initStudio(){\n if(d.demo)return","function initStudio(){")
    change("function refreshStudio(){\n if(d.demo)return","function refreshStudio(){")
    change("if(!d.demo&&shots.length>1)","if(shots.length>1)")
    change("if(!d.demo&&t.replay)","if(t.replay)")
    change("if(!token)ui(devRoot,'p','devHelp','Open dashboard.cmd for editing, game launches and asset previews.')","")
    change("const url='/asset/'+item.id","const url=item.url")
    change("if(token&&kind==='Image')","if(kind==='Image')")
    change("if(token&&['Sound','Video'].includes(kind))","if(['Sound','Video'].includes(kind))")
    change("form.reset();editor.close();$('#clear').click();refresh()","form.reset();editor.close();$('#clear').click();refresh();goDev('Board')")
    change("replyBox.close();assignments();draw();refresh()","replyBox.close();assignments();draw();refresh();refreshStudio()")
    change("$('#stamp').textContent='Updated '+date(d.updated)","$('#stamp').textContent='Interactive demo · Reload to reset'")
    change("Game dashboard<span","Game dashboard · Demo<span")
    change("Sample board only. Entries stay in this browser.","Practice here. Reload to discard your changes.")
    change("Demo feedback stays in this browser.","Sample project. Reload to reset your feedback.")
    change("'▶  Play game',()=>launchBuild(d.studio?.builds?.[0])","'▶  Review clip',()=>launchBuild()")
    change("'▶ Play',()=>launchBuild(b)","'Preview',()=>launchBuild(b)")
    change("$('#playGame').title=st.builds?.[0]?.name||'Set up a build'","$('#playGame').title='Review the sample run'")
    start=html.index('function launchBuild(build){')
    end=html.index('function taskLine(',start)
    html=html[:start]+"""function launchBuild(build){
 if(build){openSlides(d.shots.filter(s=>build.shots.includes(s.src)),0);return}
 const item=d.items['DR-01']
 playClip(item.clips[0],'Dusk jump · West slope','DR-01',null,item,0)
}
"""+html[end:]
    change('__BOARD__',json.dumps(fixture(),separators=(',',':')).replace('<',r'\u003c'))
    out=ROOT/'docs/game-dashboard/index.html'
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_bytes(html.encode('utf8'))

if __name__=='__main__':
    build()

