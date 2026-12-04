# تطبیق چک‌لیست 45 موردی Harness Engineering

تاریخ بررسی: `2026-12-01`. این فایل دقیقاً همان45 عنوانِ تصاویر کاربر را به کد، تست
و محدودیت‌های موجود وصل می‌کند. دامنهٔ تیک‌ها **MVP محلی و موارد آزموده‌شده** است؛
هیچ تیکی تضمین همهٔ ورودی‌ها، کیفیت انسانی یا آمادگی انتشار عمومی نیست.

- **✓ تأییدشده:** قابلیت پیاده شده و شاهد مشخص در محدودهٔ گفته‌شده دارد.
- **◐ ناقص:** پایهٔ قابلیت وجود دارد، اما بخش مهمی از آن/اعتبارسنجی‌اش باقی است.
- **○ تأییدنشده:** برای نسخه/محیط هدف هنوز شاهد اجرا یا آمادگی کافی نداریم.

| بخش | تأییدشده | ناقص | تأییدنشده | کل |
| --- | ---: | ---: | ---: | ---: |
| AI Runtime Harness | 14 | 4 | 0 | 18 |
| Evaluation Harness | 7 | 3 | 0 | 10 |
| Development Harness | 9 | 2 | 0 | 11 |
| Operational Harness | 5 | 0 | 1 | 6 |
| جمع | **35** | **9** | **1** | **45** |

این35/45 «امتیاز دقت مدل» نیست؛ تعداد قابلیت‌های قابل تیک با دامنه و شواهد تعریف‌شده است.

## AI Runtime Harness — 14/18

| ID | عنوان تصویر | وضعیت | پیاده‌سازی و شاهد / باقیمانده |
| --- | --- | --- | --- |
| R01 | Input Guardrails | ✓ | Pydantic، BodyLimitMiddleware، Origin و محدودیت طول؛ تست‌های API و امنیت در مجموعه338تایی |
| R02 | Intent Validation | ✓ | search_intent.validate_intent و intent_evidence؛ معنا/عدد/واحد/نفی/شاهد؛ H2 و رگرسیون‌ها |
| R03 | Typed State | ✓ | schemas/advisor_state؛ نسخهٔ شناخته‌شده، هویت/ترتیب و رد ID تکراری؛ test_harness |
| R04 | Requirement Delta Management | ✓ | requirement_changes، advisor_followup.patch و advisor_graph.combine؛ حذف محلیِ هر فیلد و حفظ سایر شروط؛ بیان مبهم محافظه‌کارانه رد می‌شود |
| R05 | Product Reference Resolution | ✓ | advisor_references.resolve؛ شماره/نام، فعلی/قبلی، pending و رفع ابهام؛ تست مرجع و H4 |
| R06 | Snapshot Integrity | ✓ | دو snapshot مالک‌دار با نیاز/نسخه/زمان/ترتیب و hash؛ H3/H4 و کنترل واقعیِ223g در برابر توضیح999g |
| R07 | Context Engineering | ✓ | rag_context.build و بودجهٔ full prompt در llm؛ نیاز/محدودیت حفظ می‌شود؛ حد UTF-8 محافظه‌کارانه است، نه توکن billed دقیق |
| R08 | RAG Grounding | ✓ | retrieve/build/validate؛ شواهد جاری با واحد و منشأ، مرجع SQL مستقل و محدودیت دادهٔ گمشده |
| R09 | Output Validation | ✓ | rag_generation.validate و public؛ متن از claims مجاز، کنترل مقدار/واحد/ID/wording/ترتیب/تازگی |
| R10 | Hallucination Prevention | ✓ | رد ادعای ساختگی در نمونه‌های پوشش‌داده‌شده، wording مجاز و unknown صریح؛ تضمین معناییِ نامحدود ادعا نمی‌شود |
| R11 | Error Recovery | ✓ | خرابی evidence/context/provider کارت معتبر را حذف نمی‌کند؛ tests/test_reliability و test_ai_delivery |
| R12 | Deterministic Fallback | ✓ | rag_generation.fallback، پاسخ عددی بدون generation و عدم تکرار خودکار عملیات پولی نامطمئن |
| R13 | LangChain Integration | ✓ | services/llm.py تنها adapter مجاز؛ structured output، timeout، usage و domain validation |
| R14 | LangGraph Orchestration | ✓ | گراف محدود با عمق8، قرارداد turn معتبر، مالکیت/نسخه/idempotency و پایان صریح |
| R15 | Cost Control | ◐ | سقف call/input/output/concurrency، quota و cap ادمین موجود؛ سقف پولیِ اتمیک مستقل از تغییر تعرفه/کیف پول نداریم |
| R16 | Security & Privacy | ◐ | guardها، session/Origin/cookie، logs بدون متن/secret و تست‌های منفی موجود؛ بازبینی کامل وابستگی/محیط تولید و HTTPS هنوز لازم است |
| R17 | Observability | ◐ | X-Request-ID، trace store محلی با parent/child و KPIهای تعریف‌شده در [پنل observability](agent-observability.md) اضافه شد؛ پایش خارجی، پوشش مستقل collector و alerting تولید هنوز تأیید نشده‌اند |
| R18 | Performance Optimization | ◐ | مسیر قطعی، cache، توضیح جدا و اندازه‌گیری محلی موجود؛ cold/warm، RSS، p99 و ظرفیت واقعیِ همین نسخه کامل بررسی نشده‌اند |

## Evaluation Harness — 7/10

| ID | عنوان تصویر | وضعیت | پیاده‌سازی و شاهد / باقیمانده |
| --- | --- | --- | --- |
| E01 | Evaluation Dataset | ◐ |160 نمونهٔ نسخه‌دار با expected/rubric و split؛ برچسب‌های مصنوعی/ممیزی نیازمند کالیبراسیون انسانی‌اند |
| E02 | Intent Evaluation | ✓ | exact match و field F1، موارد عدد/نفی/واحد/شرط اضافه؛ داورهای مستقل و تست‌های آن‌ها |
| E03 | Retrieval Evaluation | ◐ | جمعیت مستقل SQL، هویت top1/MRR و benchmark قبلی موجود؛ relevance معنایی/تصویری انسانی کافی نداریم |
| E04 | Ranking Evaluation | ◐ | eligibility/ترتیب/عدم کنترل LLM و قواعد قطعی تست شده‌اند؛ درست‌بودن ترتیب برای خریدار نیازمند gold انسانی است |
| E05 | Grounding Evaluation | ✓ | value/unit/identity/wording/coverage/source و خطای جعلی tested؛ خروجی عمومی نیز کنترل می‌شود |
| E06 | Conversation Evaluation | ✓ | expected هر turn، حفظ/تغییر نیاز، conflict، مرجع و state؛ graph واقعی با مدل جعلی و شواهد Live تاریخی |
| E07 | Offline Evaluation | ✓ |76/76 روی نسخهٔ نهایی؛ CLI فقط ID خودش و mode=contract را claim می‌کند؛ صفر API |
| E08 | Live LLM Evaluation | ✓ | اجرای کامل115ff3ed پیش از اصلاح قفل نشست:83/84، امتیاز تجمیعی99.67، گیت قبول؛ خطای کوه/سایز حفظ شد. بازآزمایی همان نمونه2/3 موفق و گیت مردود؛ قابلیت eval تأیید شده، نه بی‌خطابودن مدل؛ اصلاح قفلِ بعدی76/76 قطعی دارد و اجرای پولی کامل دوباره نشده |
| E09 | Regression Quality Gates | ✓ | exact case success، critical-zero، coverage کامل، baseline سازگار؛100→100 در دو اجرای سازگار همین نوبت |
| E10 | Benchmark Reports | ✓ | JSON نسخه/مدل/prompt/corpus/زمان/usage/خطا و محدودیت‌ها؛ گزارش‌های تاریخی از نتایج تازه جدا هستند |

## Development Harness — 9/11

| ID | عنوان تصویر | وضعیت | پیاده‌سازی و شاهد / باقیمانده |
| --- | --- | --- | --- |
| D01 | AGENTS.md | ✓ | قواعد دائمی، مرزها، فرمان‌ها، migration/prompt/ranking/graph/eval و DoD |
| D02 | MEMORY.md | ✓ | وضعیت جاری، تصمیم‌ها، نقشهٔ فایل‌ها، شواهد و محدودیت‌ها؛ محرمانه‌ها خارج‌اند |
| D03 | Architecture Documentation | ✓ | index، گزارش جامع و6 نمودار واقعی، مستندات RAG/graph/search/state و workflow |
| D04 | Architecture Enforcement | ◐ | AST در تست و CI، صفر تخلف جدید؛5 استثنای نام‌دارِ adapterهای نمایشی قدیمی باقی است |
| D05 | Developer Commands | ✓ | Makefile: doctor/health، lint/test/build، معماری/secrets و eval؛ setup/import/migrate صریح و جدا |
| D06 | Automated Testing | ✓ |ممیزی338 backend، سپس339 محلی و2 حالت قفلِ نهایی؛32 frontend و مسیرهای browser منتخب؛ مدل واقعی پیش‌فرض مسدود، هدف DB محافظت‌شده؛ همه87 ترکیب مرورگر اجرا نشده‌اند |
| D07 | GitHub Actions | ✓ | اجرای46557368776 روی419e21d و اجرای اصلاح قفل46560507024 روی6f9b6d6: هر دو job موفق؛ lint/types/unit/build و تست مرورگر منتخب، migration/import/eval قطعی و pytest در GitHub اجرا شدند |
| D08 | CI Quality Gates | ◐ | گیت‌های محلی و remote موفق؛ API شاخه protected=false نشان می‌دهد، پس merge بدون گیت هنوز از راه branch protection ممنوع نشده است |
| D09 | Agent Feedback Loops | ✓ | baseline→reproduce→targeted test→اصلاح→گیت→docs/memory؛ بدون loop خودمختار یا مجوز دورزدن guard |
| D10 | Development Environment Safety | ✓ | رد production/DB نامناسب پیش از engine، schemaهای موقت، secrets خارج Git و @live opt-in؛ credential مستقل همچنان لازم است |
| D11 | Definition of Done | ✓ | docs/development-harness.md و ارجاع در AGENTS؛ تست/خطا/امنیت/مستندات/محدودیت و وضعیت انتشار |

## Operational Harness — 5/6

| ID | عنوان تصویر | وضعیت | پیاده‌سازی و شاهد / باقیمانده |
| --- | --- | --- | --- |
| O01 | Health Checks | ✓ | /health و /ready،503 امن در خرابی DB؛ doctor و make health بدون LLM؛ schema009 و1167 مدل تأیید شده |
| O02 | Resource Limits | ✓ | بدنه/ورودی/خروجی/call/timeout و concurrency محدود؛ حد concurrency در هر process است |
| O03 | Concurrency Management | ✓ | owner/version/lease/idempotency، transaction کوتاه، quota اتمیک؛ آزمون رقابت نشست و100 admission |
| O04 | Session Cleanup | ✓ | ai_maintenance دوره‌ای با batch محدود برای نشست/job/budget/metrics؛ تست حفظ نشست فعال و پاک‌سازی منقضی |
| O05 | Load Testing | ✓ | تست محلیِ ایزوله100 درخواست با8 همزمانی و مدل جعلی؛1 موفق/19 conflict مورد انتظار advisor و80 دستی موفق؛ نتیجه ظرفیت تولید نیست |
| O06 | Production Readiness | ○ | Local MVP قابل استفاده است؛ Docker/TLS/proxy/restore/بار واقعی/کیف پول، کالیبراسیون انسانی و خطای Live باقی‌مانده هنوز مانع انتشار عمومی‌اند |

## شواهد و نحوهٔ تکمیل باقی‌مانده

- [شواهد push، CI موفق و eval واقعی همین نسخه](publication-validation-2026-12-01.json)
- [گزارش جامع و پاسخ17 پرسش آمادگی](harness-engineering.md)
- [گزارش ماشینی و hash کد آزموده‌شده](harness-validation-2026-12-01.json)
- [تست بار محدود و سنجه‌های واقعی آن](harness-load-2026-12-01.json)
- [راهنمای eval و معنای امتیازها](llmops-evaluations.md)
- [فرمان‌ها و Definition of Done](development-harness.md)

E08 و D07 با شواهد جدید تکمیل شدند: اجرای واقعی مدل و هر دو job گیتهاب انجام شد.
رفع خطای مسیر مرورگر در419e21d بدون حذف تست/گیت انجام شد. شکست بعدیِ تست بار با
JUnit دقیق تشخیص داده شد: قفل NOWAIT در ذخیرهٔ نتیجه با درخواست رقیب برخورد می‌کرد.
این ایراد با انتظار محدود2 ثانیه فقط در ذخیره اصلاح شد؛ ورودی رقیب همچنان سریع409 می‌گیرد.
بازتولید قبل از اصلاح شکست خورد و بعد از آن339 تست کامل محلی و2 حالت قفل موفق بودند؛
eval قطعیِ hash جدید76/76 است؛ CI نهایی46560507024 نیز هر دو job را موفق تمام کرد. اجرای پولی84 مورد قبل از این اصلاح قفل انجام شده و
نباید امتیاز آن را اجرای کاملِ hash جدید نامید. مجموع87 فراخوانی از سقف100،
289931 توکن ورودی و13872 خروجی؛ هزینهٔ تعرفه‌ای برآوردی `$0.020343037`، نه تأیید برداشت
کیف پول. زمان اجرای کامل361.93 ثانیه؛ p50/p95 هدف3.69/9.49 ثانیه. داورهای این اجرا
قطعی‌اند؛ پاسخ‌ها از مدل واقعی متیس `gpt-6-luna` هستند. خطای پردازش «برای کوه سایز42»
در اجرای کامل و بازآزمایی دیده شد؛ امتیاز بالای کل جای آن خطا را نمی‌گیرد و اصلاح آن
هنوز انجام نشده است. بازآزمایی تک‌نمونه، امتیاز کل84 نمونه را بازنویسی نمی‌کند.

D08 همچنان ناقص است: API شاخه `protected=false` گزارش کرد؛ اجرای CI به‌تنهایی محافظت
شاخه را فعال نمی‌کند. برای O06 شواهد محیط واقعی استقرار و موارد High گزارش لازم‌اند.
برای E01/E03/E04 دادهٔ انسانیِ داوری‌شده لازم است و با تولید خودکار برچسب جایگزین نمی‌شود.
گزارش ممیزی اولیه سابقهٔ قبل از push/Live است؛ گزارش انتشار بالا شاهد جدید این نوبت است.
