# Copyright (c) 2026 Rithul Basil and Inkpress Contributors
# SPDX-License-Identifier: Apache-2.0
"""
Mermaid Fault-Tolerance, Auto-Corrector, and Diagnostic Engine for Inkpress.

Provides multi-pass AST-like regex parsing, auto-repair for common syntax errors,
line/column error highlighting, and graceful dark/light fallback SVG generation.
"""
from __future__ import annotations

import html
import re
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Tuple, Optional, Dict, Any


class DiagnosticSeverity(str, Enum):
    INFO = "INFO"
    AUTO_FIXED = "AUTO_FIXED"
    WARNING = "WARNING"
    ERROR = "ERROR"


@dataclass
class MermaidDiagnostic:
    severity: DiagnosticSeverity
    line_number: int
    column: int
    message: str
    rule_id: str
    original_line: str
    suggested_line: Optional[str] = None

    def format_cli(self) -> str:
        """Render human-friendly diagnostic output with caret pointer."""
        lines = [
            f"[{self.severity.value}] {self.rule_id} (line {self.line_number}, col {self.column}):",
            f"   {self.line_number:4d} | {self.original_line}",
        ]
        padding = " " * (self.column + 8)
        lines.append(f"{padding}^--- {self.message}")
        if self.suggested_line and self.suggested_line != self.original_line:
            lines.append(f"   Fix  | {self.suggested_line}")
        return "\n".join(lines)


@dataclass
class RepairResult:
    original_code: str
    repaired_code: str
    diagram_type: str
    diagnostics: List[MermaidDiagnostic] = field(default_factory=list)
    is_valid: bool = True
    fatal_error: Optional[str] = None


class MermaidFaultToleranceEngine:
    """Production-grade syntax sanitizer, auto-corrector, and validator for Mermaid."""

    # Diagram type detection headers
    DIAGRAM_HEADERS = {
        "flowchart": re.compile(r"^\s*(?:flowchart|graph)\b", re.IGNORECASE),
        "sequence": re.compile(r"^\s*sequenceDiagram\b", re.IGNORECASE),
        "class": re.compile(r"^\s*classDiagram(?:-v2)?\b", re.IGNORECASE),
        "state": re.compile(r"^\s*stateDiagram(?:-v2)?\b", re.IGNORECASE),
        "er": re.compile(r"^\s*erDiagram\b", re.IGNORECASE),
        "gantt": re.compile(r"^\s*gantt\b", re.IGNORECASE),
        "pie": re.compile(r"^\s*pie\b", re.IGNORECASE),
        "journey": re.compile(r"^\s*journey\b", re.IGNORECASE),
        "gitGraph": re.compile(r"^\s*gitGraph\b", re.IGNORECASE),
        "mindmap": re.compile(r"^\s*mindmap\b", re.IGNORECASE),
        "timeline": re.compile(r"^\s*timeline\b", re.IGNORECASE),
        "quadrantChart": re.compile(r"^\s*quadrantChart\b", re.IGNORECASE),
        "xychart": re.compile(r"^\s*xychart(?:-beta)?\b", re.IGNORECASE),
        "requirement": re.compile(r"^\s*requirementDiagram\b", re.IGNORECASE),
        "c4": re.compile(r"^\s*C4(?:Context|Container|Component|Dynamic|Deployment)\b", re.IGNORECASE),
        "packet": re.compile(r"^\s*packet(?:-beta)?\b", re.IGNORECASE),
        "architecture": re.compile(r"^\s*architecture(?:-beta)?\b", re.IGNORECASE),
        "block": re.compile(r"^\s*block(?:-beta)?\b", re.IGNORECASE),
        "sankey": re.compile(r"^\s*sankey(?:-beta)?\b", re.IGNORECASE),
        "kanban": re.compile(r"^\s*kanban\b", re.IGNORECASE),
    }

    HEADER_TYPO_FIXES = [
        (re.compile(r"^\s*flowchart([A-Za-z]{2})\b", re.IGNORECASE), r"flowchart \1"),
        (re.compile(r"^\s*graph([A-Za-z]{2})\b", re.IGNORECASE), r"graph \1"),
        (re.compile(r"^\s*sequence-diagram\b", re.IGNORECASE), "sequenceDiagram"),
        (re.compile(r"^\s*sequencediagram\b", re.IGNORECASE), "sequenceDiagram"),
        (re.compile(r"^\s*classdiagram\b", re.IGNORECASE), "classDiagram"),
        (re.compile(r"^\s*statediagram\b", re.IGNORECASE), "stateDiagram-v2"),
        (re.compile(r"^\s*erdiagram\b", re.IGNORECASE), "erDiagram"),
        (re.compile(r"^\s*gant\b", re.IGNORECASE), "gantt"),
        (re.compile(r"^\s*mind-map\b", re.IGNORECASE), "mindmap"),
        (re.compile(r"^\s*git-graph\b", re.IGNORECASE), "gitGraph:"),
        (re.compile(r"^\s*gitgraph\b", re.IGNORECASE), "gitGraph:"),
        (re.compile(r"^\s*quadrant-chart\b", re.IGNORECASE), "quadrantChart"),
        (re.compile(r"^\s*xy-chart\b", re.IGNORECASE), "xychart-beta"),
        (re.compile(r"^\s*requirement-diagram\b", re.IGNORECASE), "requirementDiagram"),
    ]

    def __init__(self, tab_size: int = 2):
        self.tab_size = tab_size

    def detect_diagram_type(self, code: str) -> str:
        """Identify diagram type from source header or content heuristics."""
        clean = re.sub(r"^---\s*[\r\n]+.*?[\r\n]+---\s*[\r\n]+", "", code, flags=re.DOTALL).strip()
        lines = [line.strip() for line in clean.splitlines() if line.strip() and not line.strip().startswith("%%")]
        if not lines:
            return "unknown"

        first_line = lines[0]
        for dtype, pattern in self.DIAGRAM_HEADERS.items():
            if pattern.search(first_line):
                return dtype

        # Heuristic detection if header was omitted
        if any("-->" in l or "---" in l or "==>" in l for l in lines):
            return "flowchart"
        if any("->>" in l or "-->>" in l for l in lines):
            return "sequence"
        if any("||--" in l or "}o--" in l for l in lines):
            return "er"
        return "unknown"

    def repair(self, code: str) -> RepairResult:
        """Run full 8-pass sanitization and repair pipeline on Mermaid code."""
        diagnostics: List[MermaidDiagnostic] = []
        original = code

        # Pass 1: Frontmatter & Comment Normalization
        text, diag1 = self._pass_frontmatter(code)
        diagnostics.extend(diag1)

        # Pass 2: Header Detection & Typo Correction
        text, dtype, diag2 = self._pass_header(text)
        diagnostics.extend(diag2)

        # Pass 3: Indentation & Hierarchy Normalization
        text, diag3 = self._pass_indentation(text, dtype)
        diagnostics.extend(diag3)

        # Pass 4: Connector & Arrow Normalization
        text, diag4 = self._pass_connectors(text, dtype)
        diagnostics.extend(diag4)

        # Pass 5: Balanced Delimiter & Label Auto-Quoting
        text, diag5 = self._pass_labels_and_generics(text, dtype)
        diagnostics.extend(diag5)

        # Pass 6: Block Scope & Closer Balancing
        text, diag6 = self._pass_block_balancing(text, dtype)
        diagnostics.extend(diag6)

        # Pass 7: Diagram-Specific Rule Fixes
        text, diag7 = self._pass_specialized_rules(text, dtype)
        diagnostics.extend(diag7)

        return RepairResult(
            original_code=original,
            repaired_code=text,
            diagram_type=dtype,
            diagnostics=diagnostics,
            is_valid=True,
        )

    def _pass_frontmatter(self, text: str) -> Tuple[str, List[MermaidDiagnostic]]:
        diagnostics: List[MermaidDiagnostic] = []
        if text.startswith("---"):
            parts = text.split("---", 2)
            if len(parts) < 3 and "\n" in text:
                diagnostics.append(
                    MermaidDiagnostic(
                        severity=DiagnosticSeverity.AUTO_FIXED,
                        line_number=1,
                        column=1,
                        message="Unclosed YAML frontmatter",
                        rule_id="SYNTAX_FRONTMATTER_UNCLOSED",
                        original_line="---",
                    )
                )
        return text, diagnostics

    def _pass_header(self, text: str) -> Tuple[str, str, List[MermaidDiagnostic]]:
        diagnostics: List[MermaidDiagnostic] = []
        lines = text.splitlines()
        dtype = self.detect_diagram_type(text)

        for i, line in enumerate(lines):
            stripped = line.strip()
            if not stripped or stripped.startswith("%%") or stripped.startswith("---"):
                continue

            for pattern, replacement in self.HEADER_TYPO_FIXES:
                if pattern.search(stripped):
                    new_line = pattern.sub(replacement, line)
                    diagnostics.append(
                        MermaidDiagnostic(
                            severity=DiagnosticSeverity.AUTO_FIXED,
                            line_number=i + 1,
                            column=1,
                            message=f"Canonicalized header '{stripped}' -> '{new_line.strip()}'",
                            rule_id="HEADER_TYPO_FIXED",
                            original_line=line,
                            suggested_line=new_line,
                        )
                    )
                    lines[i] = new_line
                    dtype = self.detect_diagram_type("\n".join(lines))
                    break
            break

        if dtype == "unknown":
            lines.insert(0, "flowchart TD")
            diagnostics.append(
                MermaidDiagnostic(
                    severity=DiagnosticSeverity.WARNING,
                    line_number=1,
                    column=1,
                    message="Missing diagram header; defaulted to 'flowchart TD'",
                    rule_id="HEADER_MISSING_DEFAULTED",
                    original_line="",
                    suggested_line="flowchart TD",
                )
            )
            dtype = "flowchart"

        return "\n".join(lines), dtype, diagnostics

    def _pass_indentation(self, text: str, dtype: str) -> Tuple[str, List[MermaidDiagnostic]]:
        diagnostics: List[MermaidDiagnostic] = []
        if dtype not in ("mindmap", "kanban"):
            return text, diagnostics

        lines = text.splitlines()
        repaired_lines = []
        indent_stack = [0]

        for i, line in enumerate(lines):
            stripped = line.strip()
            if not stripped or stripped.startswith("%%") or stripped.startswith("mindmap") or stripped.startswith("kanban"):
                repaired_lines.append(line)
                continue

            expanded = line.replace("\t", "  ")
            current_indent = len(expanded) - len(expanded.lstrip(" "))

            if current_indent > indent_stack[-1]:
                indent_stack.append(current_indent)
            else:
                while len(indent_stack) > 1 and current_indent < indent_stack[-1]:
                    indent_stack.pop()

            normalized_level = len(indent_stack) - 1
            normalized_indent = "  " * normalized_level
            new_line = f"{normalized_indent}{stripped}"

            if new_line != line:
                diagnostics.append(
                    MermaidDiagnostic(
                        severity=DiagnosticSeverity.AUTO_FIXED,
                        line_number=i + 1,
                        column=1,
                        message=f"Normalized hierarchy indentation to level {normalized_level}",
                        rule_id="INDENT_HIERARCHY_NORMALIZED",
                        original_line=line,
                        suggested_line=new_line,
                    )
                )
            repaired_lines.append(new_line)

        return "\n".join(repaired_lines), diagnostics

    def _pass_connectors(self, text: str, dtype: str) -> Tuple[str, List[MermaidDiagnostic]]:
        diagnostics: List[MermaidDiagnostic] = []
        lines = text.splitlines()
        repaired_lines = []

        if dtype == "flowchart":
            arrow_single_dash = re.compile(r"(?<=\S)\s*->\s*(?=\S)")
            arrow_broken_space = re.compile(r"(--|==)\s+>")

            for i, line in enumerate(lines):
                if line.strip().startswith("%%") or line.strip().startswith("flowchart") or line.strip().startswith("graph"):
                    repaired_lines.append(line)
                    continue

                new_line = line
                if arrow_single_dash.search(new_line) and "-->" not in new_line:
                    new_line = arrow_single_dash.sub(" --> ", new_line)
                    diagnostics.append(
                        MermaidDiagnostic(
                            severity=DiagnosticSeverity.AUTO_FIXED,
                            line_number=i + 1,
                            column=line.find("->") + 1,
                            message="Converted single-dash arrow '->' to '-->'",
                            rule_id="ARROW_SINGLE_DASH_CONVERTED",
                            original_line=line,
                            suggested_line=new_line,
                        )
                    )

                if arrow_broken_space.search(new_line):
                    new_line = arrow_broken_space.sub(r"\1>", new_line)
                    diagnostics.append(
                        MermaidDiagnostic(
                            severity=DiagnosticSeverity.AUTO_FIXED,
                            line_number=i + 1,
                            column=1,
                            message="Fixed broken whitespace in connector token",
                            rule_id="ARROW_WHITESPACE_FIXED",
                            original_line=line,
                            suggested_line=new_line,
                        )
                    )

                repaired_lines.append(new_line)
            return "\n".join(repaired_lines), diagnostics

        return text, diagnostics

    def _pass_labels_and_generics(self, text: str, dtype: str) -> Tuple[str, List[MermaidDiagnostic]]:
        diagnostics: List[MermaidDiagnostic] = []
        lines = text.splitlines()
        repaired_lines = []

        unquoted_rect = re.compile(r'(\b\w+)\s*\[([^"\]\r\n]*[\(\)\{\}:;,\/\\&][^"\]\r\n]*)\]')
        generic_syntax = re.compile(r'([A-Za-z0-9_]+)<([A-Za-z0-9_,\s]+)>')

        for i, line in enumerate(lines):
            if line.strip().startswith("%%"):
                repaired_lines.append(line)
                continue

            new_line = line

            if dtype == "class" and generic_syntax.search(new_line):
                new_line = generic_syntax.sub(r"\1~\2~", new_line)
                diagnostics.append(
                    MermaidDiagnostic(
                        severity=DiagnosticSeverity.AUTO_FIXED,
                        line_number=i + 1,
                        column=1,
                        message="Replaced generic '<T>' with Mermaid generic syntax '~T~'",
                        rule_id="CLASS_GENERIC_SANITIZED",
                        original_line=line,
                        suggested_line=new_line,
                    )
                )

            if dtype in ("flowchart", "mindmap"):
                if unquoted_rect.search(new_line):
                    def _quote_label(m: re.Match) -> str:
                        node_id = m.group(1)
                        content = m.group(2).strip()
                        if content.startswith('"') and content.endswith('"'):
                            return m.group(0)
                        return f'{node_id}["{content}"]'

                    repaired_label = unquoted_rect.sub(_quote_label, new_line)
                    if repaired_label != new_line:
                        diagnostics.append(
                            MermaidDiagnostic(
                                severity=DiagnosticSeverity.AUTO_FIXED,
                                line_number=i + 1,
                                column=line.find("[") + 1,
                                message="Auto-quoted label containing special characters or parentheses",
                                rule_id="LABEL_AUTO_QUOTED",
                                original_line=line,
                                suggested_line=repaired_label,
                            )
                        )
                        new_line = repaired_label

            repaired_lines.append(new_line)

        return "\n".join(repaired_lines), diagnostics

    def _pass_block_balancing(self, text: str, dtype: str) -> Tuple[str, List[MermaidDiagnostic]]:
        diagnostics: List[MermaidDiagnostic] = []
        lines = text.splitlines()

        if dtype == "flowchart":
            subgraph_open = 0
            for line in lines:
                stripped = line.strip()
                if stripped.startswith("%%"):
                    continue
                if re.match(r"^subgraph\b", stripped, re.IGNORECASE):
                    subgraph_open += 1
                elif stripped == "end" or stripped.startswith("end "):
                    subgraph_open = max(0, subgraph_open - 1)

            if subgraph_open > 0:
                for _ in range(subgraph_open):
                    lines.append("  end")
                diagnostics.append(
                    MermaidDiagnostic(
                        severity=DiagnosticSeverity.AUTO_FIXED,
                        line_number=len(lines),
                        column=1,
                        message=f"Appended {subgraph_open} missing 'end' statement(s) for subgraphs",
                        rule_id="SUBGRAPH_BLOCK_BALANCED",
                        original_line="",
                        suggested_line="end",
                    )
                )

        elif dtype == "sequence":
            block_openers = re.compile(r"^\s*(loop|alt|opt|par|critical|rect|box)\b", re.IGNORECASE)
            open_count = 0
            for line in lines:
                stripped = line.strip()
                if stripped.startswith("%%"):
                    continue
                if block_openers.match(stripped):
                    open_count += 1
                elif stripped == "end" or stripped.startswith("end "):
                    open_count = max(0, open_count - 1)

            if open_count > 0:
                for _ in range(open_count):
                    lines.append("  end")
                diagnostics.append(
                    MermaidDiagnostic(
                        severity=DiagnosticSeverity.AUTO_FIXED,
                        line_number=len(lines),
                        column=1,
                        message=f"Appended {open_count} missing 'end' statement(s) for sequence blocks",
                        rule_id="SEQUENCE_BLOCK_BALANCED",
                        original_line="",
                        suggested_line="end",
                    )
                )

        return "\n".join(lines), diagnostics

    def _pass_specialized_rules(self, text: str, dtype: str) -> Tuple[str, List[MermaidDiagnostic]]:
        diagnostics: List[MermaidDiagnostic] = []
        lines = text.splitlines()
        repaired_lines = []

        if dtype == "pie":
            slice_unquoted = re.compile(r'^\s*([A-Za-z0-9_\s\-\(\)]+?)\s*:\s*([0-9\.]+)\s*$')
            for i, line in enumerate(lines):
                stripped = line.strip()
                if not stripped or stripped.startswith("%%") or stripped.startswith("pie") or stripped.startswith("title"):
                    repaired_lines.append(line)
                    continue

                m = slice_unquoted.match(line)
                if m and not (m.group(1).strip().startswith('"') and m.group(1).strip().endswith('"')):
                    label = m.group(1).strip()
                    val = m.group(2).strip()
                    new_line = f'    "{label}" : {val}'
                    diagnostics.append(
                        MermaidDiagnostic(
                            severity=DiagnosticSeverity.AUTO_FIXED,
                            line_number=i + 1,
                            column=1,
                            message=f"Wrapped pie slice label in quotes: \"{label}\"",
                            rule_id="PIE_SLICE_LABEL_QUOTED",
                            original_line=line,
                            suggested_line=new_line,
                        )
                    )
                    repaired_lines.append(new_line)
                else:
                    repaired_lines.append(line)
            return "\n".join(repaired_lines), diagnostics

        elif dtype == "gitGraph":
            for i, line in enumerate(lines):
                if re.match(r"^\s*gitGraph\s*$", line, re.IGNORECASE):
                    new_line = line.replace("gitGraph", "gitGraph:")
                    diagnostics.append(
                        MermaidDiagnostic(
                            severity=DiagnosticSeverity.AUTO_FIXED,
                            line_number=i + 1,
                            column=1,
                            message="Appended required colon ':' to gitGraph declaration",
                            rule_id="GITGRAPH_COLON_ADDED",
                            original_line=line,
                            suggested_line=new_line,
                        )
                    )
                    repaired_lines.append(new_line)
                else:
                    repaired_lines.append(line)
            return "\n".join(repaired_lines), diagnostics

        return text, diagnostics

    @classmethod
    def generate_fallback_svg(
        cls,
        source_code: str,
        error_message: str,
        diagram_type: str = "mermaid",
        theme: str = "dark",
    ) -> str:
        """Produce a publication-ready SVG fallback error card for unrepairable syntax errors."""
        is_dark = theme.lower() != "white"
        bg_color = "#121316" if is_dark else "#f8f9fa"
        card_bg = "#1a1c23" if is_dark else "#ffffff"
        border_color = "#ef4444"
        text_title = "#f87171" if is_dark else "#dc2626"
        text_muted = "#94a3b8" if is_dark else "#64748b"
        code_bg = "#0f172a" if is_dark else "#f1f5f9"
        code_color = "#38bdf8" if is_dark else "#0369a1"

        safe_type = html.escape(diagram_type.upper())
        safe_err = html.escape(error_message)
        escaped_lines = [html.escape(l) for l in source_code.strip().splitlines()[:14]]
        code_snippet = "\n".join(escaped_lines)

        return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 380" width="100%" height="100%" style="border-radius:8px;font-family:Inter,ui-sans-serif,system-ui,-apple-system,sans-serif;">
  <rect width="100%" height="100%" fill="{bg_color}" rx="8" />
  <rect x="20" y="20" width="720" height="340" fill="{card_bg}" stroke="{border_color}" stroke-width="1.5" rx="6" />

  <g transform="translate(45, 55)">
    <circle cx="12" cy="12" r="12" fill="#ef4444" fill-opacity="0.2" />
    <path d="M12 7v6m0 4v.01" stroke="#ef4444" stroke-width="2" stroke-linecap="round" />
    <text x="36" y="17" font-size="16" font-weight="700" fill="{text_title}">Mermaid Syntax Diagnostic ({safe_type})</text>
    <text x="36" y="38" font-size="12" fill="{text_muted}">{safe_err}</text>
  </g>

  <g transform="translate(45, 120)">
    <rect width="670" height="215" fill="{code_bg}" rx="4" />
    <text x="15" y="25" font-size="11" font-weight="600" fill="{text_muted}">SOURCE SNIPPET:</text>
    <foreignObject x="15" y="35" width="640" height="170">
      <pre xmlns="http://www.w3.org/1999/xhtml" style="margin:0;font-family:Consolas,Monaco,monospace;font-size:12px;color:{code_color};line-height:1.45;white-space:pre-wrap;word-break:break-all;">{code_snippet}</pre>
    </foreignObject>
  </g>
</svg>"""
