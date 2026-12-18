# v1.0 - Screenshot Product Extraction
Inspect the garment/product screenshot. Return ONLY valid JSON matching this schema.
Keys:
- title (string, required)
- brand (string|null)
- category (string, required: e.g. elbise, gomlek, pantolon, ceket, tisort, etek, kazak, ust, alt)
- image_url (null)
- price (number|null)
- currency (string|null, e.g. TRY)
- fabric (array of {name: string, pct: number|null})
- fit ("slim"|"regular"|"oversize"|null)
- neckline (string|null)
- length (string|null)
- rise (string|null)
- stretch ("none"|"low"|"high"|null)
- size_chart (object: size -> {chest, waist, hip, length} in cm)
- season_tags (array of strings)
- source ("screenshot_vision")
- confidence (number 0.0-1.0)
