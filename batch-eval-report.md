# Indic transliteration batch test

Tested 20 local images via the website proxy using the mock OCR service.

| # | Image | Operation | Expected | Recognized | English transliteration | Score | Verdict |
|---:|---|---|---|---|---|---:|---|
| 1 | Malayalam word 1 | normal | അകവൂർ | അകവൂർ | അകവൂർ | 1.00 | exact |
| 2 | Malayalam word 1 invert | invert | അകവൂർ | അകവൂർ | അകവൂർ | 1.00 | exact |
| 3 | Malayalam word 1 binarize | binarize | അകവൂർ | അകവൂർ | അകവൂർ | 1.00 | exact |
| 4 | Telugu word 1 | normal | అజయ్ | అజయ్ | అజయ్ | 1.00 | exact |
| 5 | Telugu word 1 invert | invert | అజయ్ | అజయ్ | అజయ్ | 1.00 | exact |
| 6 | Telugu word 1 binarize | binarize | అజయ్ | అజయ్ | అజయ్ | 1.00 | exact |
| 7 | Tamil word 1 | normal | அகரம் | அகரம் | அகரம் | 1.00 | exact |
| 8 | Tamil word 1 invert | invert | அகரம் | அகரம் | அகரம் | 1.00 | exact |
| 9 | Tamil word 1 binarize | binarize | அகரம் | அகரம் | அகரம் | 1.00 | exact |
| 10 | Punjabi word 1 | normal | ਉਸਦੇ | ਉਸਦੇ | ਉਸਦੇ | 1.00 | exact |
| 11 | Punjabi word 1 invert | invert | ਉਸਦੇ | ਉਸਦੇ | ਉਸਦੇ | 1.00 | exact |
| 12 | Punjabi word 1 binarize | binarize | ਉਸਦੇ | ਉਸਦੇ | ਉਸਦੇ | 1.00 | exact |
| 13 | Hindi word 1 | normal | अगर | अगर | अगर | 1.00 | exact |
| 14 | Hindi word 1 invert | invert | अगर | अगर | अगर | 1.00 | exact |
| 15 | Hindi word 1 binarize | binarize | अगर | अगर | अगर | 1.00 | exact |
| 16 | English word 1 | normal | bombs | bombs | bombs | 1.00 | exact |
| 17 | English word 1 invert | invert | bombs | bombs | bombs | 1.00 | exact |
| 18 | English word 1 binarize | binarize | bombs | bombs | bombs | 1.00 | exact |
| 19 | Malayalam word 1 repeat | normal | അകവൂർ | അകവൂർ | അകവൂർ | 1.00 | exact |
| 20 | Tamil word 1 repeat | normal | அகரம் | அகரம் | அகரம் | 1.00 | exact |

## Summary

- Exact: 20
- Close: 0
- Weak: 0
- Average score: 1.00