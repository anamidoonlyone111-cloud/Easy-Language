import asyncio
from playwright.async_api import async_playwright
async def main():
    res=[]; errs=[]
    async with async_playwright() as p:
        b=await p.chromium.launch()
        pg=await b.new_page(viewport={'width':1440,'height':1000})
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: errs.append('C:'+m.text) if m.type=='error' else None)
        await pg.route('https://**', lambda r: r.abort())
        await pg.add_init_script("""
          window.__permState='prompt';
          Object.defineProperty(navigator,'mediaDevices',{value:{
            getUserMedia: async () => { if(window.__permState==='denied'){const e=new Error('x');e.name='NotAllowedError';throw e;} window.__permState='granted'; return {getTracks:()=>[{stop(){}}]}; },
            enumerateDevices: async () => [{kind:'audioinput',label:'Microphone Array (Intel® Smart Sound)'}]
          },configurable:true});
          Object.defineProperty(navigator,'permissions',{value:{query:async()=>({state:window.__permState==='granted'?'granted':(window.__permState==='denied'?'denied':'prompt')})},configurable:true});
          class FakeSR{ constructor(){this.lang='';} start(){ const s=this; setTimeout(()=>{ s.onresult && s.onresult({resultIndex:0,results:[Object.assign([{transcript:window.__target||'hello'}],{isFinal:true})]}); s.onend&&s.onend(); },40);} stop(){} }
          window.SpeechRecognition=FakeSR; window.webkitSpeechRecognition=FakeSR;
        """)
        await pg.goto('file:///home/user/index.html', wait_until='load'); await pg.wait_for_timeout(1500)

        counts = await pg.evaluate("""() => ({
          word: document.querySelectorAll('#wordGrid .word-card [data-pronounce]').length,
          phrase: document.querySelectorAll('#phraseGrid .phrase-card [data-pronounce]').length,
          rule: document.querySelectorAll('#grammarGrid .rule-card [data-pronounce]').length,
          story: document.querySelectorAll('#storyGrid .story-card [data-pronounce]').length })""")
        res.append(('أيقونة النطق في كل الكروت', counts, all(v>0 for v in counts.values())))

        await pg.evaluate("document.querySelector('#wordGrid .word-card [data-pronounce]').click()")
        await pg.wait_for_timeout(1000)
        st = await pg.evaluate("""() => ({
          open: !document.getElementById('micCoachModal').hidden,
          word: document.getElementById('micCoachWord').textContent,
          device: document.getElementById('micDeviceChip').textContent,
          perm: localStorage.getItem('lughaty-mic-permission'),
          verdict: document.getElementById('micCoachVerdict').textContent })""")
        res.append(('النافذة تفتح + المايك يطلب الإذن تلقائي ويسجّل', st, st['open'] and st['perm']=='granted' and ('100' in st['verdict'] or '١٠٠' in st['verdict'])))

        await pg.reload(wait_until='load'); await pg.wait_for_timeout(1300)
        perm = await pg.evaluate("localStorage.getItem('lughaty-mic-permission')")
        res.append(('الإذن دائم بعد إعادة التحميل', perm, perm=='granted'))

        await pg.click('#quickBtn'); await pg.wait_for_timeout(250)
        await pg.click('[data-quick="look"]'); await pg.wait_for_timeout(400)
        await pg.click('#themeSwatches .sw[data-theme="indigo"]'); await pg.wait_for_timeout(300)
        theme = await pg.evaluate("document.documentElement.dataset.theme")
        await pg.click('[data-settings-tab="general"]'); await pg.wait_for_timeout(300)
        await pg.evaluate("document.querySelector('[data-setting=dark]').click()"); await pg.wait_for_timeout(400)
        dark = await pg.evaluate("document.documentElement.classList.contains('dark-mode')")
        res.append(('تغيير المظهر (لون + ليلي)', {'theme':theme,'dark':dark}, theme=='indigo' and dark))
        await pg.evaluate("document.querySelector('[data-setting=dark]').click()"); await pg.wait_for_timeout(300)
        await pg.evaluate("document.getElementById('settingsModal').hidden=true")

        await pg.evaluate("toggleSave(allWords[0].id); toggleSave(allWords[1].id);")
        await pg.wait_for_timeout(300)
        await pg.click('#quickBtn'); await pg.wait_for_timeout(200)
        await pg.click('[data-quick="account"]'); await pg.wait_for_timeout(400)
        await pg.fill('#accNameInput','أحمد'); await pg.evaluate("document.getElementById('accForm').requestSubmit()")
        await pg.wait_for_timeout(600)
        acc = await pg.evaluate("""() => ({user: (currentUser()||{}).name, saved: saved.size,
             stored: Object.values(loadAccounts()).map(a=>a.data.saved.length)})""")
        res.append(('إنشاء حساب يحفظ البيانات', acc, acc['user']=='أحمد' and acc['saved']==2))

        await pg.evaluate("signIn('حساب','سارة')"); await pg.wait_for_timeout(400)
        acc2 = await pg.evaluate("""() => ({user:(currentUser()||{}).name, saved: saved.size,
             total: Object.keys(loadAccounts()).length})""")
        res.append(('كل حساب ليه بياناته لوحده', acc2, acc2['user']=='سارة' and acc2['saved']==0 and acc2['total']>=2))

        await pg.evaluate("signIn('حساب','أحمد')"); await pg.wait_for_timeout(500)
        back = await pg.evaluate("({user:(currentUser()||{}).name, saved: saved.size})")
        res.append(('الرجوع للحساب الأول يستعيد محفوظاته', back, back['saved']==2))
        res.append(('أخطاء JS', errs[:4], len(errs)==0))
        await b.close()
    ok=sum(1 for _,_,c in res if c)
    for n,v,c in res: print(('PASS' if c else 'FAIL'),'—',n,'→',str(v)[:130])
    print(f'\n{ok}/{len(res)} PASS')
asyncio.run(main())
