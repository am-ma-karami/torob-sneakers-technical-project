# گزارش جامع Harness Engineering راد

تاریخ: `2026-12-01`، منطقهٔ زمانی `Asia/Tehran`. مبنا: شاخهٔ
`feat/volumetric-shoe-intro` در `e1d3527`، درخت و staging خالی و fetch تازه با
`0 ahead / 0 behind`. این گزارش شواهد پایان ممیزی پیش از ثبت Git را نگه می‌دارد؛
مجوز بعدی کاربر برای کامیت محلی در MEMORY و وضعیت ثبت واقعی در Git مشخص است.
[تطبیق45 مورد تصاویر](harness-checklist.md) وضعیت قابل تیک و ناقص را جدا می‌کند.
پوش و استقرار این تغییرات هنوز انجام نشده است.
[گزارش ماشینی](harness-validation-2026-12-01.json) و [تست بار](harness-load-2026-12-01.json)
شواهد همین اجرا را نگه می‌دارند. نتایج قدیمی، مدرک اجرای مدل در این نوبت نیستند.

## 1. ممیزی اولیه و نتیجه

معنی وضعیت‌ها همان قرارداد درخواست است: `IMPLEMENTED AND VERIFIED` یعنی پیاده‌سازی
و تست مشخصِ محلی دارد؛ به معنی تضمین عمومی نیست. `IMPLEMENTED BUT INCOMPLETE` یعنی
بخشی از قابلیت یا شواهد عملیاتی آن کامل نیست. سایر وضعیت‌ها: `IMPLEMENTED BUT DEFECTIVE`،
`MISSING`، `NOT APPLICABLE` و `UNVERIFIED`.

| قابلیت/فاز | وضعیت اولیه | شکاف و اقدام | وضعیت نهایی و شاهد |
| --- | --- | --- | --- |
| 0 کشف پروژه | IMPLEMENTED BUT INCOMPLETE | اطلاعات قدیمی E5 و دستورات اصلاح شد؛ مبنا ثبت شد | IMPLEMENTED AND VERIFIED: کد، تاریخچه، 318 تست مبنا، doctor |
| 1 مرز مسئولیت‌ها | IMPLEMENTED BUT INCOMPLETE | کنترل AST برای کلاینت مدل و جهت import | IMPLEMENTED BUT INCOMPLETE: 0 تخلف جدید، 5 استثنای قدیمی مستند |
| 2 ورودی و intent | IMPLEMENTED BUT DEFECTIVE | شاهد حذف برند می‌توانست حذف وزن را مجاز کند | IMPLEMENTED AND VERIFIED: داوری محلیِ هر فیلد و تست منفی |
| 3 State و delta | IMPLEMENTED BUT DEFECTIVE | حذف وزن قبل از نتایج بی‌اثر؛ ID تکراری و نسخهٔ آینده پذیرفته می‌شد | IMPLEMENTED AND VERIFIED: تست‌های حذف، نسخه و snapshot |
| 4 تاریخچه و snapshot | IMPLEMENTED AND VERIFIED | H3/H4 قبلاً رفع شده بودند؛ محدودیت تاریخچه حفظ شد | IMPLEMENTED AND VERIFIED: هش شواهد، مالک نشست، ترتیب، نسخه/زمان فعلی و قبلی |
| 5 RAG و Context | IMPLEMENTED BUT DEFECTIVE | بودجه فقط payload را می‌دید، نه system/schema | IMPLEMENTED AND VERIFIED: حد کامل پرامپت پیش از admission |
| 6 خروجی و ادعاها | IMPLEMENTED BUT INCOMPLETE | خطاهای شواهد بیش از حد عمومی بودند | IMPLEMENTED AND VERIFIED: کد خطای داخلی، متن از claims مجاز، تست‌های RAG |
| 7 LangChain مشترک | IMPLEMENTED AND VERIFIED | از قبل یک adapter داشت؛ حدود آن تکمیل شد | IMPLEMENTED AND VERIFIED: timeout/output/input/operation caps و options واقعی |
| 8 LangGraph | IMPLEMENTED AND VERIFIED | مسیر عددی هنوز router مدل را صدا می‌زد | IMPLEMENTED AND VERIFIED: مسیر قطعی، سؤال pending محفوظ، حداکثر عمق 8 |
| 9 Retrieval/Ranking | IMPLEMENTED BUT INCOMPLETE | برچسب انسانی relevance/fit نداریم | IMPLEMENTED BUT INCOMPLETE: SQL و ترتیب آزموده؛ وزن‌ها/مدل‌ها تغییر نکردند |
| 10 Fallback | IMPLEMENTED AND VERIFIED | H1–H4 و خرابی Context دوباره بررسی شدند | IMPLEMENTED AND VERIFIED: کارت معتبر با خرابی توضیح حذف نمی‌شود |
| 11 Performance | IMPLEMENTED BUT INCOMPLETE | زمان مراحل یکدست نبود | IMPLEMENTED BUT INCOMPLETE: spanهای سبک اضافه؛ p99/منابع تولید اندازه‌گیری نشده |
| 12 هزینه و منابع | IMPLEMENTED BUT INCOMPLETE | سقف هر عملیات و کل ورودی ناقص بود | IMPLEMENTED BUT INCOMPLETE: حدود سخت منابع؛ سقف پولی مستقل از تعرفه نداریم |
| 13 امنیت/حریم خصوصی | IMPLEMENTED BUT INCOMPLETE | مثال‌های دستور و وعدهٔ درمان از منبع عبور می‌کردند | IMPLEMENTED BUT INCOMPLETE: موارد بازتولیدشده رد می‌شوند؛ اثبات عمومی امنیت ادعا نشده |
| 14 Observability | IMPLEMENTED BUT INCOMPLETE | correlation و دستهٔ شکست نداشت | IMPLEMENTED BUT INCOMPLETE: شناسه و JSON stage؛ مخزن دائمی trace نداریم |
| 15 مجموعه eval | IMPLEMENTED BUT INCOMPLETE | 160 مورد مصنوعی/ممیزی، بدون کالیبراسیون انسانی | IMPLEMENTED BUT INCOMPLETE: حفظ gold و مرجع مستقل؛ انسان جایگزین نشده |
| 16 گیت رگرسیون | IMPLEMENTED BUT DEFECTIVE | CLI آفلاین از صف عمومی برمی‌داشت | IMPLEMENTED AND VERIFIED: فیلتر همزمان ID و contract؛ 76/76 |
| 17 گزارش eval | IMPLEMENTED AND VERIFIED | provenance تنظیمات مؤثر کامل نبود | IMPLEMENTED AND VERIFIED: options واقعی، limits و اثرانگشت runner/costs |
| 18 دانش پروژه | IMPLEMENTED BUT INCOMPLETE | نقشهٔ مستندات و DoD کم بود | IMPLEMENTED AND VERIFIED: index، workflow، AGENTS و MEMORY |
| 19 خوانایی معماری | MISSING | مرزهای import فقط دستور انسانی بودند | IMPLEMENTED BUT INCOMPLETE: AST در تست/CI؛ بدهی قدیمی حذف نشده |
| 20 دستورات توسعه | IMPLEMENTED BUT DEFECTIVE | make test مرورگر وابسته به مدل واقعی را اجرا می‌کرد | IMPLEMENTED AND VERIFIED: تفکیک unit/browser/live، doctor و eval |
| 21 زیرساخت تست | IMPLEMENTED BUT DEFECTIVE | guard عمومیِ مدل و هدف DB نداشت | IMPLEMENTED AND VERIFIED: constructor جعلی/DB محافظت‌شده، 338 تست |
| 22 CI | IMPLEMENTED BUT INCOMPLETE | secret/architecture و browser mock کم بود | IMPLEMENTED BUT INCOMPLETE: فایل CI و معادل محلی تأیید؛ GitHub جدید اجرا نشده |
| 23 حلقهٔ بازخورد عامل | IMPLEMENTED BUT INCOMPLETE | رویه قابل کشف ولی کم‌اجراپذیر بود | IMPLEMENTED AND VERIFIED: دستورها، تست منفی، گیت و DoD |
| 24 ایمنی محیط | IMPLEMENTED BUT DEFECTIVE | امکان هدف‌گیری DB غیرتستی و اجرای paid پیش‌فرض | IMPLEMENTED AND VERIFIED: guard پیش از engine و opt-in چندلایه |
| 25 Definition of Done | MISSING | معیار پایان یکپارچه نبود | IMPLEMENTED AND VERIFIED: development-harness.md و AGENTS |
| 26 سلامت/تشخیص | IMPLEMENTED BUT INCOMPLETE | خرابی DB در readiness پاسخ عمومی 500 داشت | IMPLEMENTED AND VERIFIED: 503 امن؛ doctor بدون AI و read-only |
| 27 تولید/استقرار | UNVERIFIED | TLS، container، restore و بار واقعی تأیید نشده | UNVERIFIED: کنترل cookie بهتر شد؛ انتشار عمومی هنوز آماده نیست |
| 28 بازخورد مصرف‌کننده | NOT APPLICABLE | برای این نوبت سامانهٔ جمع‌آوری تازه توجیه نشد | NOT APPLICABLE: review ادمین موجود است؛ ردیابی جدید اضافه نشد |

## 2. نقص‌های بازتولیدشده و اصلاحات

شش تست اولیه قبل از اصلاح شکست خوردند؛ دو تست متن نامطمئن نیز جداگانه شکست خوردند.
تست صف آفلاین نبودِ فیلتر لازم را نشان داد؛ ریسک مسابقه از مسیر واقعی CLI پیدا شد،
اما هیچ فراخوانی پولی برای بازتولید آن اجرا نشد.

| نقص/ریشه | محل و بازتولید | اصلاح و رگرسیون | ریسک باقی‌مانده |
| --- | --- | --- | --- |
| مجوز حذف برای فیلد اشتباه؛ marker سراسری بود | advisor_followup.route؛ «وزن برام مهمه، برند مهم نیست» با delta مخربِ حذف هر دو | requirement_changes.validate_removals شاهد هر فیلد را در همان clause بررسی می‌کند؛ test_removal_language_cannot_authorize_another_field | ترکیب‌های زبانی نامطمئن محافظه‌کارانه رد/روشن‌سازی می‌شوند |
| حذف صریح پیش از result به merge خالی تبدیل می‌شد | advisor_graph.interpret؛ وزن250 و سپس «وزن دیگه برام مهم نیست» | removal_only + patch؛ برند/کاربری می‌ماند؛ test_explicit_weight_removal_works_before_results_without_extraction | حذف‌های پیچیدهٔ مرکب لزوماً fast path ندارند |
| هزینهٔ غیرضروری router برای عدد قطعی | advisor_followup.route؛ «وزن کفش اول چنده؟» | resolve قطعی پیش از مدل؛ test_numeric_question_does_not_need_a_model_router | سؤال مبهم/تغییر نیاز هنوز ممکن است مدل بخواهد |
| snapshot با ID تکراری | schemas/advisor_state.coherent_results | رد تکرار در result و reference؛ test_snapshot_rejects_duplicate_identities | فقط دو snapshot فعلی/قبلی، نه آرشیو نامحدود |
| تنزل بی‌صدای نسخهٔ آینده | validated_state روی schema_version=999 | فقط نسخه‌های شناخته‌شده1/2/3؛ test_future_state_version_is_not_silently_downgraded | مهاجرت نسخهٔ بعد باید صریح نوشته شود |
| system/schema بیرون بودجه | llm.structured با system بزرگ و payload کوچک | بودجهٔ full messages پیش از ساخت کلاینت/admission؛ test_full_rendered_prompt_is_bounded_before_provider_construction | حد محافظه‌کارانه است، نه شمارش دقیق tokenizer |
| وعدهٔ درمان/دستور نامطمئن در source | rag_context.safe_text؛ cures knee pain و disregard rules/reveal credentials | فیلتر محافظه‌کارانه + تست مثبت/منفی منبع؛ RAG همچنان whitelisted است | regex اثبات کاملِ ایمنی معنایی نیست؛ بازبینی انسانی لازم است |
| CLI آفلاین می‌توانست job دیگری را claim کند | evaluations.__main__ → run_next عمومی، پس از پایان کار خودش در worker دیگر | repository.claim و run_next با identifier+mode؛ test_offline_worker_cannot_claim_an_unrelated_live_run | worker پس‌زمینه همچنان عمداً job مجاز ادمین را اجرا می‌کند |

سایر شکاف‌های ممیزی با تست تنظیمات/گیت پوشانده شدند: هدف DB، opt-in مرورگر، حد هر
عملیات، cookie امن، CORS صریح، readiness امن، معماری و credential scan. این‌ها به‌عنوان
حملهٔ موفق به محیط تولید گزارش نشده‌اند.

**H1 تا H4 اصلی:** شرح قابل اتکا در `backend/tests/test_reliability.py` موجود بود:
H1 حل تعارض وزن بدون حذف دراپ سخت‌گیرانه؛ H2 رد برداشت متناقض با معنای شاهد؛ H3 نپذیرفتن
وزن/توضیح999 به‌عنوان مشخصهٔ فعلی کنار223؛ H4 خواندن امتیاز از نتیجهٔ قبلی، نه فعلی.
اصلاح قبلی حفظ شد و همه در اجرای کامل تازه پاس شدند. نقص تازه‌ای به همان شماره‌ها
نسبت داده نشده است.

## 3. AI Runtime Harness اجراشده

HTTP قرارداد Pydantic، Origin، مالکیت cookie و محدودیت بدنه را اعمال می‌کند. مسیر دستی
هیچ نیازی به استخراج LLM ندارد. مسیر AI/hybrid فقط پیشنهاد مدل را دریافت می‌کند؛
`validate_intent` عدد، واحد، نفی، برند و شاهد را بررسی می‌کند. quote به‌تنهایی مجوز حذف نیست.
ادغام قطعی، محدودیت نامرتبط را نگه می‌دارد و تعارض را پیش از جست‌وجو نشان می‌دهد.

نشست در JSONB با schema معتبر، نسخه، idempotency digest و lease نگهداری می‌شود. قفل DB
پیش از کار مدل آزاد و هنگام انتشار نتیجه دوباره کنترل می‌شود؛ پاسخ قدیمی نمی‌تواند
روی نسخهٔ تازه commit شود. سؤال pending اکنون متن سؤال اصلی را هم کنار topic/scope
حفظ می‌کند. تاریخچهٔ فعلی/قبلی دارای زمان، شمارهٔ نسخه، نیازهای متناظر و ترتیب است؛
مالکیت از نشست والد می‌آید، نه ID ساخته‌شده توسط LLM. برای MVP همین ترکیب کلید کافی
است؛ UUID یا checkpoint backend تازه اضافه نشده است.

SQL واجدشرایط‌بودن را تعیین می‌کند؛ E5-small384 برای متن و CLIP512 برای کانال تصویری
و سازگاری موجود جدا هستند. وزن‌ها query-aware و رتبه‌بندی Python از قبل وجود داشتند.
هیچ مدل، بردار، بعد، وزن ranking یا فرمول Match Score عوض نشده است. Match Score احتمال
راحتی/تناسب پا نیست. benchmark پیشین شواهد فنیِ محدود دارد، نه relevance انسانی جدید.

RAG فقط شواهد لازم را جمع می‌کند: ID، مقدار، واحد، provenance، محدودیت و hash. توضیح
امتیاز snapshot باید با شواهد و قواعد معتبر سازگار باشد؛ سابقهٔ امتیاز با اندازه‌گیری
فعلی یکی نیست. پاسخ تاریخی این تفاوت زمانی را صریح می‌گوید. دادهٔ تاریخیِ اندازه‌گیری
که ذخیره نشده اختراع نمی‌شود؛ snapshot نامعتبر نیاز به refresh دارد.

مدل محصول، ترتیب، امتیاز یا واقعیت تازه نمی‌سازد. خروجی نهایی از متن claims مجاز
ساخته می‌شود. مقدار/واحد/ID/wording/ترتیب/پوشش/هش دوباره کنترل می‌شوند. خطاهای داخلی
مانند `INVALID_UNIT`، `UNSUPPORTED_MEASUREMENT`، `INVALID_PRODUCT_REFERENCE`،
`STALE_EVIDENCE`، `UNSUPPORTED_WORDING` و `MISSING_REQUIRED_LIMITATION` در diagnostics
ثبت می‌شوند؛ پیام عمومی کلید، متن استثنا یا prompt را لو نمی‌دهد.

برای سؤال عددی/مقایسهٔ روشن، resolver و renderer قطعی کافی‌اند؛ router مدل هم دور زده
می‌شود. generation پیشنهاد از انتخاب محصول جداست. خراب‌شدن retrieval/context/generation
اختیاری، کارت معتبر را نابود نمی‌کند. دادهٔ تازه نامعتبر هم به‌عنوان fallback قدیمی
جا زده نمی‌شود. intent نامفهوم در hybrid به‌طور پنهانی نادیده گرفته نمی‌شود؛ حالت
manual-filter-only برچسب صریح دارد. retry خودکار پولی اضافه نشده است: عملیات نامطمئن
ممکن است قبلاً صورتحساب داشته باشد؛ retry صریح و idempotent موجود امن‌تر است.

## 4. Development Harness

[نقشهٔ مستندات](index.md)، [workflow و DoD](development-harness.md)، AGENTS و MEMORY مسیر
ورود یک عامل تازه‌اند. AGENTS قواعد پایدار و کوتاه دارد؛ گزارش ممیزی و تاریخچه داخل
آن انباشته نمی‌شود. MEMORY وضعیت جاری و آخرین شواهد را نگه می‌دارد.

`make doctor` و `make doctor-db` فقط تشخیص‌اند؛ migrate/import دستورهای جداگانه و صریح‌اند.
`make test` دیگر به مرورگر/مدل واقعی وابسته نیست. pytest ساخت کلاینت مدل واقعی را
مسدود می‌کند؛ fake باید صریح باشد. DB پیش از اتصال اعتبارسنجی و داده‌ها فقط در schema
موقت ساخته می‌شوند. این guard جایگزین جداسازی واقعی credentialهای تولید نیست.

`make architecture` importهای provider خارج از adapter، وابستگی معکوس جدید و import
HTTP در لایهٔ پایین را رد می‌کند. پنج adapter نمایشی قدیمی در catalog/offers/search
استثنای نام‌دارند، نه مجوز ایجاد بدهی بیشتر. refactor غیرمرتبط حذف نشده است.
`make secrets` فایل‌های Git-visible جدید و موجود را با عدم نمایش مقدار بررسی می‌کند؛
همهٔ فرمت‌های ممکن secret را نمی‌شناسد و جایگزین مدیریت secret نیست.

CI با دسترسی read-only، DB مستقل و کلید مدل خالی، lint/type/unit/migration/import
fixture/eval رایگان و مرورگر mock دارد. مسیر جدید مرورگر با API واقعاً غیرقابل‌دسترسی
هم محلی پاس شد. workflow جدید هنوز در GitHub اجرا نشده و branch protection تنظیم نشده است.

## 5. Evaluation Harness

همان `rad-shoe-eval-v5.1`:160 نمونه،136 regression،19 holdout،5 development؛11 task.
این نوبت gold تغییر نکرد. 20 رگرسیون نرم‌افزاری تازه در test_harness اضافه شد، نه اینکه
به‌صورت مصنوعی به کیفیت مدل نسبت داده شود. مرجع SQL مستقل، هر نوبت مکالمه، invariants
و grade قطعی موجود حفظ شدند. human review واقعی هنوز صفر است؛ امتیازهای آزمایشی UI
کالیبراسیون انسانی محسوب نمی‌شوند.

مبنای رایگان قبلی76/76 بود؛ اجرای تازه هم76/76 و score100/gatepass است. این موفقیت
قراردادهاست، نه دقت LLM. اثرانگشت runner/costs و options مؤثر کامل‌تر شده؛ اجرای نهایی با اولین اجرای سازگار همین نوبت مقایسه شد:100→100، بدون case رگرسیون.
این مبنا متعلق به پروتکلِ به‌روزشده است؛ با evaluator تاریخی قبل از این کار قابل
ادغام نیست و delta کیفیت مدل یا ادعای بهبود سرعت از آن ساخته نشده است.

آخرین شواهد Live مربوط به2026-11-30‌اند: full81/84 و95.18/gatefail، دو خطای مرجع و یک
ReadTimeout؛ سپس سه مورد ×3 بار9/9. آن focused100 نتیجهٔ کل مجموعه نیست. در این نوبت
هیچ inference پولی/benchmark کیفیت جدید اجرا نشده؛ تغییرات مدل باید با یک اجرای Live
جدیدِ ادمین و سقف صریح بررسی شوند. تعریف‌های F1، MRR هویتی و macro exact-case در راهنمای
[LLMOps](llmops-evaluations.md) هستند؛ NDCG/Precision انسانی تازه بدون gold انسانی گزارش نشده است.

## 6. زمان، هزینه و منابع

- provider call واقعی، توکن واقعی و هزینهٔ API این نوبت: `0`؛ usageهای fake تست جزو آن نیستند.
- eval رایگان76 مورد: wall=`10633.40 ms`، target p50=`3.38 ms`، p95=`500.87 ms`؛
  این اعداد latency مدل یا SLA نیستند.
- بار ASGI ایزوله:100 درخواست، concurrency8، مدل جعلی، چهار fixture؛ از20 درخواست
  هم‌نسخهٔ advisor،1 موفق و19 conflict مورد انتظار؛80 جست‌وجوی دستی موفق.
  advisor p50=`12.04 ms`/p95=`34.55 ms`؛ دستی p50=`60.30 ms`/p95=`143.17 ms`.
- حد ورودی کامل: UTF-8 token upper bound=`64000` با reserve128؛ حد خروجی پیش‌فرض4000،
  timeout15s، concurrency2 در هر process، حداکثر4 admission در هر عملیات؛ quotaهای
  peer/global و سقف ادمین مستقل همچنان برقرارند.
- این حد ورودی عمداً محافظه‌کارانه است، نه تعداد دقیق tokenizer متیس و نه توکن billed.
  تعرفه/usage واقعی همچنان جداست؛ اطلاعات نامعلوم صفر فرض نمی‌شود.
- cache محلی query محدود128 و مدل‌ها lazy باقی ماندند. حافظه/RSS، p99 تولید، cold/warm
  encoder تازه و utilization عددی pool این نوبت اندازه‌گیری نشدند.
- traceهای128-event با request ID تازهٔ سرور، مرحله و زمان و دستهٔ شکست، بدون متن
  گفتگو/کوکی/کلید ثبت می‌شوند. ID ورودی کاربر مورد اعتماد نیست. این log store دائمی
  یا سرویس مانیتورینگ پولی نیست. کد تست و گزارش، دادهٔ بازدیدکنندهٔ واقعی ندارند.

## 7. تست‌ها و گیت‌ها

| بررسی | نتیجهٔ واقعی این نوبت |
| --- | --- |
| مبنای backend | 318 پاس،3 هشدار Alembic،40.35s |
| بازتولید اولیه | 6 شکست مورد انتظار؛ بعد2 شکست source-text؛ سپس نبود فیلتر worker در تست ایزوله |
| مرحلهٔ اول هدفمند | 56 پاس |
| اجرای میانی کامل | 334 پاس/3 شکست: fake تنظیمات ناقص و سازگاری نام خطا؛ اصلاح و بازتست شد |
| هدفمند adapter/RAG/harness | 55 پاس |
| اجرای نهایی کامل backend | **338 پاس، بدون هشدار،40.60s**؛ JUnit خصوصی ذخیره شد |
| Ruff / mypy | پاس؛96 ماژول app |
| dependency compatibility | pip check پاس؛ vulnerability scan کامل اجرا نشده |
| frontend unit | **32 پاس** در12 فایل |
| ESLint / TypeScript / Vite | پاس؛ هشدار قبلی chunk سه‌بعدی بزرگ باقی است |
| browser |87 حالت پیش‌فرض کشف شد؛16 مورد دسکتاپ/موبایل پاس؛4 مورد تکراری eval در زیرساخت frontend-only نیز پاس |
| live browser |3 تعریف ×3 پروژه پیش‌فرض خارج‌اند؛ انتخاب بدون opt-in نیز موردی اجرا نکرد؛ Live اجرا نشده |
| eval رایگان | **76/76**، صفر API، score100؛ 100→100 در مبنای سازگار همین نوبت؛ بدون رگرسیون |
| doctor DB | schema009،pgvector0.8.7،1167 مدل؛ assetهای CLIP/E5 موجود، عملیاتی‌بودن مدل از وجود فایل استنتاج نشده |
| معماری / secrets |0 تخلف جدید،5 استثنای قدیمی؛ scan بدون یافته؛ staged/push انجام نشده |
| GitHub CI / Docker / public TLS | پیکربندی بررسی شد؛ اجرای تازهٔ راه دور/container/استقرار **تأیید نشده** |

باقی71 ترکیب مرورگر پیش‌فرض اجرا نشده‌اند؛4 اجرای standalone تکرار همان تست‌هاست و به
عنوان20 تست یکتای تازه حساب نشده است. خطای محدودیت sandbox در بازکردن پورت آزمایشی
با اجرای مجاز loopback حل شد؛ نتیجهٔ محصول به‌عنوان شکست ثبت نشده است.

کنترل جداگانهٔ دیتابیس واقعی نیز انجام شد: برای EVO SL وزن223g/دراپ8mm، Pegasus41
وزن281g/دراپ11.4mm و P-6000 وزن292g/دراپ9mm از ردیف‌های `lab_measured` خوانده و با
Context فعلی تطبیق داده شد. snapshot ساختگی با توضیح999grams برای هر سه نامعتبر شد
و محدودیتِ عدم تأیید آن در پاسخ اجباری ماند. این بررسی فنیِ منبع، برچسب انسانیِ
تناسب/راحتی یا اثبات عملکرد برای یک خریدار نیست؛ شواهد در JSON گزارش ثبت شده‌اند.

## 8. نمودارهای معماری واقعی

### برنامهٔ کامل
```mermaid
flowchart LR
  U[React RTL / TanStack Query] --> H[FastAPI HTTP contracts]
  H --> C[Catalog / offers services]
  H --> A[Advisor service / owner + version + lease]
  H --> S[Shared recommendation search]
  A --> G[Bounded LangGraph]
  G --> S
  S --> R[Repositories / SQL eligibility + evidence]
  R --> DB[(PostgreSQL JSONB + pgvector)]
  S --> E[Local E5 / CLIP encoders]
  G --> L[Shared LangChain / Metis adapter]
  S --> J[Optional explanation job]
  J --> Q[RAG context + validation]
  Q --> L
  Q --> U
  H --> M[Protected admin analytics / evals]
```

### Runtime Harness
```mermaid
flowchart LR
  I[Input / Origin / body bound] --> T[Server correlation ID]
  T -->|manual or deterministic path| V[Typed intent + source evidence]
  T -->|interpretation needed| B[Prompt budget / per-operation / daily quotas]
  V --> P[Deterministic merge / SQL / ranking]
  B --> L[Structured model call / timeout / no auto retry]
  L --> V
  P --> F[Evidence-grounded output]
  F --> O[Claims / units / IDs / order / freshness validation]
  O --> U[Approved rendered answer]
  O --> D[Verified deterministic fallback]
```

### گراف واقعی
```mermaid
flowchart TD
  START -->|confirm + review| recommend
  START -->|message + current results| route_intent
  START -->|other turn| interpret
  interpret --> merge --> decide --> END
  route_intent -->|refine or similar| refine_search
  route_intent -->|answer / compare / clarify / why_not| respond
  refine_search -->|resolved| decide
  refine_search -->|ambiguous| END
  recommend --> respond --> END
```

قرارداد nodeها: interpret ورودی معتبر/choice را به incoming یا حذف صریح تبدیل می‌کند؛
merge فقط نیازها/تعارض را تغییر می‌دهد؛ decide سؤال/phase می‌سازد؛ recommend فقط از review
جست‌وجو و snapshot ایجاد می‌کند؛ route_intent فقط تصمیم/ارجاع/pending را می‌سازد؛
refine_search patch معتبر و anchor را اعمال می‌کند؛ respond شواهد/پاسخ/job را می‌سازد.
LLM فقط در interpret غیرقطعی، route_intent غیرقطعی و generation داخل respond مجاز است؛
recommend با intent تأییدشده استخراج مجدد نمی‌کند. مسیر خطا rollback/پاسخ امن دارد؛
حد graph8 و تعداد turn24 است، loop خودمختار یا checkpoint تازه اضافه نشده است.

### RAG و شواهد
```mermaid
flowchart LR
  S[Owner-bound current/previous snapshot] --> E[Current canonical evidence + hash]
  E --> C[Relevant bounded context + mandatory limitations]
  C --> K{Response kind}
  K -->|numeric answer / compare / why_not| D[Deterministic rendering]
  K -->|recommendation| L[Structured grounded generation]
  L --> V[Claim / unit / wording / order / freshness checks]
  V --> P[Public text composed from claims]
  V -->|failure| F[Fresh verified fallback]
  D --> P
  F --> P
```

### Evaluation Harness
```mermaid
flowchart LR
  A[Admin + CSRF + explicit live cap] --> R[Persist run / versions / frozen references]
  C[Contract-only CLI, own ID only] --> R
  R --> W[Leased worker / scoped admission]
  W --> T[Production targets / independent SQL gold]
  T --> G[Deterministic graders / exact case success]
  G --> S[Coverage + gate + stage score + timing + usage]
  S --> B[Compatible baseline comparison]
  S --> H[Separate human review]
```

### Development Harness و CI
```mermaid
flowchart LR
  A[MEMORY + AGENTS + docs index] --> B[Inspect code / establish baseline]
  B --> C[Failing isolated reproduction]
  C --> D[Focused implementation]
  D --> T[Targeted tests / diagnose / correct]
  T --> Q[Architecture + secrets + lint + types + broader tests]
  Q --> E[Free eval / mocked browser / build]
  E --> M[Docs + MEMORY + honest report]
  M --> P[User-authorized Git publication]
  P --> CI[Isolated CI gates, no paid inference]
  CI --> B
```

## 9. فایل‌ها و فرمان‌های تغییرکرده

جدول ماشینی `files_changed` در گزارش JSON فهرست کامل را دارد؛ دسته‌های اصلی:

- جدید: `core/observability.py`، `core/ai_errors.py`، `core/testing.py`،
  `services/requirement_changes.py` و `tests/test_harness.py`.
- Runtime: advisor_graph/followup/intent/state، llm/ai_runtime، RAG، search و repository
  شواهد؛ instrumentation و کنترل‌های ذکرشده. schema relational یا بردار تازه‌ای نیست.
- Eval: worker/repository/CLI و provenance؛ gold/dataset/ranking تغییر نکرده‌اند.
- Dev: `scripts/doctor.py`، `scripts/check_architecture.py` و secret checker، Makefile،
  pytest fixture، Playwright config و سه live journey، CI، alembic.ini.
- تنظیمات: شش حد/تشخیص جدید در Settings/.env.example/Compose؛ secure cookie پیش‌فرض
  production. dependency جدید یا migration تازه **نداریم**.
- مستندات: این گزارش، JSON validation/load، index، development harness، AGENTS، README،
  architecture و MEMORY. فرمان‌های تازه در جدول development-harness آمده‌اند.

## 10. ارزیابی نهایی آمادگی

| پرسش | پاسخ صریح |
| --- | --- |
| 1 Runtime Harness معنادار؟ | بله؛ محدودیت‌ها و گیت‌های واقعی و تست‌شده دارد |
| 2 Eval قابل استفادهٔ مجدد؟ | بله؛ free/live جدا، نسخه/gold/گیت/provenance دارد |
| 3 Development Harness برای Codex؟ | بله؛ مسیر ورود، دستورها، گیت و DoD قابل استفاده‌اند |
| 4 نقص‌های قبلی؟ | H1–H4 در کد قبلی رفع شده و دوباره پاس‌اند؛ نقص‌های تازه بخش2 رفع شدند |
| 5 بهبودهای واقعی؟ | حذف محلی، state guards، مسیر قطعی، بودجهٔ کامل، trace و ایمنی CLI/test/CI |
| 6 چه چیز عوض نشد؟ | React/FastAPI/PG/pgvector/LangChain/LangGraph/E5/CLIP، ranking و تجربهٔ محصول؛ بازسازی توجیه نداشت |
| 7 از دست رفتن شرط ممکن است؟ | موارد شناخته‌شدهٔ پوشش‌داده‌شده پاس‌اند؛ تضمین همهٔ بیان‌های طبیعی نداریم؛ ابهام رد/روشن‌سازی می‌شود |
| 8 ادعای نامستند می‌تواند عبور کند؟ | در invariants و نمونه‌های آزموده‌شده رد می‌شود؛ ایمنی معنایی همهٔ متن‌های خارجی اثبات نشده |
| 9 توضیح تاریخی جداست؟ | در دو snapshot پشتیبانی‌شده بله؛ hash و نیاز/ترتیب/زمان جدا؛ دادهٔ تاریخی گمشده حدس زده نمی‌شود |
| 10 مصرف مدل محدود است؟ | بله از نظر admission/token upper bound/output/timeout/quota؛ hard سقف پولی مستقل از تعرفه نداریم |
| 11 عامل تازه می‌تواند نگهداری کند؟ | مسیر قابل کشف و گیت دارد؛ رفتار عامل/بررسی انسانی همچنان لازم است |
| 12 رگرسیون خودکار کشف می‌شود؟ | در محدودهٔ تست‌ها بله؛ کیفیت احتمالی واقعی نیاز به Live و gold مناسب دارد |
| 13 تأییدنشده‌ها؟ | مدل جدید همین نسخه، کیفیت انسانی، CVE audit کامل، Docker/TLS/restore، بار تولید و remote CI جدید |
| 14 پیچیدگی اضافه؟ | چارچوب جدید/صف خارجی/DB جدید/Multi-Agent/tool loop اضافه نشده؛ helperها کوچک‌اند |
| 15 Local MVP آماده؟ | بله، با config/DB/model assets موجود و محدودیت‌های بیان‌شده |
| 16 انتشار عمومی آماده؟ | **خیر؛ از پاس‌شدن این تست‌ها چنین نتیجه‌ای نمی‌گیریم** |
| 17 موانع با اولویت؟ | جدول زیر؛ مورد Critical بازِ تأییدشده در مسیرهای محلی آزموده‌شده پیدا نشد |

| اولویت | کار باقی‌مانده |
| --- | --- |
| High | یک Live کامل بودجه‌دار روی نسخهٔ نهایی؛ gold انسانی و سنجش relevance؛ بازبینی امنیت/وابستگی و secrets واقعی محیط تولید |
| High | تأیید deployment واقعی HTTPS/proxy/cookie، Docker، backup/restore جدا، ظرفیت/بودجهٔ عملیاتی و credentialهای کم‌اختیار |
| Medium | trace/retention دائمی و dashboard دقیق‌تر stage/fallback، p99 و utilization منابع، در صورت نیاز سقف پولی اتمیک |
| Medium | حذف تدریجی5 adapter قدیمی، سنجش وسیع‌تر زبان‌های مرکب/ابهام و مسیرهای legacy snapshot |
| Low | کامل‌کردن ترکیب‌های مرورگر اجرا‌نشده، بهینه‌سازی chunk سه‌بعدی فقط در کار مرتبط، بازخورد کاربر با طراحی حریم خصوصی |

این نتیجه پایان پیاده‌سازی موجهِ محلی این درخواست است؛ موارد خارجیِ بالا به‌عنوان
انجام‌شده یا تضمین کیفیت عمومی پنهان نشده‌اند. برای انتشار عمومی باید شواهد مستقل
همان محیط و همان نسخه به آن افزوده شود.
