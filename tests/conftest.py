from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

SAMPLE_TEI = """<?xml version="1.0" encoding="UTF-8"?>
<TEI xmlns="http://www.tei-c.org/ns/1.0">
  <teiHeader>
    <fileDesc>
      <titleStmt>
        <title>測試經</title>
        <author role="translator">竺法護</author>
      </titleStmt>
      <sourceDesc><bibl><idno type="T">T0005</idno></bibl></sourceDesc>
    </fileDesc>
  </teiHeader>
  <text><body>
    <p><lb n="0001a01"/>如是我聞<note>modern editor note</note>一時<app><lem>佛</lem><rdg>世尊</rdg></app>在。</p>
    <p><lb n="0001a02"/>大眾<g ref="#CB00001"/>圍繞而說法也。</p>
  </body></text>
</TEI>
"""


@pytest.fixture
def sample_tei() -> str:
    return SAMPLE_TEI


@pytest.fixture
def synthetic_corpus() -> dict[str, str]:
    return {
        "T0001_A": "之乎者也之乎者也如來說法之乎者也菩薩之乎者也" * 3,
        "T0002_A": "之乎者也之乎者也世尊之乎者也之乎者也比丘之乎者也" * 3,
        "T0003_B": "而以於其而以於其如來說法而以於其菩薩而以於其" * 3,
        "T0004_B": "而以於其而以於其世尊而以於其而以於其比丘而以於其" * 3,
    }
