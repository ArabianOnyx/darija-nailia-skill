<div dir="rtl">

# سجل التغييرات | CHANGELOG

يتتبع هذا الملف التغييرات الجوهرية في بنية ووثائق مشروع **الدارجة النائلية | Darija Nailia**.

---

## [0.1.3] — 2026-12-19 (تحسينات نهائية مضبوطة لعقد البيانات والتحقق)

### مراجعة المدونة البحثية

- مقابلة المدونة بالطبعة الأكاديمية لعام 2022 وإضافة إحالات الصفحات والحواشي، مع إبقاء النطاق اللهجي غير محدد.
- تصحيح المعاني والتصنيفات وحذف نص غير مضبوط وإضافة ثلاثة ألفاظ مشروحة في المقدمة. التفاصيل في [التقرير](report_arabic.md).

### تغييرات وتحسينات

- تصحيح إحالة طبعة 2022 وتواريخ الجمع غير المثبتة، وإعادة تصنيف النصوص الموروثة وإصلاح معرفات أدوات الاختبار. تفاصيل حدود المراجعة في `report_arabic.md`.

- ترقية `schema_version` إلى `"0.1.3"` في ملفات `data/*.json` الستة وملفَّي `tests/*.json` مواكبةً لتعديلات عقد البيانات التالية.
- إضافة قيدَي `maxItems: 3` و`uniqueItems: true` على `allowed_verification_statuses` في جميع المخططات الستة، وعلى `allowed_dialect_scopes` في المخططات اللغوية الخمسة.
- إضافة الحقل الاختياري `publication_consent_recorded` (`boolean | null`) داخل `source` في المخططات الستة للتمييز الصريح بين موافقة التسجيل (`consent_recorded`) وموافقة النشر، مع توثيقه في `data/README.md` و`CONTRIBUTING.md` و`SKILL.md` و`references/research-sources-and-evidence-policy.md`.
- توحيد عبارة «حالة التحقق» بدلاً من «درجة التحقق» في وصف المخططات الخمسة النشطة (دون المساس بالأوصاف التاريخية للإصدارات السابقة).
- تعزيز `tools/validate_data.py` بالتحقق من صحة التواريخ التقويمية (`last_updated`، `date_recorded`، `collection_date`)، ودعم `maxItems` و`uniqueItems`، ورصد تكرار `source_id`، واشتراط `source.reference` غير فارغ للمساهمة المجتمعية (`community_submission`) عند تصنيفها `موثقة`، وفحص اختياري لقوالب YAML عند توفر `PyYAML` دون إضافة أي تبعية إلزامية.
- إضافة 10 اختبارات وحدة اصطناعية جديدة في `tests/test_data_validation.py` (المجموع: 25 اختباراً) تغطي جميع الحالات المستهدفة دون أي بيانات لغوية مختلقة.
- تحسين `.github/ISSUE_TEMPLATE/new-word.yml` بإضافة قائمة منظمة لـ `source.type` (الفئات السبع) وحقل اختياري مستقل للنطق ومواءمة الصياغة مع `dialect-variation.yml`.

---

## [0.1.2] — 2026-12-19 (سياسة المصادر البحثية والأدلة)

### إضافات وتحسينات

- إضافة [`references/research-sources-and-evidence-policy.md`](references/research-sources-and-evidence-policy.md) لتوثيق أولوية المصادر، البحث الأكاديمي، فئات المصادر السبع، متطلبات الدليل، أخلاقيات المقابلات، وقالب التقرير البحثي المسبق للمراجعة البشرية.
- مواءمة كائن `source` في مخططات `schemas/*.schema.json` الستة مع فئات المصادر السبع وحقول التتبع (`source_id`، `collection_date`، `region_or_community`، `context_of_use`، `consent_recorded`، `uncertainty_notes`).
- تحديث `tools/validate_data.py` للتحقق من `source.type` ومنع ترقية أي مدخل ذي مصدر `unverified_online_claim` إلى `موثقة` أو `مؤكدة محلياً`، مع إضافة اختبارَي وحدة جديدَين في `tests/test_data_validation.py`.
- ربط السياسة في `README.md` و`SKILL.md` و`CONTRIBUTING.md` و`references/documentation-methodology.md` و`data/README.md`.

---

## [0.1.1] — 2026-12-19 (تحسين الجودة والاتساق البنيوي)

### تغييرات وتحسينات

- إعادة تسمية ملف الاختبارات إلى `tests/test_data_validation.py` وتوحيد أمر التشغيل عبر `python -m unittest discover -s tests -p "test_*.py" -v` وإتاحة التشغيل المباشر `python tests/test_data_validation.py -v`.
- فصل نموذج التحقق إلى حقلين مستقلين: `verification_status` (`موثقة`، `مؤكدة محلياً`، `غير مؤكدة`) و`dialect_scope` (`نائلية موثقة`، `مشتركة مع لهجات أخرى`، `غير محددة`).
- إزالة حقول التوافق القديمة الغامضة (`is_shared_with_other_dialects` و`shared_dialect_notes`) من المخططات اللغوية الخمسة واعتماد `dialect_scope` كحقل إلزامي بقيمة صريحة `"غير محددة"` عند غياب الدليل.
- تحديث `tools/validate_data.py` ليوضح أنه منفذ فحوص بنيوية خفيفة وليس محرك JSON Schema Draft 2020-12 كاملاً، مع إبراز معرّف المدخل `id` في رسائل الخطأ.
- تحديث `README.md` و`SKILL.md` و`CONTRIBUTING.md` والمراجع وقوالب GitHub لتعكس النموذج الجديد وأمر الاختبار المحدث.
- إضافة اختبارات وحدة جديدة تتحقق من رفض القيمة `مشتركة مع لهجات أخرى` داخل `verification_status`، ورفض `dialect_scope` المفقود أو غير الصالح، وتناسق الترويسة `allowed_dialect_scopes`.

---

## [0.1.0] — 2026-12-19 (مرحلة التأسيس — قيد المراجعة البشرية)

### إضافات تأسيسية

- إعادة بناء `README.md` بصيغة عربية احترافية متكاملة مع الحفاظ على رؤية المشروع وشعاره ومضمونه الأساسي.
- إضافة `SKILL.md` لتوجيه المساعدات الذكية والباحثين ومنع اختلاق المفردات أو الخلط مع الدارجة الجزائرية العامة.
- إضافة ملفات الحوكمة والتوجيه: `CONTRIBUTING.md`، `CODE_OF_CONDUCT.md`، `SECURITY.md`، `LICENSE-STATUS.md`.
- إنشاء مجلد `references/` يضم 17 دليلاً وقالب توثيق عربياً منظماً (دون اختلاق أي محتوى لهجي).
- إنشاء مجلد `data/` يضم 6 ملفات JSON مهيكلة وفارغة عن قصد (`entries: []`) مرمَّزة بـ `UTF-8`، بالإضافة إلى `data/README.md`.
- إنشاء مجلد `schemas/` يضم مخططات JSON Schema Draft 2020-12 لملفات البيانات الستة.
- إنشاء أداة التحقق الخفيفة `tools/validate_data.py` المعتمدة على مكتبة Python القياسية فقط.
- إنشاء مجلد `tests/` يضم `README.md` و`data-validation-tests.py` وملفَي اختبار لغوي/كتابي فارغَين بانتظار البيانات الحقيقية.
- إضافة قوالب GitHub للمساهمات في `.github/ISSUE_TEMPLATE/` و`.github/PULL_REQUEST_TEMPLATE.md`.

### ملاحظات الحالة

- لم تُضَف أي مفردات أو أمثلة لغوية مختلقة إلى ملفات البيانات.
- لم يُعتمد ترخيص نهائي بعد (راجع `LICENSE-STATUS.md`).
- هذه النسخة محلية وبانتظار المراجعة البشرية قبل أي رفع أو إطلاق عام.

</div>
