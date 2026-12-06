# نشر «لُغتي» على الإنترنت (يجعل أي حد يدخله بلينك)

## 1) أسرع طريقة: Netlify Drop (بدون حساب دفعي)
1. افتح https://app.netlify.com/drop
2. اسحب مجلد الموقع كله (index.html + كل ملفات .js و.css + translate.html) وأفلته.
3. هياخدك لينك زي `https://lughaty-xyz.netlify.app` — ده اللينك اللي تبعت لأي حد.
4. من Settings → Domain تقدر تغيّر الاسم لـ `lughaty.netlify.app` أو تحط دومين خاص.

## 2) Vercel
```bash
npm i -g vercel
cd lughaty
vercel --prod
```

## 3) GitHub Pages (مجاني ودائم)
```bash
git init && git add . && git commit -m "lughaty"
git branch -M main
git remote add origin https://github.com/USER/lughaty.git
git push -u origin main
```
بعدين Settings → Pages → Branch: main → Save
اللينك: `https://USER.github.io/lughaty/`

## جوجل (لازم خطوتين)
1. **Google Search Console**: https://search.google.com/search-console → Add property → URL prefix → حط لينك الموقع → Verify (بطريقة HTML tag أو DNS).
2. **Sitemap**: بعد ما تنشر، عدّل `sitemap.xml` و`robots.txt` وحط الدومين الحقيقي بدل `example.com`، وبعدين في Search Console → Sitemaps → أضف `sitemap.xml`.
3. جوجل بيلقط الموقع عادة في ٢–٧ أيام. ملفات الـ meta + JSON-LD موجودة بالفعل في `index.html` فالمحرك بيفهم إنه قاموس عربي/إنجليزي.

## ⚠️ ملاحظتين مهمتين
- **الحسابات (جوجل/فيسبوك/𝕏):** الدخول الاجتماعي الحقيقي محتاج تسجيل تطبيق عند كل منصة والحصول على Client ID + رفع الموقع على دومين. الكود الحالي بيعمل حسابات محلية (كل حساب ليه بياناته) — ولما نرفع على استضافة نقدر نوصّل OAuth بجوجل وخلافه.
- **المايك:** المتصفحات بتطلب إذن المايك فقط على HTTPS أو localhost. يعني بعد النشر على أي استضافة HTTPS (Netlify/Vercel/GitHub Pages) الإذن هيتاخد **مرة واحدة** ويتحفظ للأبد. أما لو فتحت الملف من الجهاز (file://) بعض المتصفحات بتمنع المايك نهائيًا — فالاستضافة هي الحل.
