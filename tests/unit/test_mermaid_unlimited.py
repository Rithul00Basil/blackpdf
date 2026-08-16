# Copyright (c) 2026 Rithul Basil and Inkpress Contributors
# SPDX-License-Identifier: Apache-2.0
"""
Unit tests for Unlimited Text Preprocessor, Fault Tolerance Engine, SvgSanitizer, and Video Config.
"""
import pytest
from inkpress.mermaid_preprocessor import MermaidTextPreprocessor
from inkpress.mermaid_fault_tolerance import MermaidFaultToleranceEngine, DiagnosticSeverity
from inkpress.svg_sanitizer import SvgSanitizer, SvgSanitizationError
from inkpress.video import VideoConfig, RESOLUTION_PRESETS
from inkpress.mermaid import extract_mermaid_blocks, extract_mermaid_title, slugify


def test_text_preprocessor_word_wrapping():
    long_label = "This is an extremely long paragraph intended to test the unlimited text auto wrapping capability of inkpress without truncating"
    wrapped = MermaidTextPreprocessor.wrap_text_lines(long_label, max_chars=30)
    assert "<br/>" in wrapped
    for line in wrapped.split("<br/>"):
        assert len(line) <= 45  # Single words might be slightly longer if unbroken


def test_text_preprocessor_node_replacement():
    code = """flowchart TD
  Node1[This is an extremely long description that would normally overflow the diagram node bounding box without wrapping] --> Node2(Another very lengthy node title that needs automated word boundary breaking)
"""
    processed = MermaidTextPreprocessor.process(code, max_line_chars=30)
    assert '<br/>' in processed
    assert 'Node1["' in processed or 'Node1[' in processed


def test_fault_tolerance_single_dash_arrow():
    engine = MermaidFaultToleranceEngine()
    bad_code = """flowchart TD
  A -> B
  B -> C
"""
    res = engine.repair(bad_code)
    assert "-->" in res.repaired_code
    assert any(d.rule_id == "ARROW_SINGLE_DASH_CONVERTED" for d in res.diagnostics)


def test_fault_tolerance_class_generics():
    engine = MermaidFaultToleranceEngine()
    code = """classDiagram
  class Repository {
    +List<User> users
    +Map<String, Object> data
  }
"""
    res = engine.repair(code)
    assert "~User~" in res.repaired_code
    assert "~String, Object~" in res.repaired_code


def test_fault_tolerance_unclosed_subgraphs():
    engine = MermaidFaultToleranceEngine()
    code = """flowchart TD
  subgraph Cluster1
    A --> B
  subgraph Cluster2
    C --> D
"""
    res = engine.repair(code)
    assert res.repaired_code.strip().endswith("end")
    assert any(d.rule_id == "SUBGRAPH_BLOCK_BALANCED" for d in res.diagnostics)


def test_svg_sanitizer_cleans_xss():
    dirty_svg = """<svg xmlns="http://www.w3.org/2000/svg">
  <script>alert('xss');</script>
  <rect width="100" height="100" fill="red" onclick="alert(1)"/>
  <a href="javascript:alert(1)"><text>Click</text></a>
</svg>"""
    cleaned = SvgSanitizer.sanitize(dirty_svg)
    assert "<script" not in cleaned
    assert "onclick" not in cleaned
    assert "javascript:" not in cleaned
    assert "<rect" in cleaned


def test_video_config_resolutions():
    cfg_4k = VideoConfig(diagram="graph TD; A-->B", aspect="16:9", quality="4k")
    assert cfg_4k.resolution == (3840, 2160)

    cfg_mobile = VideoConfig(diagram="graph TD; A-->B", aspect="9:16", quality="1080p")
    assert cfg_mobile.resolution == (1080, 1920)

    cfg_square = VideoConfig(diagram="graph TD; A-->B", aspect="1:1", quality="1080p")
    assert cfg_square.resolution == (1080, 1080)


def test_extract_mermaid_blocks_from_markdown():
    md = """# Architecture Overview
Here is the main diagram:
```mermaid
flowchart TD
  Client --> Server
```
And here is another:
```mermaid
sequenceDiagram
  Alice->>Bob: Ping
```
"""
    diagrams = extract_mermaid_blocks(md)
    assert len(diagrams) == 2
    assert "Client --> Server" in diagrams[0].source
    assert "Alice->>Bob: Ping" in diagrams[1].source
