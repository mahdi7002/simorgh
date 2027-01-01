# نقشهٔ کلان شواهد، پایان پروژه‌ها و تقویت SIMORGH

**تاریخ تهیه:** 2027-01-01  
**وضعیت:** برنامهٔ ممیزی و اجرا؛ نه گواهی تکمیل کل سیستم  
**مرز اجرا:** شاخهٔ مستقل `work/unified-activity-reporting-2027-01-01`  
**مرجع انسانی:** مالک پروژه

> KNOWN != INFERRED  
> CLAIMED != VERIFIED  
> PROPOSAL != COMMAND  
> PROVENANCE > elegance

## 0. خلاصهٔ تصمیم

هدف، ساخت یک «هستهٔ واحد حاکمیتی و گزارش‌دهی» است که تمام عامل‌ها، سرویس‌ها و ابزارهای متصل بتوانند از یک قرارداد رویداد، یک مدل گزارش، یک مدل شواهد و یک مسیر تصمیم‌گیری استفاده کنند.

این هدف به معنی ساخت یک daemon سنگین، یک مدل زبانی جدید، یک orchestrator موازی، ادغام اجباری همهٔ پایگاه‌های دانش یا ضبط پنهانی تمام فعالیت سیستم‌عامل نیست.

ساختار هدف:

1. انسان و منشور، مرجع نهایی تصمیم.
2. Governance موجود، مرجع مجوز و Human Gate.
3. Orchestration موجود، مرجع چرخهٔ اجرا.
4. ابزارها و عامل‌ها، اجراکننده‌های محدود با شناسه و قابلیت روشن.
5. قرارداد رویداد مشترک، برای گزارش فعالیت و وضعیت پوشش.
6. لایهٔ شواهد و provenance، برای پیوند خروجی به منبع قابل بازبینی.
7. گزارش‌خوان مشترک، برای مشاهدهٔ عامل، اجرا، تأیید، خطا، زمان و خلأ گزارش‌دهی.
8. مخازن دانش مستقل، با قرارداد ورود و منشأشناسی مشترک.

گزارش‌دهی هیچ اختیاری برای اجرای عملیات یا تأیید تغییر به دست نمی‌آورد.

## 1. وضعیت شواهد در شروع برنامه

### 1.1 checkout محلی

خروجی ترمینال مالک در 2027-01-01 نشان می‌دهد:

- ریشهٔ checkout: `<LOCAL_REPOSITORY_ROOT>`
- شاخهٔ فعال: `main`
- HEAD مشاهده‌شده: `479679f489c198678f28f457a01ef4570cc60427`
- شاخه با `origin/main` هم‌نام گزارش شده، اما working tree تمیز نیست.
- `main.py` تغییر محلی دارد.
- فایل‌ها و پوشه‌های untracked شامل `core/factory_control.py`, `core/web_gateway.py`, `dashboard/factory.html`, `data/web_archive/`, `research/`, `scripts/terminal_gateway.py`, `sys` و مسیرهای فارسی هستند.
- این موارد هنوز از نظر منشأ، هدف، وابستگی و مالکیت بررسی نشده‌اند.

**قانون حفاظت:** هیچ‌کدام از این تغییرها حذف، بازنویسی، stage، reset، clean، stash یا merge نمی‌شوند. نام فایل به‌تنهایی اثبات نمی‌کند که زائد یا خراب است.

شاخهٔ گزارش‌دهی از راه fetch دریافت شده و checkout نشده است. این انتخاب باید حفظ شود تا وقتی ممیزی تغییرات محلی تمام شود.

### 1.2 قراردادهای خود مخزن

اسناد عمومی مخزن، محدودیت‌های زیر را تعیین می‌کنند:

- `docs/BUILD_PRINCIPLES.md`: عمق قبل از عرض؛ قابلیت جدید پیش از اتصال به مسیر زنده به benchmark مستقل حداقل ۵۰ نمونهٔ واقعی و سند شواهد نیاز دارد؛ ایجاد لایهٔ خودمختار جدید به پایداری و gate نیاز دارد.
- `docs/AI_WORK_CONTRACT.md`: محدودهٔ کار، شواهد، تغییرات برنامه‌ریزی‌نشده و مجوز انسانی باید ثبت شوند.
- `docs/PROJECT_MAP.md`: وضعیت Git و وضعیت runtime دو نوع شاهد جدا هستند.
- `docs/AGENT_FABRIC.md`: عامل یا provider مرجع حاکمیت نیست؛ Apply نیازمند تأیید صریح انسانی است.
- `docs/SECURITY_PROVENANCE_BASELINE.md`: staging، verification، backup و apply اتمیک باید از هم جدا باشند.

هر توسعهٔ برنامه‌ریزی‌نشده باید در ماتریس کار مخزن ثبت و از تغییر canonical جدا بماند.

### 1.3 شواهد فعلی FTS

در بررسی قبلی کاربر:

- dump SQL و DB زنده در بخش nodes و memory_fts_content یکسان بودند.
- ۷۴ مقاله و ۷۴ ردیف FTS در Sandbox اصلاح‌شده وجود داشت.
- ۲۲ عنوان local، هر دو گرهٔ تکراری خود را با جست‌وجوی واقعی FTS پیدا کردند.
- دو مورد مرزی نیز با عبارت اختصاصی از گرهٔ local_knowledge جدا شدند.
- هش فایل Sandbox قبل و بعد آزمون یکسان بود.
- پایگاه اصلی تغییر نکرده است.

این نتیجه فقط اصلاح FTS در Sandbox را تأیید می‌کند. منشأ دقیق اجرای دوبارهٔ ۲۲ مقاله همچنان NOT VERIFIED است؛ انتقال اصلاح به DB اصلی هنوز انجام نشده است.

### 1.4 وضعیت گزارش‌دهی اولیه

شاخهٔ مستقل گزارش‌دهی دارای prototype شامل journal، CLI، schema، bridge و تست است. اما هنوز به مسیرهای زنده متصل نیست.

ممیزی adversarial نشان داد:

- CLI برای ثبت eventهای approval از JSON باید بسته باشد؛ این hardening روی شاخه اعمال شده است.
- actor با kind=human در API پایتون هنوز هویت احراز‌شده نیست؛ این فقط یک ادعاست.
- verify کامل، تغییر رکورد میانی را تشخیص می‌دهد؛ ولی append fast path فقط رکورد انتهایی را بررسی می‌کند. بنابراین append پس از دست‌کاری رکورد میانی هنوز ممکن است.
- hash chain به‌تنهایی هویت نویسنده یا truncation به یک prefix معتبر را اثبات/تشخیص نمی‌دهد.
- فایل journal چرخش، retention، export/import و تجمیع چندمیزبانه ندارد.
- آزمون و benchmark کانتینر معادل پذیرش روی دستگاه مالک یا سیستم زیر ۱ GiB نیست.
- CI شاخهٔ جدید هنوز تأیید نشده است.

گزارش شواهد این محدودیت‌ها را صریحاً ثبت می‌کند. هیچ ادعای production-ready مجاز نیست.

## 2. دفتر ثبت پروژه‌ها و شاخه‌ها

این دفتر یک نقشهٔ اولیه بر پایهٔ اسناد مخزن و اطلاعات کاری شناخته‌شده است. وضعیت runtime هر مورد تا زمان ممیزی همان محیط، VERIFIED نیست.

| حوزه / پروژه | دارایی یا نقطهٔ شروع شناخته‌شده | هدف پایان پروژه | وضعیت فعلی |
|---|---|---|---|
| SIMORGH Core | main.py، FastAPI، core/chat.py، Orchestrator | اجرای پایدار آفلاین، database-first، مسیر API قابل ممیزی | بخشی مستند؛ checkout محلی dirty |
| Governance و Agent Fabric | core/orchestration/contracts.py و runtime.py، Governance | یک Human Gate واقعی و یک مرز واحد برای همهٔ عامل‌ها | قرارداد موجود؛ پوشش همهٔ adapterها تأیید نشده |
| Activity Reporting | core/observability prototype | گزارش مشترک با coverage inventory، export و viewer | prototype جدا؛ بدون اتصال زنده |
| Memory و Provenance | core/memory.py، memory_journal.py، provenance DB | حافظهٔ قابل مشاهده، ویرایش، حذف، غیرفعال‌سازی و export تحت کنترل کاربر | چند API و DB؛ یکپارچگی کامل تأیید نشده |
| Knowledge Ingestion | importers و پایگاه‌های موضوعی | قرارداد مشترک source_id، document_id، content_hash، revision و evidence | مسیرها پراکنده؛ ممیزی لازم |
| قرآن | core/quran_search.py و quran.db | بازیابی دقیق آفلاین با ارجاع سوره/آیه و provenance | منبع و DB محلی شناخته‌شده؛ runtime فعلی نیازمند آزمون |
| شعر و ادبیات | core/poetry_search.py، بانک شعر محلی | نگاشت شاعر/اثر/بیت/نسخه و حفظ منبع | دادهٔ محلی بزرگ؛ نسخه و صحت کل مجموعه باید ممیزی شود |
| کتاب و PDF | core/book_search.py، pdf_ingestor.py | ingestion قابل تکرار، page/section provenance و rights ledger | کد موجود؛ end-to-end نیازمند آزمون |
| Browser Research | Blood Browser، Gateway و Browser Agent موجود | ثبت query، URL، زمان، استخراج، hash و citation؛ بدون ساخت مرورگر موازی | سرویس‌های محلی قبلاً مشاهده شده‌اند؛ سلامت امروز نیازمند probe محلی |
| Local Models | model_manager.py، local_backend.py، llama-server | یک backend اصلی و model slot با RAM gate، hash و lifecycle events | طراحی موجود؛ وضعیت هر مدل و process باید زنده بررسی شود |
| Speech Studio | SIMORGH_SPEECH_STUDIO، ASR/TTS و transcript assets | pipeline واحد CPU-first برای audio provenance، transcript و timestamp | پروژهٔ جدا؛ اتصال و benchmark کامل تأیید نشده |
| CityWorld / Yazd | Godot sandbox، OSM/SUMO traffic import | شبیه‌ساز مستند با evidence map و جداسازی sandbox از game اصلی | sandbox و داده‌های قبلی شناخته‌شده؛ وضعیت فعلی محلی نیازمند inventory |
| Automotive / Paykan | Blender workspace و parts registry | دادهٔ قطعات، هندسه، منبع، نسخه و آزمون ساخت | prototype/registry قبلی؛ بازبینی مستقل هندسه لازم |
| Mother / Autonomous Core | workspace مستقل و AI work contract | عامل ناظر محدود، قابل ممیزی، بدون authority bypass | پروژهٔ جدا از repo اصلی؛ هر تغییر نیازمند ممیزی محیط خودش |
| Distribution / Runtime | AppImage x86_64، install.sh، systemd user service | نصب/بازیابی امن، paths پایدار، release verification | گزارش عملیاتی 2026-09 موجود؛ وضعیت 2027 نیازمند پذیرش مجدد |
| Factory / Web / Terminal Gateway | untracked local files listed above | تعیین اینکه هر کدام یک قابلیت موجود را تکمیل می‌کند یا دامنهٔ جداست | UNKNOWN تا بررسی محتوا و ارجاع‌ها |

### 2.1 اصل جداسازی پروژه‌ها

یک مدل گزارش و یک قرارداد داده به معنی ادغام تمام مخازن، پایگاه‌ها یا فرایندها نیست.

- CityWorld، Speech Studio و Mother باید مرز استقرار و مالکیت خود را حفظ کنند.
- یک Gateway گزارش‌دهی می‌تواند گزارش چند پروژه را در یک view نشان دهد، بدون آنکه داده‌های آن‌ها را به یک DB canonical منتقل کند.
- هر پروژه باید project_id، source_id و محیط اجرایی خودش را داشته باشد.
- هیچ پروژه‌ای تنها با نام یک پوشه یا یک import، جزئی از SIMORGH اعلام نمی‌شود؛ رابطه باید با وابستگی و شواهد ثابت شود.

## 3. ساختار مرجع هدف

```text
HUMAN / PROJECT CHARTER
          |
          v
GOVERNANCE + HUMAN GATE
          |
          v
EXISTING ORCHESTRATION / RUN LIFECYCLE
          |
          +-------------------------------+
          |                               |
          v                               v
AGENT / SERVICE ADAPTERS             TOOL / EXECUTION ADAPTERS
Hama, Qwen, Gemma, workers           Browser, terminal, importers
          |                               |
          +---------------+---------------+
                          |
                          v
              COMMON EVENT CONTRACT
                          |
             +------------+------------+
             |                         |
             v                         v
       ACTIVITY JOURNAL           EVIDENCE REFERENCES
             |                         |
             +------------+------------+
                          |
                          v
               READ-ONLY REPORT VIEW
                          |
                          v
          HUMAN REVIEW / APPROVAL DECISION

DOMAIN STORES remain separate:
Quran | Poetry | Books | PDF | Memory | Web | Audio | CityWorld
          |
          +--> common provenance and ingestion contract
```

قواعد:

1. Governance تصمیم می‌گیرد؛ journal فقط ثبت می‌کند.
2. Orchestrator چرخه را مدیریت می‌کند؛ Reporting آن را مشاهده می‌کند.
3. Agentها فقط capabilityهای ثبت‌شده را دارند.
4. هر عمل باید action_id و run_id داشته باشد؛ هر زنجیرهٔ چندمرحله‌ای trace_id داشته باشد.
5. Evidence reference باید به فایل/صفحه/بازه/URL و hash قابل بازبینی اشاره کند.
6. خروجی تولیدشدهٔ مدل با واقعیت بازیابی‌شده یکی نمی‌شود.
7. فقدان event به معنی عدم وقوع فعالیت نیست؛ coverage هر adapter جدا گزارش می‌شود.

## 4. قرارداد مشترک رویداد

پیشنهاد: یک زیرمجموعهٔ سبک و مستقل از SDK از مدل دادهٔ OpenTelemetry اقتباس شود، نه اینکه OpenTelemetry Collector یا یک سرویس سنگین الزام شود.

فیلدهای پایه:

- schema_version، event_id، timestamp_utc و observed_timestamp_utc
- actor_id، actor_kind، provider، provider_version و component
- project_id، host_instance_id و source_id
- event_name/event_type، severity، action_id و status
- run_id، trace_id، span_id، parent_span_id
- risk، approval_state و approval_evidence_ref
- target_ref، evidence_refs، content_hash و document_id
- resource metadata محدود و privacy classification
- previous_hash و event_hash برای تشخیص دست‌کاری

برای عبور بین سرویس‌ها از trace context استاندارد W3C (traceparent/tracestate) استفاده شود. شناسهٔ trace نباید حاوی نام کاربر، مسیر خصوصی یا دادهٔ محرمانه باشد.

منابع فنی:
- OpenTelemetry Logs Data Model: https://opentelemetry.io/docs/specs/otel/logs/data-model/
- OpenTelemetry Traces Data Model: https://opentelemetry.io/docs/specs/otel/trace/data-model/
- W3C Trace Context: https://www.w3.org/TR/trace-context/

## 5. مدل داده و ingestion مشترک

هر سند دانشی، مستقل از حوزه، باید بتواند این هویت‌ها را داشته باشد:

- project_id: پروژهٔ مالک داده
- source_id: منبع/adapter
- document_id: سند منطقی پایدار
- revision_id: نسخهٔ سند
- content_hash: hash محتوای canonical
- provenance: URL، فایل، publisher، author، commit/ref، زمان دریافت
- rights_status: وضعیت مجوز/حق استفاده
- verification_status: KNOWN / INFERRED / NOT_VERIFIED / CONFLICT
- parent_document_id یا derived_from: رابطه با منبع اصلی
- segment_id: صفحه، پاراگراف، بیت، chunk یا بازهٔ زمانی
- ingest_run_id: اجرای واردسازی
- fts_row_id / vector_id: شناسهٔ index، نه هویت سند

FTS یا vector index باید از شناسهٔ واقعی سند/segment اتصال بگیرد؛ lookup با title/name ممنوع است. عنوان یکتا فرض نمی‌شود.

تکرار محتوا با حذف خودکار حل نمی‌شود:
- same content_hash + same source + same revision: candidate duplicate
- same title + different source: دو سند مستقل
- same source + different content_hash: revision یا conflict
- تصمیم ادغام باید evidence و human gate داشته باشد.

بانک‌های قرآن، شعر، کتاب و صوت می‌توانند DB مستقل بمانند؛ قرارداد provenance و search result بین آن‌ها مشترک می‌شود.

## 6. مدل گزارش واحد و سازگاری

گزارش‌خوان باید دست‌کم این نماها را ارائه کند:

1. Timeline کل عملیات
2. یک Run و تمام فرزندان آن
3. فعالیت یک عامل یا provider
4. وضعیت درخواست‌ها و tool calls
5. تأییدها، ردها، تغییرات و rollbackها
6. شواهد و فایل‌های حاصل
7. خطاها و زمان بازیابی
8. مصرف منابع و محدودیت‌های اعمال‌شده
9. source coverage و adapterهای غایب
10. تغییرات canonical در برابر تغییرات Sandbox

سطح‌های گزارش:

- L0: health، خطا، شروع/پایان کار و coverage؛ metadata حداقلی
- L1: action/run/evidence و وضعیت gate
- L2: جزئیات منابع و artifact hashes
- L3: مشاهدهٔ متن یا payload فقط با مجوز جداگانه و consent؛ پیش‌فرض خاموش

هیچ‌گاه raw prompt، transcript خصوصی، رمز، cookie، token یا command output کامل به‌صورت پیش‌فرض ثبت نمی‌شود.

## 7. معماری کم‌منبع و قدیمی

هدف طراحی: CPU-first، بدون GPU، بدون مدل اجباری، بدون cloud، بدون daemon سنگین، بدون polling دائمی.

مشخصات مطلوب:

- standard-library core؛ dependencyهای اختیاری در adapterها
- no resident LLM, no vector DB, no collector daemon in minimum profile
- lazy imports و bounded event size
- نوشتن append-only با batch محدود و sync برای رویدادهای حیاتی
- log segment/rotation و retention کنترل‌شده
- خواندن streaming و گزارش‌های paginated
- یک writer path per host با قفل/transaction مناسب
- export/import قابل تکرار با event_id و idempotency
- افت سطح قابلیت در کمبود RAM، نه crash کل Core
- عدم جمع‌آوری metrics سنگین یا scan کل دیسک به‌صورت دائمی

پروفایل پذیرش باید جداگانه آزموده شود:

| پروفایل | سخت‌افزار هدف | آزمون اجباری |
|---|---|---|
| Legacy minimum | 512 MiB RAM، CPU قدیمی، بدون GPU | ثبت، verify، CLI، عدم OOM |
| Low-end | 1 GiB RAM | چند عامل، rotation و report |
| User baseline | i5-4460، حدود 7.7 GiB RAM، GT 730 | همزمانی مرورگر/مدل/گزارش، memory gate |
| Modern | چند هسته/رم بیشتر | چندسرویس، export و نمای تجمیعی |

هیچ پروفایلی تا اجرای روی سخت‌افزار واقعی VERIFIED نمی‌شود. محدودیت مجازی RAM جای آزمون RAM فیزیکی را نمی‌گیرد.

## 8. برنامهٔ اجرا و دروازه‌های پذیرش

### P0 — حفاظت و تثبیت وضعیت محلی

خروجی:
- snapshot از وضعیت Git و فهرست untracked با اندازه/hash
- شناسایی owner و هدف هر فایل جدید، بدون اجرا
- اجرای read-only session-start check
- مقایسهٔ HEAD، origin/main و work branch
- نقشهٔ Worktree و branchها

Gate:
- هیچ فایل محلی overwrite یا حذف نشده باشد.
- هر فایل untracked طبقه‌بندی شده باشد: project/component/test/data/archive/unknown.

### P1 — ممیزی پایان پروژه‌ها

خروجی برای هر پروژه:
- هدف و محدوده
- خروجی نهایی مورد انتظار
- دارایی‌های source/runtime/data
- وابستگی‌ها و مالکیت
- شواهد فعلی
- تست‌ها و benchmarkها
- موارد ناقص/متعارض
- نصب/بازیابی و rollback
- rights/security/privacy
- وضعیت VERIFIED/CLAIMED/NOT VERIFIED/NOT AVAILABLE/CONFLICT

Gate:
- هیچ پروژه‌ای فقط به دلیل وجود پوشه یا README، complete اعلام نشود.

### P2 — تثبیت قراردادها

- event schema و compatibility/version rules
- identity و capability registry
- trace context
- evidence references و artifact hash
- privacy classes و redaction tests
- source coverage registry
- retention/rotation/export format
- actor identity assurance و separation of reported approval from actual Governance decision

Gate:
- schema fixtures، backward/forward compatibility tests، fuzz/adversarial tests.

### P3 — سخت‌سازی Activity Journal

موارد لازم پیش از production:
- bounded segments یا checkpoint strategy برای جلوگیری از O(n²)
- تشخیص corruption/truncation با checkpoint خارجی یا manifest قابل امضا
- writer identity و trust boundary
- permission tests و symlink/TOCTOU tests
- bounded storage و rotation/retention
- crash/recovery و concurrent writer stress tests
- CLI approval restrictions
- testها روی Python versions هدف و CI

Gate:
- تست adversarial مستقل و CI green؛ نه صرفاً smoke test.

### P4 — اتصال یک‌به‌یک به اجزای زنده

ترتیب پیشنهادی:
1. Governance/Human Gate result observer
2. existing RunCoordinator lifecycle
3. main.py و logger فعلی
4. AgentManager و persona adapters
5. local model/backend lifecycle
6. knowledge importers
7. browser/gateway research
8. Speech Studio
9. terminal/tool gateways
10. CityWorld و پروژه‌های خواهر

هر adapter باید source_id، owner، status، event coverage و failure behavior داشته باشد. هیچ agentای مجاز نیست با ثبت event، مجوز خود را بالا ببرد.

Gate:
- هر adapter دارای regression tests و evidence sample باشد.
- برای قابلیت جدید دانشی، حداقل benchmark مستقل ۵۰ نمونه و EVIDENCE.md طبق BUILD_PRINCIPLES.

### P5 — گزارش‌خوان مشترک

- اول CLI read-only
- سپس API محلی با pagination و فیلتر
- سپس داشبورد فقط‌خواندنی
- کاربر بتواند export، حذف، غیرفعال‌سازی و سطح privacy گزارش‌های خودش را کنترل کند.

Gate:
- داشبورد نتایج ناقص را با نشان coverage روشن می‌کند.
- هیچ event از گزارش به‌عنوان fact یا approval بدون evidence پذیرفته نمی‌شود.

### P6 — پذیرش منابع و سازگاری

- baseline CPU/RAM/disk قبل و بعد
- 512 MiB/1 GiB/سیستم واقعی مالک
- Python runtimeهای پشتیبانی‌شده
- فایل journal بزرگ، crash وسط append و restart
- آفلاین کامل
- صفر GPU dependency
- graceful disable و recovery

Gate:
- report رسمی EVIDENCE با محیط، commands، logs، hashes و limitations.

### P7 — مهاجرت FTS و دانش

این مرحله مستقل از گزارش‌دهی است:
- fresh source hash و consistent backup
- stop writers و ثبت lock state
- migration روی backup copy
- exact expected rowid mapping
- SQLite integrity، FTS query suite، application search suite
- atomic replacement و rollback path
- post-migration verification

تا عبور تمام gateها DB اصلی تغییر نمی‌کند.

## 9. معیار پایان هر پروژه

یک پروژه فقط وقتی COMPLETE می‌شود که همهٔ موارد مربوط به آن حاضر باشند:

- محدوده و پایان‌نامهٔ فنی روشن
- کد/داده/بستهٔ نهایی با نسخه و hash
- تست regression و integration
- benchmark مستقل و شواهد محیط اجرا
- مستند نصب، کاربری و عیب‌یابی
- backup/restore/rollback
- امنیت و حریم خصوصی
- provenance و rights
- resource profile و supported platforms
- وضعیت CI/release
- coverage gaps و known limitations
- مالک نگهداری و روش توقف/حذف امن

اگر یکی از معیارهای بحرانی موجود نباشد، پایان پروژه PARTIAL یا EXPERIMENTAL است، نه COMPLETE.

## 10. تصمیم‌های ممنوع تا عبور از gateها

- checkout/merge/reset/clean روی worktree dirty
- حذف فایل‌های untracked یا ناشناخته
- تغییر DB اصلی برای رفع FTS بدون backup/migration gate
- ساخت orchestrator، scheduler، model arena یا agent موازی
- نصب مانیتور ریشه‌ای یا telemetry پنهان
- ادغام تمام پایگاه‌های دانش فقط برای ساده‌سازی
- تبدیل log/report به حافظهٔ دائمی کاربر بدون consent
- اعلام Hama/Qwen/Gemma integration قبل از مشاهدهٔ رویداد واقعی از پردازش مربوط
- اعلام «تمام فعالیت سیستم ثبت می‌شود» بدون coverage proof

## 11. قدم بعدی فوری

ابتدا P0 را روی checkout فعلی انجام بده. گزارش دستورات باید فقط مسیر، نوع فایل، اندازه، hash، Git status و خلاصهٔ diff را بدهد؛ محتوای private یا commandهای خام را چاپ نکند.

بعد از طبقه‌بندی فایل‌های محلی و بررسی دقیق شاخهٔ گزارش‌دهی، P1 برای پایان پروژه‌ها اجرا می‌شود. تا آن زمان هیچ branch switch، merge، clean، delete یا DB migration انجام نمی‌شود.
