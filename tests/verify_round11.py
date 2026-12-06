import asyncio, json
from playwright.async_api import async_playwright

URL='file:///home/user/index.html'
async def main():
    res=[]; errs=[]
    async with async_playwright() as p:
        b=await p.chromium.launch()
        pg=await b.new_page(viewport={'width':1440,'height':900})
        pg.on('pageerror', lambda e: errs.append('PAGEERROR '+str(e)))
        pg.on('console', lambda m: errs.append('CONSOLE '+m.text) if m.type=='error' else None)
        await pg.route('https://**', lambda r: r.abort())
        await pg.goto(URL, wait_until='load'); await pg.wait_for_timeout(1200)

        # 1. أرقام
        d = await pg.evaluate("""() => ({w:allWords.length, c:categories.length, p:allPhrases.length,
            g:allPhraseGroups.length, s:allStories.length, r:allRules.length})""")
        res.append(('كلمات 14069', d['w'], d['w']==14069))
        res.append(('تعبيرات > 700', d['p'], d['p']>=700))
        res.append(('أبواب > 70', d['g'], d['g']>=70))
        res.append(('قصص >= 200', d['s'], d['s']>=200))
        res.append(('قواعد 90', d['r'], d['r']>=90))

        # 2. لا تظليل أصفر (خلفية شفافة للنطق)
        bg = await pg.evaluate("""() => {
            const sel=['.floating-translation','.word-phonetic','#words .word-card'];
            return sel.map(s=>{const el=document.querySelector(s); if(!el) return s+':none';
               const cs=getComputedStyle(el); return s+':'+cs.backgroundColor+'|'+cs.backgroundImage;});}""")
        res.append(('لا تظليل خلف النطق', bg, all('rgba(0, 0, 0, 0)' in x or 'none' in x for x in bg)))

        # 3. منتقي المجالات
        await pg.click('#catPickerTrigger'); await pg.wait_for_timeout(500)
        items = await pg.evaluate("document.querySelectorAll('#cpList .cp-item').length")
        res.append(('منتقي المجالات 64 عنصر', items, items>=64))
        await pg.fill('#cpSearchInput','صح'); await pg.wait_for_timeout(400)
        fil = await pg.evaluate("document.querySelectorAll('#cpList .cp-item').length")
        res.append(('بحث داخل المنتقي', fil, 0 < fil < items))
        await pg.keyboard.press('Escape'); await pg.wait_for_timeout(300)

        # 4. حفظ كلمة + تعبير + قاعدة + قصة ثم فحص تبويبات المحفوظات
        await pg.evaluate("""() => {
          const w=allWords[0], p=allPhrases[0], r=allRules[0], s=allStories[0];
          toggleSave(w.id); toggleSavePhrase(p.id); toggleSaveRule(r.id);
          savedStories.add(s.id); persistSaved(); renderSaved(); renderWords(); renderPhrases();
        }""")
        await pg.wait_for_timeout(400)
        counts = await pg.evaluate("""() => ({w:saved.size,p:savedPhrases.size,r:savedRules.size,s:savedStories.size})""")
        res.append(('حفظ 4 أنواع', counts, all(counts[k]==1 for k in counts)))
        tabs=[]
        for view,label in [('words','كلمة'),('phrases','تعبير'),('rules','قاعدة'),('stories','قصة')]:
            await pg.click(f'[data-saved-view="{view}"]'); await pg.wait_for_timeout(300)
            n = await pg.evaluate("document.querySelectorAll('#savedGrid .saved-card').length")
            grp = await pg.evaluate("document.querySelectorAll('#savedGrid .saved-group-head').length")
            tabs.append((view,n,grp))
        res.append(('تبويبات المحفوظات تعمل', tabs, all(n==1 and grp==1 for _,n,grp in tabs)))

        # 5. سرعة «عادية» للتعبيرات والقواعد
        await pg.evaluate("""() => { window.__rates=[];
          window.speechSynthesis.speak = (u)=>{ window.__rates.push({r:u.rate, t:(u.text||'').slice(0,40)}); };
          window.speechSynthesis.cancel = ()=>{}; }""")
        await pg.evaluate("""() => { const b=document.querySelector('[data-speak-phrase][data-speak-rate="normal"]'); b && b.click(); }""")
        await pg.evaluate("""() => { const b=document.querySelector('#grammarGrid [data-say][data-say-rate="normal"]'); b && b.click(); }""")
        await pg.wait_for_timeout(400)
        rates = await pg.evaluate("window.__rates")
        res.append(('نطق عادي = 0.95 (تعبير + قاعدة)', rates, len(rates)>=1 and all(abs(r['r']-0.95)<0.01 for r in rates)))

        # 6. المايك: محاكاة نتيجة تعرّف
        mic = await pg.evaluate("""() => {
          class FakeSR { constructor(){ this.lang=''; } start(){ const self=this;
            setTimeout(()=>{ self.onresult && self.onresult({resultIndex:0, results:[Object.assign([{transcript: micState.target}],{isFinal:true})]});
              self.onend && self.onend(); }, 30); }
            stop(){} }
          window.SpeechRecognition = FakeSR; window.webkitSpeechRecognition = FakeSR;
          return micSupported();
        }""")
        res.append(('دعم المايك متاح (محاكاة)', mic, mic is True))
        await pg.evaluate("document.getElementById('speech').scrollIntoView()")
        await pg.click('#micBtn'); await pg.wait_for_timeout(900)
        score = await pg.evaluate("document.getElementById('micVerdict').textContent")
        heardHtml = await pg.evaluate("document.getElementById('micHeard').innerHTML")
        res.append(('نتيجة النطق 100% للنص الصحيح', score, '١٠٠' in score or '100' in score))
        res.append(('تلوين الكلمات الصحيحة', heardHtml.count('w-ok'), heardHtml.count('w-ok')>0))
        # نص خاطئ
        wrong = await pg.evaluate("""() => {
          micState.target='Good morning my friend';
          const r = scorePronunciation(micState.target, 'good evening my enemy');
          return r.pct; }""")
        res.append(('درجة منخفضة للنص المختلف', wrong, 0 <= wrong < 70))

        # 7. فتح قصة + أسطر + نطق
        await pg.evaluate("openStory(allStories[0].id)"); await pg.wait_for_timeout(600)
        lines = await pg.evaluate("document.querySelectorAll('#storyModalContent .story-line').length")
        res.append(('مودال القصة يعرض الأسطر', lines, lines>=4))
        await pg.evaluate("document.querySelector('[data-close=\"storyModal\"]').click()"); await pg.wait_for_timeout(300)

        # 8. صور/حركة داخل بطاقات الكلمات والتعبيرات والقواعد
        visuals = await pg.evaluate("""() => ({
            wordTint: !!document.querySelector('#wordGrid .word-card') && getComputedStyle(document.querySelector('#wordGrid .word-card')).getPropertyValue('--card-tint').trim().length>0,
            cardAnim: !!document.querySelector('#wordGrid .word-card') && getComputedStyle(document.querySelector('#wordGrid .word-card')).animationName!=='none',
            phraseArt: document.querySelectorAll('#phraseGrid .phrase-art').length,
            waveBars: document.querySelectorAll('#phraseGrid .phrase-art .pa-wave i').length,
            grammarBtns: document.querySelectorAll('#grammarGrid .rule-hear').length,
            reveal: document.querySelectorAll('.reveal.in, .reveal').length
        })""")
        res.append(('عناصر بصرية داخل البطاقات', visuals, visuals['wordTint'] and visuals['cardAnim'] and visuals['phraseArt']>0 and visuals['waveBars']>0 and visuals['grammarBtns']>0))

        res.append(('أخطاء JS', errs[:3], len(errs)==0))

        # 8b. كلمة اليوم مستقلة + إزالة النطق أسفل الكلمات
        wot = await pg.evaluate("""() => ({exists: !!document.querySelector('.wotd-panel'),
            name: (document.getElementById('wotdEn')||{}).textContent,
            cardPhon: document.querySelectorAll('#wordGrid .word-phonetic').length,
            heroPhon: document.querySelectorAll('.floating-word .word-phonetic').length,
            heroIpa: /\/[^/]*\//.test((document.querySelector('.floating-translation')||{}).textContent||'')})""")
        res.append(('كلمة اليوم لوحة مستقلة + لا نطق أسفل الكلمات', wot, wot['exists'] and wot['cardPhon']==0 and wot['heroPhon']==0 and not wot['heroIpa']))

        # 9. موبايل
        pg2=await b.new_page(viewport={'width':390,'height':844}); e2=[]
        pg2.on('pageerror', lambda e:e2.append(str(e)))
        await pg2.route('https://**', lambda r: r.abort())
        await pg2.goto(URL, wait_until='load'); await pg2.wait_for_timeout(1200)
        ov = await pg2.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        res.append(('موبايل 390 بدون تمرير أفقي', ov, ov<=1))
        await pg2.click('#menuButton'); await pg2.wait_for_timeout(500)
        menu = await pg2.evaluate("""() => {const n=document.querySelector('.main-nav.open');
            if(!n) return null; const cs=getComputedStyle(n);
            return {bg:cs.backgroundColor, links:n.querySelectorAll('.nav-link').length};}""")
        res.append(('قائمة الموبايل معتمة وواضحة', menu, bool(menu) and menu['bg']!='rgba(0, 0, 0, 0)' and menu['links']>=9))
        await pg2.keyboard.press('Escape')
        await pg2.evaluate("document.getElementById('stories').scrollIntoView()"); await pg2.wait_for_timeout(600)
        await pg2.screenshot(path='/tmp/m_stories.png')
        await pg2.evaluate("document.getElementById('speech').scrollIntoView()"); await pg2.wait_for_timeout(500)
        await pg2.screenshot(path='/tmp/m_mic.png')
        await pg.screenshot(path='/tmp/d_home.png', clip={'x':0,'y':0,'width':1440,'height':980})
        await b.close()

    ok=sum(1 for _,_,c in res if c)
    for n,v,c in res: print(('PASS' if c else 'FAIL'),'-',n,'->',str(v)[:150])
    print(f'\n{ok}/{len(res)} PASS')
asyncio.run(main())
