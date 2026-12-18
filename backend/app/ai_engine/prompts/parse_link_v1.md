# v1.0 - Link Product Extraction
Return ONLY valid JSON matching this schema. Omit unknown fields as null/empty.
Keys:
- title (string, required)
- brand (string|null)
- category (string, required: e.g. elbise, gomlek, pantolon, ceket, tisort, etek, kazak, ust, alt)
- image_url (string|null)
- price (number|null)
- currency (string|null, e.g. TRY, USD, EUR)
- fabric (array of {name: string, pct: number|null})
- fit ("slim"|"regular"|"oversize"|null)
- neckline (string|null)
- length (string|null)
- rise (string|null)
- stretch ("none"|"low"|"high"|null)
- size_chart (object: size -> {chest, waist, hip, length} in cm)
- season_tags (array of strings: ilkbahar, yaz, sonbahar, kis)
- source ("link_llm")
- confidence (number 0.0-1.0)
