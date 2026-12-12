# Endodontic Archive

محرك بحث في كل ملفات PDF الموجودة في مجلد Google Drive، وكل إجابة تظهر بصيغة **(Author/s, year)**.

```
archive/index.html                 ← الصفحة نفسها (تبويب «Archive» في الموقع)
archive/data/index.json            ← فهرس البحث (يُحدَّث تلقائيًا)
archive/data/text_cache.json.gz    ← نصوص الأوراق المستخرجة (حتى لا يُعاد استخراجها)
archive/scripts/build_index.py     ← يبني الفهرس من ملفات PDF
.github/workflows/update-archive.yml ← يشغّل التحديث تلقائيًا كل 6 ساعات
archive/apps-script/Code.gs        ← جسر بين GitHub ومجلد Drive
```

## 1) الصفحة
موجودة على: https://yazeedalharthi.github.io/archive/ ومربوطة بتبويب «Archive» أعلى الموقع (يمكن تغيير اسم التبويب من لوحة التحكم ← labels).

## 2) التحديث التلقائي عند رفع ملفات PDF جديدة (مرة واحدة فقط)
**أ. Google Apps Script** (بحساب Google المالك للمجلد)
1. افتح https://script.google.com ▸ New project، احذف المحتوى والصق ملف `archive/apps-script/Code.gs`.
2. ⚙️ Project Settings ▸ Script properties ▸ أضف خاصيتين:
   - `FOLDER_ID` = رقم مجلد Drive (الجزء بعد `/folders/` في رابطه)
   - `KEY` = كلمة سرّ طويلة من اختيارك
   (لا تُكتبان في GitHub لأن المستودع عام.)
3. اختر الدالة `test` واضغط Run، ووافق على صلاحية قراءة Drive.
4. Deploy ▸ New deployment ▸ Type: **Web app** — Execute as: **Me** — Who has access: **Anyone** ▸ Deploy.
5. انسخ رابط **Web app URL**.

**ب. GitHub** ▸ المستودع ▸ Settings ▸ Secrets and variables ▸ Actions ▸ New repository secret:
| Name | Value |
|---|---|
| `APPS_SCRIPT_URL` | رابط Web app من الخطوة السابقة |
| `APPS_SCRIPT_KEY` | نفس قيمة `KEY` التي وضعتها في Script properties |

**ج.** لمنع أي وصول مباشر للملفات: في Drive غيّر مشاركة المجلد إلى **Restricted** — الـ Apps Script يعمل بحسابك فلن يتأثر التحديث.

**د.** تبويب Actions ▸ Update Endodontic Archive index ▸ **Run workflow** (للتجربة الأولى).
بعدها يتحقق تلقائيًا كل 6 ساعات، وأي PDF جديد في المجلد (أو مجلداته الفرعية) يُضاف للبحث.

## ملاحظات
- **الاستشهاد** يُستخرج من ملف *Articles list (Modules with references)*: 1 مؤلف ← (Nair, 1998)، مؤلفان ← (Vier & Figueiredo, 2002)، 3+ ← (Lin et al., 2007). عند تكرار نفس المؤلف والسنة يُضاف a/b.
- إن لم تكن الورقة في قائمة المراجع، يُؤخذ المؤلف والسنة من **اسم الملف**؛ لذا سمِّ الملفات بنفس النمط: `7- Nair1998.pdf` أو `8- Vier & Figueiredo2002.pdf`.
- لتصحيح أي استشهاد يدويًا: أنشئ `archive/data/metadata_overrides.json` بهذا الشكل:
  `{"<Drive file id>": {"cite": "Nair et al., 1998", "title": "..."}}`
- الأوراق الممسوحة ضوئيًا بلا نص تُقرأ بـ OCR تلقائيًا.
- البحث: اكتب سؤالًا أو كلمات، واستخدم "علامات تنصيص" لعبارة حرفية. اختصار لوحة المفاتيح: `/` للبحث.


## أوضاع الإجابة والمصطلحات
- **Short**: 3–5 جمل حاسمة، كل جملة من بحث مختلف. **Detailed**: فقرات (2–3 جمل متصلة) مجمّعة حسب البحث.
- **Numbers reported**: جدول تلقائي للنسب وحجم العيّنة يظهر في أسئلة النسب والمعدلات.
- تُقدَّم جمل Abstract/Results/Conclusion، وتتأخر الجمل التي تنقل نتائج دراسة أخرى.
- قاموس المختصرات والمرادفات في `archive/index.html` داخل `const GROUPS` — كل سطر مجموعة كلمات متكافئة، يمكن الإضافة عليه بسهولة.
