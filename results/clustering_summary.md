# Full-corpus clustering — STYLE features (MFW + function words)

- Documents: **22** · PC1+PC2 variance: **26.2%** (PC1 14.5%, PC2 11.7%)
- Translator-recovery ARI (all 10 translators, k=clusters): **0.292**
- ARI restricted to translators with ≥2 texts: **0.339** (singletons excluded — they cannot form a cluster)
- MFW and function words are less topic-dependent than raw n-grams, but shared sutra content can still affect their frequencies.

## Cross-checks against the two disputed texts

- `T0006_失譯` (anonymous 般泥洹經 → Phase-4 attribution) nearest: `T0005_白法祖` Δ=0.677, `T0474_支謙` Δ=0.792, `T0186_竺法護` Δ=0.793
- `T0007_法顯` (Radich's re-ascription target) nearest: `T0189_求那跋陀羅` Δ=0.651, `T0262_鳩摩羅什` Δ=0.786, `T0006_失譯` Δ=0.871

T0006 is nearest T0005 (labelled 白法祖), and T0007 is near a text labelled 求那跋陀羅. This clustering reuses the same documents and overlapping features as the dedicated analyses; it is a descriptive consistency check, not independent confirmation of either translator. For T0006, T0005 is the sole 白法祖 sample and a parallel translation of the same sutra, so shared content remains a confound.
