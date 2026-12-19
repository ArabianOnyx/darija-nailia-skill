<div dir="rtl">

# بيانات الدارجة النائلية | Data

**حالة البيانات** تضم الملفات 65 مدخلاً موثقاً في حدود المصدر المنشور، منها 63 مدخلاً لغوياً وموقعان. لا توجد مقابلات محلية موثقة. النطاق اللهجي غير محدد للمداخل اللغوية. ترد الصفحة أو الحاشية في source.reference. راجع [سجل المصادر](../references/source-register.md).

---

## الملفات المتاحة ومخططاتها

| ملف البيانات | المحتوى المستهدف | بادئة المعرّف | مخطط التحقق |
| --- | --- | --- | --- |
| `vocabulary.json` | المفردات والمعاني | `voc-0001` | [`schemas/vocabulary.schema.json`](../schemas/vocabulary.schema.json) |
| `verbs.json` | الأفعال وصيغ التصريف | `vrb-0001` | [`schemas/verbs.schema.json`](../schemas/verbs.schema.json) |
| `expressions.json` | التعابير اليومية والتراثية | `exp-0001` | [`schemas/expressions.schema.json`](../schemas/expressions.schema.json) |
| `proverbs.json` | الأمثال والحِكم الشعبية | `prv-0001` | [`schemas/proverbs.schema.json`](../schemas/proverbs.schema.json) |
| `examples.json` | الأمثلة السياقية والحوارات | `exm-0001` | [`schemas/examples.schema.json`](../schemas/examples.schema.json) |
| `regions.json` | المناطق والمجتمعات الموثقة | `reg-0001` | [`schemas/regions.schema.json`](../schemas/regions.schema.json) |

---

## نموذج هيكلي توضيحي لمدخل مفردة (عناصر نائبة فقط — ليست كلمة حقيقية)

<div dir="ltr">

```json
{
  "id": "voc-0001",
  "word": "<الكلمة كما وردت من المتحدث>",
  "alternative_spellings": [],
  "pronunciation": null,
  "arabizi": null,
  "part_of_speech": null,
  "meanings": ["<المعنى الدقيق بالعربية الفصحى>"],
  "example_sentences": [],
  "region": [],
  "region_ids": [],
  "usage_context": null,
  "generation_notes": null,
  "related_terms": [],
  "dialect_scope": "غير محددة",
  "source": {
    "source_id": null,
    "type": "community_submission",
    "reference": null,
    "collection_date": null,
    "region_or_community": null,
    "context_of_use": null,
    "contributor_label": null,
    "consent_recorded": null,
    "publication_consent_recorded": null,
    "uncertainty_notes": null,
    "notes": null
  },
  "verification_status": "غير مؤكدة",
  "date_recorded": null,
  "notes": null
}
```

</div>

---

## قواعد الجودة

- الترميز الإلزامي لجميع الملفات: `UTF-8`.
- الحقول غير المعروفة تُترك `null` أو مصفوفة فارغة `[]`؛ لا تُختلق قيم لإكمال السجل.
- القيم المسموحة لحقل `verification_status` (حالة الإثبات والتحقق) فقط: `موثقة`، `مؤكدة محلياً`، `غير مؤكدة`.
- القيم المسموحة لحقل `dialect_scope` (النطاق اللهجي — في الملفات اللغوية الخمسة دون `regions.json`) فقط: `نائلية موثقة`، `مشتركة مع لهجات أخرى`، `غير محددة`.
- عند عدم معرفة النطاق اللهجي، يجب استخدام القيمة الصريحة `"غير محددة"` وعدم افتراض تصنيف أخص تلقائياً.
- يُمنع تكرار أي معرّف `id` داخل الملف نفسه أو عبر ملفات `data/*.json`.
- أي معرّف في `region_ids` أو `example_sentences[].region_id` أو `conjugations[].region_id` يجب أن يقابل مدخلاً موجوداً في `regions.json`.
- أي معرّف في `examples.json` ضمن `related_entry_ids` يجب أن يقابل مدخلاً موجوداً في أحد الملفات المرجعية.
- **إصدار عقد البيانات الحالي (`schema_version`):** `0.1.3` (حُدِّث ليعكس قيود `maxItems: 3` و`uniqueItems: true` وإضافة حقل `publication_consent_recorded` الاختياري).
- **التمييز بين الموافقتين في الشهادات الشفهية:** يشير `consent_recorded` إلى موافقة المتحدث على التسجيل أو الجمع، بينما يشير `publication_consent_recorded` إلى موافقته على نشر تسجيلٍ أو معلومات تعريفية؛ وعدم توفر موافقة النشر لا يُبطل الشهادة بحد ذاتها لكنه يمنع نشر التسجيلات أو البيانات المعرِّفة.
- **المساهمات المجتمعية (`community_submission`):** لا تُعد المساهمة المجتمعية وحدها دليلاً مستقلاً موثقاً، ويشترط وجود مرجع دليل غير فارغ (`source.reference`) قبل تصنيفها بـ `verification_status: "موثقة"`.
- **الاستثناءات الجغرافية والمرجعية:** لا يُطبَّق `dialect_scope` على `regions.json`، ولا يتضمن `proverbs.schema.json` حقل `example_sentences` (يعتمد `cultural_context` و`usage_context`).
- تمثل ملفات `schemas/*.schema.json` **عقد البيانات**؛ بينما تنفذ أداة `tools/validate_data.py` فحوصاً بنيوية خفيفة خاصة بالمشروع ولا تدعي التوافق الكامل مع كامل مواصفة JSON Schema Draft 2020-12.

---

## التحقق المحلي

<div dir="ltr">

```bash
python tools/validate_data.py
```

</div>

</div>
