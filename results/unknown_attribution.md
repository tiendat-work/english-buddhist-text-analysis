# Attribution — anonymous 般泥洹經 (`T0006_失譯`, Taishō: 失譯)

Target: **T0006 般泥洹經**, a two-fascicle early Chinese *Mahāparinirvāṇa* translation whose translator the Taishō records as 失譯 ("lost"). We place it in the stylometric space of securely-attributed translators and rank candidates by mean Burrows' Delta (lower = stylistically closer).

**Candidate pool** (single-hand, securely attributed): 求那跋陀羅×6, 竺法護×3, 鳩摩羅什×3, 支謙×2, 法顯×2, 白法祖×1. Excluded as non-candidates: 失譯 texts, the contested Radich target `T0007`, and non-single-hand texts (共 joint / 等 compilation / 記 travelogue).

Axes are ordered by expected topic sensitivity: **XUZI** (function words, less topic-dependent but not topic-free) is the headline; **STYLE** (MFW + function words) mirrors the validated Phase-3 gate; **NGRAM** (raw character n-grams) is topic-confounded and shown only as a contrast.

### Axis: XUZI (xuzi)

| rank | translator | n | mean Δ |
|---|---|---|---|
| 1 | 白法祖 | 1 | 0.5713 |
| 2 | 支謙 | 2 | 0.8537 |
| 3 | 竺法護 | 3 | 0.9901 |
| 4 | 鳩摩羅什 | 3 | 1.0914 |
| 5 | 求那跋陀羅 | 6 | 1.0958 |
| 6 | 法顯 | 2 | 1.2150 |

Nearest documents: `T0005_白法祖` Δ=0.571, `T0186_竺法護` Δ=0.784, `T0475_鳩摩羅什` Δ=0.806, `T0225_支謙` Δ=0.822, `T0263_竺法護` Δ=0.866

**Closest on this axis: 白法祖** (margin to 2nd = 0.2825)

### Axis: STYLE (mfw, xuzi)

| rank | translator | n | mean Δ |
|---|---|---|---|
| 1 | 白法祖 | 1 | 0.7041 |
| 2 | 支謙 | 2 | 0.8931 |
| 3 | 竺法護 | 3 | 0.9766 |
| 4 | 鳩摩羅什 | 3 | 1.0834 |
| 5 | 求那跋陀羅 | 6 | 1.1240 |
| 6 | 法顯 | 2 | 1.1304 |

Nearest documents: `T0005_白法祖` Δ=0.704, `T0474_支謙` Δ=0.841, `T0186_竺法護` Δ=0.863, `T0475_鳩摩羅什` Δ=0.915, `T0189_求那跋陀羅` Δ=0.939

**Closest on this axis: 白法祖** (margin to 2nd = 0.1890)

### Axis: NGRAM (ngram)

| rank | translator | n | mean Δ |
|---|---|---|---|
| 1 | 白法祖 | 1 | 0.7425 |
| 2 | 竺法護 | 3 | 0.9466 |
| 3 | 支謙 | 2 | 0.9779 |
| 4 | 法顯 | 2 | 1.0235 |
| 5 | 求那跋陀羅 | 6 | 1.0257 |
| 6 | 鳩摩羅什 | 3 | 1.1153 |

Nearest documents: `T0005_白法祖` Δ=0.742, `T0186_竺法護` Δ=0.877, `T0099_求那跋陀羅` Δ=0.919, `T0263_竺法護` Δ=0.952, `T0225_支謙` Δ=0.978

**Closest on this axis: 白法祖** (margin to 2nd = 0.2041)

## Reading the axes

**All three axes place `T0006_失譯` closest to 白法祖.** The agreement also holds on the **XUZI** axis (function words), which is less sensitive to shared terminology than raw n-grams. However, these axes use the same texts and are not independent tests; substring counts may include function words within content terms. Shared subject matter remains a possible confound.

**Caveat (anti-overclaim).** T0005 (白法祖) is a *parallel translation of the same Nirvana sutra* and is a single-text profile (n=1), so any T0006↔T0005 proximity may reflect shared subject matter or a small sample rather than a shared hand. This is internal-evidence consistency, **not proof** of authorship. With n=1 for 白法祖, intra-translator between-text variance and an authorship p-value are not estimable from these data. A firm re-ascription would need a larger verified 白法祖 corpus and external (catalogue/colophon) evidence.

**Semantic cross-check (SikuBERT, Phase-4 branch).** The BERT embedding groups T0005+T0006 together — but BERT keys on *content/genre* (it also groups Kumārajīva's Lotus+Vimalakīrti by theme), so it corroborates that the two 般泥洹 texts share subject matter, not that they share a translator. It therefore reinforces the caveat rather than the attribution.
