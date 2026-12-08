# ممیزی فنی نهایی راد — 2026-12-08

## جمع‌بندی تصمیم

**برای ارائهٔ کنترل‌شده روی محیط محلی فعلی، مسیرهای اصلی محصول قابل استفاده‌اند. برای انتشار عمومیِ محصول با وعدهٔ جست‌وجوی معنایی و مقایسهٔ قیمت تازه، تأیید انتشار نمی‌دهم.** علت، نقص اثبات‌شده در بسته‌بندی encoderهای استقرار، پوشش محدود شواهد تازهٔ خرید و گیت‌های تأییدنشدهٔ مدل زنده/محیط عملیاتی است؛ نه شکست عمومی تست‌های برنامه.

کد مبنا: `c334376924e456e9c30492bbeaf6805a5df18328`، شاخهٔ `design/ui-polish-20261208-040055`. ابتدای کار worktree و index خالی و fetch تازه، فاصلهٔ upstream برابر `0/0` بود. ممیزی روی همین منبع انجام شد. گزارش و به‌روزرسانی حافظه تغییر مستندات هستند؛ **کد برنامه، تنظیمات، وابستگی‌ها، داده‌های اصلی و بردارها اصلاح نشده‌اند. commit، push و deploy انجام نشد.**

هیچ آسیب‌پذیری Critical یا نفوذ موفقی در دامنهٔ بررسی مشاهده نشد. این عبارت به معنی نبود آسیب‌پذیری نیست. یافته‌های امنیتی بررسی‌شده، محیط محلی و محدودیت ابزارها در ادامه مشخص‌اند.

| وضعیت | شواهد این ممیزی |
| --- | --- |
| پاس | 753 تست بک‌اند، 51 تست فرانت‌اند، 159 تست مرورگر؛ lint/type/build/architecture/secrets/pip check |
| پاس محدود به قراردادها | 162/162 eval رایگان، امتیاز قراردادها 100، صفر تماس مدل؛ این امتیاز، دقت LLM نیست |
| پاس فنی بازیابی | 1167 سند، 2334 بردار CLIP و 1167 بردار E5، 1167 تصویر کش‌شده؛ اجرای encoderهای واقعی محلی و بررسی RAG |
| پاس مسیرهای داده | 2334 درخواست محصول/درگاه، صفر خطای هویت/بازار/HTTP در اجرای نهایی |
| پاس در محیط موقت | نصب migration تا 011، انطباق مدل/schema، بازیابی منطقی کاتالوگ آزمایشی |
| نیازمند رفع/تصمیم | F-01 بسته‌بندی semantic، F-02 کیفیت دادهٔ خرید، F-03 پرش چیدمان، F-04 پوشش CI |
| نیازمند تأیید جدا | G-01 ارزیابی زندهٔ کل مجموعه، G-02 محیط عملیاتی واقعی |

## دامنه، محیط و روش حفاظت

محیط اصلی PostgreSQL روی `55432`، API روی `8000` و Vite روی `5173` حفظ شد. `make doctor-db` فقط خواندنی اجرا شد: دیتابیس در دسترس، migration `011`، extension `vector=0.8.7` و 1167 کفش. پیام `ai_operational=unverified_without_explicit_live_eval` عمداً معتبر باقی می‌ماند.

برای کارهای نوشتنی، یک **کلاستر PostgreSQL جدا روی loopback:55439** و سه دیتابیس دورریختنی ساخته شد. انتقال کاتالوگ از منبع با transaction خواندنی و snapshot سازگار انجام شد. فقط جدول‌های عمومی کاتالوگ، منابع، نرخ‌ها و embedding منتقل شدند؛ نشست، اطلاعات بازدیدکننده، مدیریت و سابقهٔ eval/چت اصلی منتقل نشد. حساب آزمایشی و تمام رخدادهای نوشتنی مرورگر، مصنوعی و متعلق به این محیط جدا بودند.

API آزمایشی `8001`، Vite آزمایشی `5174` و preview خروجی production build روی `5175` اجرا شدند. API آزمایشی در حالت development، بدون کلید مدل و با worker ارزیابی، دریافت خودکار FX و refresh تصویر غیرفعال بود. سقف HTTP آزمایشی برای مسیرهای انبوه افزایش داده شد؛ این اجرای انبوه، آزمون rate limit تولید نیست. تست‌های خود rate limit جداگانه در suite اجرا شدند.

عرض‌های مرورگر اصلی: `1440×1000`، `820×1180` و `390×844`؛ تست‌های UI اندازه‌های `360/375/768/1280`، landscape و reduced motion را هم پوشش می‌دهند. بررسی مستقل build شامل 24 بازدید از 8 مسیر در عرض‌های `1440/820/390` بود. اندازهٔ آزمایش تکرار CLS، `390×844` است.

مدرک‌های خصوصی و اسکریپت‌های بازتولید در `.local/final-system-audit-20261208-01/` نگهداری شده‌اند؛ در Git قرار نمی‌گیرند. [رسید پاک‌سازی‌شدهٔ نتایج](final-system-audit-2026-12-08.json) همراه گزارش است. این گزارش دادهٔ خام، credential، شناسهٔ واقعی بازدیدکننده یا متن گفت‌وگوی خصوصی ندارد.

## معماریِ مشاهده‌شده

| لایه | پیاده‌سازی واقعی و مسئولیت |
| --- | --- |
| رابط | React 19/TypeScript، Vite، SPA با React Router و lazy routeها در `frontend/src/App.tsx`؛ TanStack Query برای دادهٔ سرور، state فرم‌ها و comparison context برای انتخاب‌ها |
| مسیرها | `/`، `/shoes`، `/shoes/:slug`، `/finder` با سه تجربه، `/compare`، `/brands`، `/categories`، `/about`، `/admin`؛ مسیر قدیمی `/semantic-search` به finder می‌رود |
| API | FastAPI؛ `api/routes.py`، `advisor.py`، `explanations.py`، `admin.py`، `evaluations.py`، `observability.py`؛ SQLAlchemy repository/service و schemaهای Pydantic |
| داده | PostgreSQL 18، pgvector/pg_trgm، Alembic با head `011`؛ JSONB برای payload منبع و state، ستون/جدول ساختاریافته برای هویت، قیمت، اندازه و provenance |
| AI | LangGraph محدود، LangChain و `gpt-6-luna` از Metis؛ تنها provider adapter در `services/llm.py`؛ E5 متن، CLIP متن/تصویر، SQL eligibility، Python ranking |
| کار پس‌زمینه | worker ارزیابی با lease در PostgreSQL، maintenance محدود retention و اختیاری refresh تصویر، refresh نرخ ارز؛ lifespan در `main.py` آن‌ها را مدیریت می‌کند |
| ذخیره‌سازی محلی | کش وزن‌ها/تصاویر زیر `.local/embeddings`، عکس/مدل/فونت‌های ارائه در public فرانت؛ archiveهای خام وارد image نمی‌شوند |
| احراز هویت | حساب مشتری/ثبت‌نام عمومی ندارد. پنل مدیر session مات و قابل ابطال دارد؛ چت و explanation مالک ناشناس مجزا دارند. چندمستاجری سازمانی موضوع این محصول نیست |
| استقرار | backend Docker غیر root، frontend Nginx غیر root، PostgreSQL Compose؛ migration identity جدا از DML runtime identity؛ CI در GitHub Actions |

Redis، Celery، درگاه پرداخت آنلاین، سفارش واقعی، webhook، آپلود عمومی فایل و ابزار shell/SQL/URL دلخواه برای agent در مسیرهای محصول مشاهده نشد؛ ارزیابی ویژگی‌های امنیتی مخصوص آن‌ها **نامرتبط** است. لینک «خرید» خروج به فروشگاه است، نه پرداخت در راد.

## مسیرهای کاربر، از رابط تا داده

### کشف، فیلتر، جزئیات و مقایسه

`Catalog.tsx` و filterها → query string و `lib/api.ts` → `GET /api/catalog` و `/facets` → `CatalogRepository.conditions/catalog` → SQL با پارامترهای bindشده → schema پاسخ → کارت‌های واقعی. دستهٔ افقی تک‌انتخاب و sidebar چندانتخاب در مرورگر آزموده شد. مرتب‌سازی، pagination، متن شبیه script، URL و برگشت/جلو در تست‌های journey/category پوشش دارند.

کارت محصول → `GET /api/shoes/{slug}` → `CatalogService.detail` و repositoryها → مشخصات/measurements/variants → `Detail.tsx` و `ProductGallery`. انتخاب رنگ با query string، عکس دقیق، dialog، focus و fallback تصویر/3D آزمایش شد. انتخاب مقایسه → `/compare` → `GET /api/compare?ids=…&ids=…` → جدول مقایسه؛ سقف چهار شناسه در backend اعمال می‌شود، ترتیب انتخاب و نام‌های چسبان RTL در مرورگر پوشش دارند.

### قیمت و درگاه داخلی

`StoreOffers` → `GET /api/shoes/{slug}/offers?market=iran&page_size=…` → `repositories/offers.list_offers` → شواهد منبع، freshness، currency/FX، کیفیت اظهارشده و `price_comparison.attach_comparisons` → کارت خرید. مبلغ اصلی Decimal است؛ تبدیل ریال به تومان و quote ارز timestamp/منبع دارند. قیمت MSRP تبدیل‌شده جای موجودی یا قیمت واقعی فروشگاه معرفی نمی‌شود.

`core/retailer_evidence.assess` فقط URL تأییدشده، هویت بازبینی‌شده، بازار IR، مشاهدهٔ غیرآینده و منقضی‌نشده، موجودی مثبت و قیمت مثبت IRR/IRT را eligible می‌داند. جملهٔ فروشنده، کشور ادعاشده و حدس قیمت از هم جدا هستند؛ هیچ‌کدام گواهی اصالت نیستند. درخواست اختیاری quality-estimate، POST مستقل با محدودیت مصرف است؛ در این ممیزی تماس واقعیِ پولی آن اجرا نشد. تست‌های mock و ذخیره/نمایش آن اجرا شدند.

آمار impression/click با account و visitor مصنوعی در DB موقت بررسی شد؛ ورود، عدم دسترسی ناشناس، CSRF، logout و نتیجهٔ ثبت‌شده در analytics بررسی شدند. درخواست واقعی خرید/پیام به فروشگاه ارسال نشد.

### نمونهٔ جست‌وجوی فارسی و RAG

نمونهٔ محصول: «برای پیاده‌روی کفش می‌خوام؛ ترجیحاً نایکی، ارزان و بادوام».

1. `Finder.tsx` و اجزای advisor پیام را فوراً در سمت کاربر نمایش می‌دهند؛ `GET /api/advisor/session` نشست HttpOnly و version می‌دهد. سپس `POST /api/advisor/turn` شامل `request_id`، `version` و پیام است.
2. API مبدأ، schema و context حساس را بررسی می‌کند. `services/advisor.turn` مالکیت، TTL، version، digest/idempotency و lease را کنترل و **قفل را قبل از graph/provider آزاد می‌کند**.
3. `advisor_graph.run` state را validate می‌کند؛ `recursion_limit=8` دارد. مسیر interpret/merge/decide/recommend/respond و followup کنترل‌شده است؛ `advisor_guidance.MAX_QUESTIONS=3`، سقف نشست 24 turn و TTL یک روز است.
4. مدل از `services/llm.structured` یک پیشنهاد ساختاریافته/`CatalogSearchTool` می‌دهد، نه SQL و نه انتخاب آزاد ID. `search_intent`، `intent_evidence`، `requirement_changes` و guidance شواهد و delta را کنترل می‌کنند؛ ترجیح «ترجیحاً نایکی» نباید بی‌دلیل شرط قطعی شود و «ارزان» نباید عدد ساختگی تولید کند.
5. `repositories/recommendations.eligible/conditions` محدودیت‌های قطعی را با SQL و provenance اندازه می‌سنجد؛ unknown جای صفر نیست. سپس `recommendations._search` سند و scoreهای cosine همان مدل را دریافت می‌کند. query فارسی با E5 و query مناسب CLIP جدا encode می‌شود؛ فضاهای 384 و 512 بعدی با هم جمع نمی‌شوند. وزن کانال به نوع query وابسته است.
6. `recommendation_scoring` امتیاز و ترتیب نهایی را تعیین می‌کند؛ LLM مجاز به رتبه‌بندی مجدد نیست. نتایج حداکثر 9 کارت با Match Score مهندسی هستند، نه احتمال راحتی/تناسب پا.
7. `rag_context.retrieve/build` فقط محصولات مجاز و facts فعلی، واحد، provenance، content hash و خرید معتبر را به context محدود وارد می‌کند. `ai_prompts.GROUND` در پیام system و JSON context در پیام humanِ `ChatPromptTemplate` قرار می‌گیرند.
8. `rag_generation.validate` شناسه، مقدار، واحد، wording مجاز، ترتیب، limitation و followup را کنترل و منبع فعلی را دوباره می‌خواند. پاسخ عددی/مقایسه‌ای می‌تواند کاملاً قطعی باشد. failure توضیح، کارت معتبر را حذف نمی‌کند؛ wrapper بیرونی `answer` حتی شکست context را به پاسخ unavailable محدود تبدیل می‌کند.
9. توضیح deferred با `ai_jobs` مالکیت و lease مستقل دارد، بعداً poll می‌شود و کار نامطمئن/failed خودکار دوباره صورت‌حساب نمی‌خورد. frontend draft، pending، retry صریح و نتیجهٔ باقی‌مانده را مدیریت می‌کند.

**این مسیر از روی کد و تست‌های قطعی/mock تأیید شد؛ گام Metis در این ممیزی اجرا نشد.** API بدون کلیدِ آزمایشی به‌درستی `intent_unavailable` داد؛ این خروجی آزمونِ outage است، نه ناتوانی تازهٔ مدل در جملهٔ بالا. gold همان جمله با شناسهٔ `shopping_walking_nike_budget_durable` در v6.6 وجود دارد.

### تهیه و ذخیرهٔ retrieval

`embeddings/documents.build_document` هویت، attributes و اندازه‌ها با واحد/منبع را به سند deterministic تبدیل می‌کند؛ قیمت و موجودی ناپایدار جزء embedding فنی مدل نیستند. CLIP مدل `openai/clip-vit-base-patch32` با revision/recipe ثابت و pooling chunkهای متن است؛ E5 مدل `intfloat/multilingual-e5-small` با prefixهای query/passage و pooling/L2 مستقل. تعریف دقیق در `embeddings/spec.py` و `text.py` است.

`models/embeddings.py` و migrationهای `005/008` جدول‌های `embedding_models`، `product_embeddings` و `product_text_embeddings` را تعریف می‌کنند. کلید مدل/محصول/modality، content hash، provenance و timestamp نگه داشته می‌شود. retrieval SQL ابتدا eligibility را محدود می‌کند، بعد cosine دقیق را روی جمعیت مجاز حساب می‌کند؛ این پیاده‌سازی، ANN سراسری با HNSW نیست. برای 1167 مدل فعلی وجود ANN شرط صحت نیست؛ رشد آینده باید با اندازه‌گیری تصمیم‌گیری شود.

## اجراها و نتایج تازه

| فرمان/آزمایش | نتیجه و محدوده |
| --- | --- |
| `make architecture` / `make secrets` | پاس؛ مرز provider/service و اسکن فایل‌های tracked فعلی. اسکن همهٔ تاریخچه یا مجوزهای GitHub نیست |
| `make lint` | Ruff، mypy، ESLint و TypeScript پاس؛ حدود 9.33s |
| `pytest -q -k 'not test_runtime_role_rejects_replication_and_membership'` | **753 passed، 2 deselected**؛ زمان خود pytest حدود 106.49s، کل runner حدود 111.13s |
| `npm --prefix frontend test` | **51/51**، 18 فایل، حدود 3.31s کل runner |
| `make build` | پاس، حدود 6.30s کل؛ هشدار موجود chunk مربوط به Three.js باقی است |
| `.venv/bin/python -m pip check` | پاس؛ سازگاری وابستگی است، اسکن vulnerability نیست |
| `python -m app.evaluations --profile regression --output …` | 162/162، gate pass، 0 call، $0 مصرف مدل؛ p50/p95 موارد 13.28/561.73ms در همین محیط |
| `scripts/verify_retrieval.py --encoders` با offline flags | پاس؛ صفر خطا، حدود 21.81s داخل verifier؛ 1167 سند، 3501 بردار، 1167 cached image |
| Playwright غیر `@live` | **159/159**، 332.30s؛ سه پروژهٔ viewport؛ برخی مسیرهای AI/admin-eval mock هستند |
| production build preview | 24 بازدید، صفر pageerror، صفر requestfailed مشاهده‌شده و صفر overflow افقی؛ actual Nginx نیست |
| HTTP تمام کاتالوگ | 2334/2334 پاسخ صحیح؛ 10.92s، concurrency=4، p50=18.07ms، p95=24.48ms؛ فقط loopback روی DB موقت |
| migration و schema | دو DB خالی تا head 011 نصب شدند؛ پس از import تمام ORMها، `compare_metadata=[]` |
| integrity | orphan اندازه/درگاه=0، slug تکراری=0، اندازهٔ NaN/Infinity=0 در پرس‌وجوهای اجراشده |
| backup/restore | `pg_dump` و `pg_restore` کپی مصنوعی، 12.48s؛ count و hash محتوای 6 جدول shoes/measurements/variants/offers/CLIP/E5 برابر |
| GitHub CI کامیت مبنا | استعلام تازهٔ check-runs: backend و frontend هردو success؛ [اجرای 48018604831](https://github.com/am-ma-karami/torob-sneakers-technical-project/actions/runs/48018604831)؛ الزام branch protection بررسی نشد |
| `npm audit --json --ignore-scripts` | یک advisory کم‌خطر در dependency توسعه؛ F-05. هیچ نصب/اصلاح خودکاری انجام نشد |
| OSV نسخه‌های lock پایتون | endpoint با HTTP 403 در دسترس نبود؛ بنابراین «Python بدون vulnerability» ادعا نمی‌شود |

دو تست عمداً حذف‌شده نقش/عضویت PostgreSQL می‌سازند؛ مطابق منع تغییر مجوزهای این درخواست اجرا نشدند. بررسی‌های دیگر نقش runtime در suite اجرا شدند؛ این استثنا نه pass است و نه شاهد شکست.

اجرای اولیهٔ pytest با تنظیمات غیرمعمول harness، 745 pass/8 fail داشت؛ proxy secret، CORS پورت جایگزین و خاموش‌بودن telemetry علت بودند. تنظیمات استاندارد تست فقط در subprocess موقت اعمال و تمام suite مجاز دوباره پاس شد. اسکریپت موقت HTTP ابتدا `limit` به جای `page_size` فرستاد و 422 گرفت؛ با پارامتر قرارداد واقعی تمام 2334 مسیر مجدداً تأیید شد. ابزار heuristic نام کنترل نیز چند false positive داشت؛ درخت AX واقعی Chromium کنترل بدون نام در catalog نشان نداد. هیچ‌یک به‌عنوان باگ برنامه گزارش نشده‌اند.

### SQL و کاراییِ محدود

تعداد statementهای خواندنی با SQLAlchemy event و API واقعی در process آزمایشی اندازه گرفته شد:

| مسیر | تعداد SELECT |
| --- | --- |
| catalog با page_size=1 و با 48 | هرکدام 2؛ نشانه‌ای از N+1 وابسته به تعداد کارت در این مسیر نیست |
| detail نمونهٔ EVO SL | 8 |
| compare دو محصول | 3 |
| پنج درگاه داخلیِ یک محصول | 9 |

پلان `EXPLAIN (ANALYZE, BUFFERS)` فیلتر Nike/وزن<250/limit24 در رسید خصوصی ثبت است. اندازهٔ کوچک داده و اجرای loopback معیار ظرفیت تولید نیست؛ هیچ load test روی منبع یا API پولی اجرا نشد. pool و timeout در `db/session.py`، claim/lease کوتاه و quota اتمیک در `ai_runtime/ai_jobs/advisor` و تست‌های concurrency بررسی شدند. نبود deadlock در suite، اثبات نبود race در همهٔ بارهای ممکن نیست.

### کیفیت داده و معیار AI

در snapshot این ممیزی: **1167 کفش، 27048 اندازه، 3845 variant، 13130 offer_listing**. جدول `offers` قدیمی با 4739 ردیف archive است و با شمار current listings جمع نمی‌شود. از 928 درگاه داخلی، 379 مدل URL داخلی تأییدشده و 788 مدل هیچ URL داخلی تأییدشده ندارند. 68 snapshot داخلی تازه، 36 snapshot واجد همهٔ شروط خرید، روی فقط **8 مدل** هستند. 517 درگاه کیفیت unknown دارند؛ unknown درست است و نباید با حدس تبدیل به واقعیت شود. هیچ فروشگاه خارجی در snapshot شرط تازگی مشاهده را نداشت؛ label تاریخی `in_stock` به معنی موجودی امروز نیست.

v6.6 شامل **274 مورد در 14 task** است: 162 قرارداد رایگان و 112 مورد نیازمند اجرای زنده؛ splitها 252 regression، 17 holdout و 5 development هستند. ورودی/expected/rubricهای صریح، oracle SQL پیش از اجرای candidate، checks واحد/شناسه/منبع و mutation/fault guardها بررسی شدند. taskها شامل intent، intent_guard، merge، reference، route، grounding/guard، retrieval، conversation، fault، pipeline، source، guidance و price_context هستند.

رکورد تاریخی آخرین اجرای کامل زنده **111/112 و gate FAIL** بود؛ بعد از آن 12/12 تکرار متمرکز روی اصلاحات پاس شده، اما اجرای کاملِ پاس‌شدهٔ بعد از اصلاحات ثبت نشده است. این اعداد با خروجی تازهٔ رایگان جمع زده نمی‌شوند. امتیاز 100 قراردادها، قبولی format/logic/reference مشخص را نشان می‌دهد؛ رضایت کاربر، relevance بصری، اصالت یا دقت مکالمهٔ مدل واقعی را اندازه نمی‌گیرد. independent human review همچنان pending است؛ جزئیات G-01.

بررسی واقعی encoderها فقط cached bytes و سازگاری بردار با سند/revision را اثبات می‌کند؛ تازگی محتوای امروز CDN یا فروشگاه‌ها را اثبات نمی‌کند. هیچ بردار مجدداً ذخیره یا جایگزین نشد.

## امنیت، دسترس‌پذیری و عملیات: چه چیزی واقعاً تأیید شد

- تست‌های مرز HTTP شامل Host/Origin مجاز، CSRF، header تکراری/مبهم، Content-Length/chunk/body deadline، پاسخ خطای عمومی و هدرهای محافظ اجرا شدند. cross-origin search=403، بدنهٔ بیش از 16KiB=413، schema/ID/بازهٔ ناسازگار=422، admin ناشناس=401 و نشست چت نامعتبر=410 مشاهده شد.
- queryها bind هستند؛ URL outbound از registry اپراتور و scheme/domain/path کنترل می‌شود؛ arbitrary URL از کاربر به tool داده نمی‌شود. redirect/stream/decompression bounds و path traversal تست شدند. کد markup کاربر در catalog به‌عنوان متن دیده شد. تست injection در context و اطلاعات حساس، مالکیت explanation، تغییر منبع، replay/version و quotas پاس شدند. این‌ها اثبات مصونیت عمومی از XSS/SSRF/agent injection نیستند.
- پسورد admin با PBKDF2-SHA256، salt تصادفی و 600000 iteration؛ session hash، انقضا، revoke/logout و CSRF مستقل دارد. cookieهای admin/advisor در production Secure و HttpOnly هستند؛ cookie روی HTTP آزمایشی عمداً معادل TLS تولید نیست. کلید مدل فقط backend است؛ tracing بیرونی LangSmith صریحاً خاموش است.
- LLM timeout=15s، max_retries=0، حداکثر 4 تماس هر operation، محدودیت context/output و سهمیه‌های اتمیک DB دارد. concurrency semaphore محدود است؛ محدودیت هر process را با ظرفیت کل replicaها یکی ندانید. UTC در زمان‌های ذخیره و budget روزانه استفاده می‌شود.
- tracing داخلی correlation/waterfall، model/prompt/code/evaluator fingerprints، token usage معلوم/نامعلوم، هزینهٔ معلوم/نامعلوم، outcomes و KPI population مجزا دارد. retention محدود و خطای ذخیرهٔ trace اندازه می‌شود. هشدارها فعلاً داخل پنل‌اند؛ delivery خارجی/on-call اثبات یا فعال نشده است.
- فونت/RTL، ترتیب پیام‌های کاربر و مشاور، pending ارسال، scroll داخل گفتگو، draft preservation، خطای مدل، جابه‌جایی mode، focus dialog و restoration، کلیدهای gallery/3D، reduced motion و failure fallback در تست‌های مرورگر پوشش دارند. بررسی screenshotهای build هم انجام شد.
- AX tree واقعی catalog کنترل تعاملی بی‌نام نشان نداد. نسبت کنتراست توکن‌های موجود: متن/سطح=14.86، متن فرعی/سطح برجسته=6.45، mint/selected=8.34، border-control/سطح=3.53. این اندازه‌گیری محدود و تست‌های keyboard جای audit کامل WCAG، screen reader واقعی یا موبایل فیزیکی را نمی‌گیرند.
- Docker CLI و chrome-devtools MCP موجود نبودند؛ هیچ image ساخته/اجرا یا Lighthouse انجام نشد. طبق [SKILL.md ابزار web-perf](/Users/parsaalikhani/.codex/skills/web-perf/SKILL.md) با دستور «If unavailable, STOP»، گردش‌کار آن skill متوقف شد؛ بررسی مستقل با Playwright/CDP/PerformanceObserver ادامه یافت. هیچ ادعای نمرهٔ Lighthouse، field INP یا Core Web Vitals عمومی نداریم.
- build فرانت، chunk اصلی 479.89kB، orientation metadata برابر42.77kB و chunk lazy مربوط به orbit برابر626.41kB تولید کرد. صفحهٔ خانه در نمونهٔ cold context حدود1.93MB transfer محلی داشت. load محلی سریع است ولی شبیه‌سازی شبکهٔ کند/CPU ضعیف و ظرفیت دستگاه واقعی نیست. caching/compression Nginx از روی config بررسی شد و در runtime تولید اندازه‌گیری نشد.

## یافته‌ها، به ترتیب اهمیت

### F-01 — High — بسته‌بندی پیش‌فرض encoderهای جست‌وجوی معنایی ناقص است

**نوع:** نقص تأییدشدهٔ بسته‌بندی/استقرار؛ **اطمینان:** بالا دربارهٔ مسیر وابستگی و fallback، اجرای image واقعی ناممکن بود.

**اثر:** image پیش‌فرض backend حتی با بردارهای صحیح در DB، encoder query متن/تصویر را در اختیار ندارد؛ نتیجه ممکن است 200 و 9 کارت باشد اما کانال semantic صفر است. ارائهٔ این استقرار به‌عنوان hybrid semantic کامل درست نیست. SQL constraints و نمایش هشدار حفظ می‌شوند؛ این فقدان، دورزدن شرط سخت یا نفوذ نیست.

**شاهد:** `backend/Dockerfile:4–7` فقط requirements.lock نصب می‌کند؛ torch/transformers/Pillow در requirements-embeddings.lock جدا هستند. `.local` تازه و خالی است؛ backend در `compose.yaml:17–65` mount مدل ندارد. `services/search.py:22` و `:42` کش محلی می‌خواهند؛ `embeddings/text.py:15` و `:72` به E5 محلی متکی‌اند. `recommendations.py:140–167` خطا را به fallback تبدیل می‌کند. `/ready` در `api/routes.py:36` فقط DB و catalog را می‌سنجد.

**بازتولید:** اسکریپت خصوصی data-audit، با meta-path موقت واردکردن ماژول‌های غایب در image پیش‌فرض را رد کرد و روی کاتالوگ واقعیِ کپی‌شده `recommendations.search` را با intent معتبرِ Nike/weight≤250 اجرا کرد. **انتظار:** E5/CLIP query و کانال semantic قابل استفاده. **واقعیت:** status=ok، returned=9، eligible=33، degraded_reason=`no_fresh_semantic_evidence` و هر سه channel count=0. صحت برند/وزن مستقل با SQL پاس شد. frontend در `FinderResults.tsx:141` این degradation را اعلام می‌کند؛ خطا پنهانِ کامل نیست.

**پیشنهاد:** بعد از مجوز پیاده‌سازی، image/profile مخصوص semantic با lock سازگار و وزن‌های pinned/checksummedِ آماده یا volume خواندنی تعریف شود؛ download را وارد HTTP نکنید. readiness قابلیت AI را از liveness جدا کنید. **تأیید اصلاح:** ساخت/اجرای image تمیز، بدون کش میزبان و بدون اینترنت inference، سپس E5 و CLIP query واقعی با nonzero کانال، بدون re-embedding بردارهای سالم.

### G-01 — High برای انتشار عمومی AI — اعتبارسنجی زندهٔ نسخهٔ نهایی کامل نیست

**نوع:** ریسک/شکاف شواهد انتشار، **نه باگ تازهٔ اثبات‌شدهٔ مدل**؛ **اطمینان:** بالا نسبت به نبود گیت نهایی، کیفیت فعلی مدل نامعلوم.

**اثر:** ادعای «مدل این نسخه دقیق است» از mockها، 162 قرارداد یا 12 تست متمرکز قابل استنتاج نیست. rubricهای نویسنده هم هنوز مستقل human-reviewed نشده‌اند.

**شاهد:** `evaluations/dataset.py` مجموعه v6.6 و fingerprint را تعیین می‌کند؛ `evaluations/audit.py:14–26` human review را pending و استقلال آن را صفر اعلام می‌کند. [گزارش تاریخی](shopping-readiness-2026-12-05.md) full111/112 FAIL و focused12/12 بعدی را جدا ثبت کرده است. در این ممیزی 112 مورد زنده عمداً اجرا نشدند.

**بازتولید/انتظار/واقعیت:** آخرین full-run و fingerprint را در پنل با نسخهٔ فعلی مقایسه کنید؛ انتظار گیت کامل موفق روی مدل/کد نهایی است؛ شواهد موجود چنین گیتی ندارند. اجرای تازهٔ رایگان فقط قراردادهای خودش را پاس کرد.

**پیشنهاد:** پس از مجوز و بودجهٔ جدید، ابتدا چند gold مهم با بازبین مستقل تثبیت و سپس یک full live bounded روی source منجمد اجرا شود؛ failureها و usage نامعلوم حفظ شوند، subset به‌جای کل مجموعه گزارش نشود. **تأیید:** همهٔ موارد منتخب، critical/family gates، تعداد واقعی تماس، timeout، token/cost معلوم و نامعلوم و source/corpus/prompt fingerprint قابل بازبینی باشند. این ممیزی مجوز استفاده از بودجه‌های قدیمی را تمدید نمی‌کند.

### G-02 — High برای انتشار اینترنتی — مسیر عملیاتی امن هنوز اجرا و اثبات نشده است

**نوع:** شکاف تأیید استقرار، نه آسیب‌پذیری exploitشده؛ **اطمینان:** بالا دربارهٔ اجرا‌نشدن، وضعیت سرور عمومی نامعلوم.

**اثر:** نمی‌توان از development/preview به TLS صحیح، Secure cookies، real-IP، runtime role محدود، بازیابی سرویس عمومی و ظرفیت/billing نتیجه گرفت.

**شاهد:** `compose.yaml:25–28`، `core/config.py:68–90`، `repositories/runtime_security.py:4`، `frontend/nginx.conf:12` و الزامات `docs/http-security.md`. Docker در این محیط وجود ندارد؛ deploy یا تغییر نقش طبق درخواست مجاز نبود. proxy/TLS واقعی بررسی نشد. restore حاضر فقط کپی آزمایشی بود.

**بازتولید/انتظار/واقعیت:** گیت release باید image واقعی + runtime DML-only + TLS edge + health/readiness + rollback/restore را در محیط هدف نشان دهد؛ فعلاً static review، guard tests و loopback داریم. health لایونِس با catalog readiness یکی نیست؛ Compose به‌طور مستند قبل از import می‌تواند زنده باشد و catalog خالی بماند.

**پیشنهاد/تأیید:** در مرحلهٔ استقرارِ جداگانه و مجاز، تست محدود DB role، startup failure، forwarded-IP از edge معتبر، cookies/CSP/CSRF روی HTTPS، timeout/rate limit، چرخهٔ scheduled jobs و restore از backup همان محیط اجرا شود. پس از آن smoke عمومیِ بدون هزینه و چک rollback مستقل؛ هیچ تنظیم امنیتی صرفاً برای سبزشدن startup حذف نشود.

### F-02 — Medium — پوشش لینک داخلی با پوشش قیمت/موجودی تازه فاصلهٔ زیادی دارد

**نوع:** محدودیت تأییدشدهٔ داده/عملیات؛ **اطمینان:** بالا برای snapshot، موجودی امروز فروشگاه‌ها مستقلاً بررسی نشده.

**اثر:** برای بخش بزرگی از مدل‌ها امکان تصمیم خرید داخلی با قیمت قابل اتکای فعلی نداریم. حتی برخی مدل‌های لینک‌دار قیمت/موجودی قابل استفاده ندارند. این موضوع برای هدف اصلیِ پیدا کردن نسخهٔ ارزان‌تر مهم است.

**شاهد:** اجرای خواندنی `dataset_quality.report`، `services/dataset_quality.py:103–145` و `core/retailer_evidence.py:9–38`: 379/1167 مدل لینک داخلی، 8/1167 مدل snapshot واجد شرایط خرید؛ 788 مدل فاقد URL داخلی تأییدشده و 517 listing با کیفیت نامعلوم. هیچ snapshot خارجی شرط زمانی تازگی را نداشت. مبنای آمار، TTL و هویت واقعی قرارداد است، نه صرف داشتن قیمت در payload.

**بازتولید:** report را با زمان UTC فعلی روی snapshot اجرا و linked_models را با eligible_snapshot_models مقایسه کنید. **انتظار:** قبل از وعدهٔ مقایسهٔ قیمت فعلی، محصولات ارائه‌شده حداقل شواهد خرید تازه و قابل رهگیری داشته باشند. **واقعیت:** 68 snapshot تازه، فقط36 eligible و فقط8 مدل؛ وجود لینک کافی نیست.

**پیشنهاد:** ابتدا refresh لینک‌های تأییدشده و پوشش مدل‌های منتخب، سپس پژوهش مدل‌های فاقد درگاه؛ exact generation/edition، موجودی IR، ارز و کیفیت seller را مستقل بررسی کنید. unknown و expired را صادقانه نگه دارید؛ TTL را برای پنهان‌کردن مشکل زیاد نکنید. workerهای محلی تاریخی reboot-persistent نیستند. **تأیید:** report قبل/بعد در کنار چند صفحهٔ عمومی قیمت/زمان/کیفیت، و مشاهدهٔ واقعی چرخهٔ scheduled refresh با failure/backoff؛ خارج از این ممیزی انجام شود.

### F-03 — Medium — پرش چیدمان در ورود مستقیم صفحات داخلی

**نوع:** نقص تأییدشدهٔ تجربه/کارایی؛ **اطمینان:** بالا دربارهٔ نمونه‌های بازتولیدشده، آمار کاربران واقعی نداریم.

**اثر:** در cold deep link، فوتر ابتدا داخل viewport می‌آید و پس از بارگذاری صفحه خارج می‌شود؛ کاربر با جابه‌جایی قابل مشاهده مواجه است.

**شاهد:** `frontend/src/App.tsx:121`، `components/Shared.tsx:50`، `styles.css:877–881`، `pages/Detail.tsx:36`. در preview build، سه cold context مستقل موبایل برای `/about` و EVO SL هریک CLS≈**0.237** ثبت کردند؛ brands در دو نوبت≈0.237 و یک نوبت≈0.074 بود. منبع shift بزرگ در PerformanceObserver، `FOOTER.site-footer` از y≈646 به خارج viewport بود. محاسبهٔ نهایی با session window انجام شد؛ جمع خام اولیه معیار نهایی نیست.

**بازتولید:** build فعلی، preview5175، context تازه390×844، ورود مستقیم بدون تعامل و ثبت layout-shift تا2.3s؛ هر مسیر سه بار. **انتظار:** هندسهٔ loading و صفحهٔ نهایی جابه‌جایی بزرگ قابل مشاهده ایجاد نکند. **واقعیت:** الگوی تکراری بالا. این local lab observation است؛ هدف CLS≤0.1 و قضاوت p75 واقعی از [تعریف Web Vitals](https://web.dev/articles/vitals) گرفته شده، اما هیچ p75 میدانی ادعا نمی‌شود.

**پیشنهاد:** skeleton متناسب route و رزرو ارتفاع viewport/محتوا؛ اندازهٔ عکس و فونت را حفظ کنید، animation را کورکورانه حذف نکنید. **تأیید:** تکرار cold/deep link، API کند، فونت دیررس در سه viewport؛ CLS session-window و نبود regression در focus/scroll و reduced motion.

### F-04 — Medium — CI تمام journeyهای اصلی مرورگر را گیت نمی‌کند

**نوع:** پیشنهاد طراحیِ گیت انتشار مبتنی بر شکاف تأییدشده؛ **اطمینان:** بالا.

**اثر:** CI سبز می‌تواند تغییر معیوب catalog/gallery/compare/advisor interaction را عبور دهد، چون آن‌ها در job مرورگر فعلی انتخاب نمی‌شوند. این ادعا به معنی شکست CI یا شکست فعلی journeyها نیست؛ هر159 تست این ممیزی پاس شد.

**شاهد:** `.github/workflows/ci.yml:88–93` فقط `e2e/evaluations.spec.ts` در desktop/mobile و با Vite/mocked API اجرا می‌کند. تست‌های واقعی دیگر در `frontend/e2e` هستند. backend/full lint/unit و freeeval در CI حضور دارند. check-runs کامیت مبنا واقعاً هردو success بودند؛ commit status قدیمیِ جداگانه population متفاوتی است و جای check-run نیست.

**بازتولید/انتظار/واقعیت:** selector آخر workflow را با `playwright test --list` مقایسه کنید؛ انتظار گیت چند مسیر بحرانیِ catalog→detail→compare و advisor failure/state و خرید است؛ واقعیت فقط suite مربوط به eval UI است.

**پیشنهاد/تأیید:** یک DB/API fixture ایزوله و چند journey اصلی بدون تماس پولی وارد job شود؛ `@live` و کلید واقعی هرگز در CI معمول فعال نشوند. با regression مصنوعیِ موقت و حذف بعد از آزمایش، ثابت شود گیت failure را متوقف می‌کند؛ branch protection فقط با مجوز جدا بررسی/تنظیم شود.

### F-05 — Low — advisory در dependency توسعهٔ minimatch

**نوع:** ریسک dependency تأییدشده، دسترسی runtimeِ سایت اثبات نشده؛ **اطمینان:** بالا برای version/advisory و dev-only بودن.

**شاهد/اثر:** `frontend/package-lock.json:2124`، minimatch11.0.9 زیر `@typescript-eslint/typescript-estree` با `dev:true`. npm audit یک Low گزارش کرد. [GHSA-3924-r96c-gp9w](https://github.com/advisories/GHSA-3924-r96c-gp9w) محدوده11.0.6–11.0.9 و نسخهٔ patched11.0.10 را اعلام می‌کند؛ مسئله poisoning کش matcher با options نامطمئن است، نه RCE/افشای داده. مسیر ورود options کنترل‌شده توسط بازدیدکننده به این ابزار lint مشاهده نشد.

**بازتولید/انتظار/واقعیت:** `npm audit --json --ignore-scripts` روی lock فعلی؛ انتظار dependency توسعهٔ اصلاح‌شده، واقعیت یک Low، صفر Moderate/High/Critical گزارش‌شده در همین استعلام. این نتیجه شامل image پایه و همهٔ packageهای Python نیست.

**پیشنهاد/تأیید:** در کار مستقل و مجاز، به‌روزرسانی محدود dependency/lock سازگار، سپس npm audit، lint/type/unit/build؛ اجرای `audit fix --force` توصیه نمی‌شود. در این ممیزی lock تغییری نکرد.

### F-06 — Low — metadata و پاسخ مسیرهای غیرصفحه برای انتشار SEO کامل نیست

**نوع:** محدودیت تأییدشده و پیشنهاد طراحی SEO؛ **اطمینان:** بالا برای preview/config، رفتار crawler/رتبه‌بندی واقعی بررسی نشده.

**اثر:** پاسخ `robots.txt` و `sitemap.xml` صفحهٔ HTML برنامه است؛ مسیر ناموجود و محصول ناموجود نیز در لایهٔ SPA HTTP200 می‌گیرند. crawler بدون اجرای JS، فقط پوستهٔ عمومی و title/description مشترک می‌بیند. title محصولات پس از render عوض می‌شود، canonical اختصاصی مشاهده نشد.

**شاهد:** `frontend/index.html:7–15`، `frontend/nginx.conf` بخش fallback `try_files ... /index.html`، `App.tsx:141` و `Detail.tsx:53`. در preview هر چهار مسیر200 و text/html بودند؛ برای robots/sitemap842bytes همان پوسته بود. فایل اختصاصی در public مشاهده نشد.

**بازتولید/انتظار/واقعیت:** GET مستقیم robots/sitemap/مسیرناموجود؛ انتظار فایل صحیح یا404 واقعی برای فایل غایب و سیاست آگاهانهٔ status/canonical محصول، واقعیت fallback SPA. UI مسیرناموجود پیام درست دارد؛ این مشکل بازکردن صفحهٔ موجود نیست.

**پیشنهاد/تأیید:** اگر جذب organic هدف انتشار است، robots/sitemap معتبر، canonical و metadata route-specific و سیاست404 در لایهٔ serving تعریف شود؛ prerender/SSR فقط با سنجش نیاز، نه مهاجرت خودکار معماری. curl بدونJS، URLInspection و browser refresh/back را پس از تغییر بررسی کنید.

## برنامهٔ اقدام به ترتیب وابستگی

**قبل از انتشار عمومی:**

1. F-01: بستهٔ semantic واقعاً قابل اجرا شود و با مدل/بردار موجود مقایسه شود؛ source/prompt/recipe بی‌دلیل عوض نشود.
2. F-02: حداقل برای مدل‌های شاخص و نمونه‌های ارائه، evidence خرید تازه و صادقانه فراهم شود؛ هدف پوشش مصوب و تاریخ گزارش مشخص باشد.
3. G-01: بازبینی مستقل goldهای حساس و سپس full live eval بودجه‌دار روی نسخهٔ منجمد؛ نتیجهٔ failure حفظ شود و امتیاز قراردادها جای کیفیت زنده ننشیند.
4. G-02: اجرای کانتینر و stage واقعی، TLS/role/proxy/cookie/restore/rollback/quotas. F-04 هم پیش از اتکا به CI به‌عنوان گیت release تکمیل شود.

**زود پس از آن/پیش از نمایش حرفه‌ای:** F-03 با آزمون CLS و شبکهٔ کند؛ F-05 به‌روزرسانی محدود ابزار توسعه؛ در صورت هدف organic، F-06. هرکدام تغییر مجزا و قابل بازگشت با تست متناسب داشته باشد.

**اختیاری و وابسته به اندازه‌گیری:** بودجهٔ asset و شبکهٔ کند برای orbit/فونت‌ها، RUM با سیاست حریم خصوصی، مانیتورینگ/هشدار عملیاتی خارج پنل، مرور مستقل relevance و fit، برنامهٔ نگهداری restore و refresh. اضافه‌کردن Redis/agentهای بیشتر/vector DB جدید یا تغییر LangGraph برای رفع مسائل ثابت‌شده لازم نیست.

## حدود نتیجه و تحویل

- اجرای production image، TLS، firewall، role واقعی محدود، امنیت میزبان، ظرفیت پایدار، billing واقعی، چرخهٔ آیندهٔ refresh و alert delivery بررسی عملیاتی نشده‌اند.
- هیچ تماس پولی با مدل، ارزیابی @live، تست نفوذ بیرونی، پیام خارجی، خرید، import/refresh فروشگاه یا تغییر موجودی/قیمت اصلی انجام نشد. latency و نرخ موفقیت Metisِ فعلی **نامعلوم** است؛ مصرف تماس/توکن/هزینهٔ مدل در این ممیزی **صفر** است.
- اسکن OSV با403 متوقف شد؛ پاک‌بودن Python از CVE ادعا نمی‌شود. NPM audit و secrets scan هم پوشش محدود مشخص دارند.
- restore کپی مصنوعیِ کاتالوگ، آزمون بازیابی اطلاعات نشست‌ها/کلیدها/فایل‌های واقعی یا backup تولید نیست؛ migration rollback روی دادهٔ واقعی انجام نشد.
- نمونه‌های browser/AX/contrast و تست‌های موجود جای audit همهٔ screen readerها، دستگاه‌ها، همهٔ URL/رنگ/فرم و تمام حالت‌های شبکه را نمی‌گیرند. 2334 مسیر تست‌شده فقط product+Iranian offers و کنترل هویت/بازار/وضعیت هستند، نه صحت مستقل هر ادعای فروشنده.
- پاس‌شدن build، test، encoder و guardها نبود باگ یا امنیت/کیفیت جهان‌شمول را ثابت نمی‌کند. ادعاهای تازه از تاریخچه جدا نگه داشته شده‌اند.
- منابع برنامه با baseline هشِ فایل‌های tracked کنترل می‌شوند؛ فقط این گزارش، رسید پاک‌سازی‌شده، index مستندات و MEMORY مجاز به تغییرند. سرویس‌های متعلق به ممیزی در8001/5174/5175 و کلاستر موقت55439 خاموش شدند و فایل‌های credential مصنوعی حذف شدند؛ API و frontend اصلی هردو200 ماندند. وضعیت cleanup در رسید ثبت شده است.

**مرحلهٔ بعد، منتظر مجوز جداگانهٔ پیاده‌سازی است.** این گزارش توصیه برای اصلاح می‌دهد و خودش مجوز commit/push/deploy یا هزینهٔ مدل ایجاد نمی‌کند.
