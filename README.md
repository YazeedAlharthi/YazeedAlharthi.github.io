# موقع د. يزيد الحارثي

موقع ثنائي اللغة (عربي/إنجليزي) للحالات السريرية والشروح والأدوات، مع لوحة تحكم على `/admin`.
الاستضافة مجانية على GitHub Pages.

## التشغيل لأول مرة (مرة واحدة فقط، ١٠ دقائق تقريبًا)

1. أنشئ حسابًا مجانيًا على github.com إذا ما عندك حساب.
2. أنشئ مستودعًا جديدًا (Repository) **عامًّا Public**، مثلًا باسم `yazeed-site`.
3. ارفع كل ملفات هذا المجلد إلى المستودع (Add file ← Upload files).
4. افتح `admin/config.yml` في المستودع وعدّل السطر:
   `repo: YOUR-GITHUB-USERNAME/YOUR-REPO` ← مثلًا `repo: yazeedalharthi/yazeed-site`
5. Settings ← Pages ← Source: **Deploy from a branch** ← Branch: `main` / `root` ← Save.
   بعد دقيقة أو دقيقتين يكون موقعك على:
   `https://اسم-حسابك.github.io/yazeed-site/`

## الدخول إلى لوحة التحكم

1. في GitHub: Settings ← Developer settings ← Personal access tokens ← **Fine-grained tokens** ← Generate new token.
   - Repository access: اختر مستودع الموقع فقط.
   - Permissions ← Contents: **Read and write**.
2. افتح `https://اسم-حسابك.github.io/yazeed-site/admin/`
3. اختر **Sign in with Token** والصق الرمز. يُحفظ في متصفحك فقط، ولا تشاركه مع أحد.

بعدها تضيف الحالات والصور والشروح والأدوات من الجوال أو الكمبيوتر، ويتحدّث الموقع تلقائيًا خلال دقيقة أو دقيقتين بعد الحفظ.

## قبل النشر

- احذف الأمثلة التجريبية (مكتوب عليها «مثال تجريبي») من لوحة التحكم.
- عدّل «بياناتي»: النبذة، الصورة، وطرق التواصل.
- لا تنشر صور حالة إلا بموافقة المريض، وبعد إخفاء الوجه والاسم ورقم الملف وأي بيانات تدل عليه.

## دومين خاص (اختياري)

اشترِ دومينًا (اشتراك سنوي)، ثم Settings ← Pages ← Custom domain، واتبع تعليمات GitHub لإعداد الـ DNS.
