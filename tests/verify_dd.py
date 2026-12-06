import asyncio
from playwright.async_api import async_playwright
async def main():
    res=[]; errs=[]
    async with async_playwright() as p:
        b=await p.chromium.launch()
        for w,h in [(1600,1000),(1280,900),(768,900),(390,844)]:
            pg=await b.new_page(viewport={'width':w,'height':h})
            pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.route('https://**', lambda r: r.abort())
            await pg.goto('file:///home/user/index.html', wait_until='load'); await pg.wait_for_timeout(1300)
            ov=await pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            res.append((f'{w}px overflowX', ov, ov<=1))
            if w==1440 or w==1280:
                await pg.evaluate("document.getElementById('words').scrollIntoView()"); await pg.wait_for_timeout(400)
                await pg.click('#wordCatTrigger'); await pg.wait_for_timeout(500)
                inside = await pg.evaluate("""() => {const p=document.querySelector('#wordCatPanel').getBoundingClientRect();
                   return p.right <= window.innerWidth+1 && p.left >= -1;}""")
                res.append((f'{w}px لوحة المجالات داخل الشاشة', inside, inside))
                await pg.keyboard.press('Escape'); await pg.wait_for_timeout(250)
                closed = await pg.evaluate("document.querySelector('#wordCatPanel').hidden")
                res.append((f'{w}px الإغلاق بـ Esc', closed, closed))
                await pg.click('#wordCatTrigger'); await pg.wait_for_timeout(400)
                await pg.click('#wordCatList .dd-item[data-dd-pick]:not([data-dd-pick="all"])'); await pg.wait_for_timeout(500)
                res.append((f'{w}px الاختيار يغيّر المجال', await pg.evaluate("currentCategory && currentCategory.ar || 'all'"),
                            bool(await pg.evaluate("currentCategory"))))
            if w==390:
                await pg.evaluate("document.getElementById('expressions').scrollIntoView()"); await pg.wait_for_timeout(400)
                await pg.click('#phraseTrigger'); await pg.wait_for_timeout(500)
                ok = await pg.evaluate("""() => {const p=document.querySelector('#phrasePanel').getBoundingClientRect();
                    return p.width <= window.innerWidth+1;}""")
                res.append(('390px لوحة التعبيرات بعرض الشاشة', ok, ok))
            await pg.close()
        # عدد العناصر في كل قائمة + البحث
        pg=await b.new_page(viewport={'width':1440,'height':1000}); pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.route('https://**', lambda r: r.abort())
        await pg.goto('file:///home/user/index.html', wait_until='load'); await pg.wait_for_timeout(1300)
        await pg.click('#wordCatTrigger'); await pg.wait_for_timeout(400)
        n=await pg.evaluate("document.querySelectorAll('#wordCatList .dd-item').length")
        res.append(('قائمة المجالات 64 صف', n, n==64))
        await pg.fill('#wordCatSearch','ط'); await pg.wait_for_timeout(300)
        f=await pg.evaluate("document.querySelectorAll('#wordCatList .dd-item').length")
        res.append(('بحث المجالات يفلتر', f, 0<f<64))
        await pg.keyboard.press('Escape'); await pg.wait_for_timeout(200)
        await pg.evaluate("document.getElementById('expressions').scrollIntoView()"); await pg.wait_for_timeout(300)
        await pg.click('#phraseTrigger'); await pg.wait_for_timeout(400)
        pn=await pg.evaluate("document.querySelectorAll('#phraseList .dd-item').length")
        res.append(('قائمة الأبواب 80 صف', pn, pn==80))
        # لا يوجد select مرئي
        vis=await pg.evaluate("""() => [...document.querySelectorAll('select')].filter(s=>s.getBoundingClientRect().width>0).length""")
        res.append(('لا قوائم متصفح قديمة ظاهرة', vis, vis==0))
        res.append(('أخطاء JS', errs[:3], len(errs)==0))
        await b.close()
    ok=sum(1 for _,_,c in res if c)
    for n,v,c in res: print(('PASS' if c else 'FAIL'),'-',n,'->',str(v)[:90])
    print(f'\n{ok}/{len(res)} PASS')
asyncio.run(main())
