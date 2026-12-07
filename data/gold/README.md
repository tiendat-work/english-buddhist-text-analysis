# Gold segmentation samples

Format for `*.gold.txt` files here: **one sentence per line, words separated by a
single space**. Used by `src/preprocess/segmenter.py::evaluate` to measure
word-boundary F1 against the Phase-1 >95% target.

Example line (illustrative, not authoritative segmentation):

```
如是 我 聞 一時 佛 在 舍衛國
```

TODO(P1): hand-segment a representative sample (a few hundred sentences across
translators) to make the >95% accuracy claim measurable.
