"""
OMNIFORGE Error Analysis Engine - Parses stack traces and compiler errors into actionable diagnostics.
"""

from __future__ import annotations

import re
from typing import List, Optional
from ..types import DiagnosticError


class ErrorAnalyzer:
    """
    Parses raw error streams, compiler outputs, and stack traces into structured DiagnosticError objects.
    Synthesizes targeted code repair advice.
    """

    # Python traceback pattern: File "path/to/file.py", line 42, in function_name
    PY_TRACEBACK = re.compile(
        r'File\s+["\'](?P<file>[^"\']+)["\'],\s+line\s+(?P<line>\d+)(?:,\s+in\s+(?P<func>\w+))?'
    )

    # TypeScript / ESLint: src/file.ts(42,15): error TS2304: ... or src/file.ts:42:15
    TS_ERROR = re.compile(
        r"(?P<file>[a-zA-Z0-9_\-\./\\]+\.(?:ts|tsx|js|jsx))[:\(](?P<line>\d+)[:,\s](?P<col>\d+)?[\)]?\s*[-:]\s*(?P<msg>.*)"
    )

    # Rust error: error[E0425]: cannot find value `x` in this scope --> src/main.rs:14:5
    RUST_ERROR = re.compile(
        r"error(?:\[(?P<code>\w+)\])?:\s+(?P<msg>.*?)\s+-->\s+(?P<file>[^:]+):(?P<line>\d+):(?P<col>\d+)",
        re.DOTALL,
    )

    def parse_errors(self, raw_output: str) -> List[DiagnosticError]:
        """
        Extracts structured DiagnosticError instances from command output.
        """
        diagnostics: List[DiagnosticError] = []

        if not raw_output or not raw_output.strip():
            return diagnostics

        # 1. Parse TypeScript / JavaScript errors
        for match in self.TS_ERROR.finditer(raw_output):
            file_path = match.group("file").replace("\\", "/")
            line_num = int(match.group("line"))
            col_num = int(match.group("col")) if match.group("col") else None
            msg = match.group("msg").strip()

            diagnostics.append(
                DiagnosticError(
                    file_path=file_path,
                    line_number=line_num,
                    column_number=col_num,
                    error_type="TypeScriptError",
                    message=msg,
                    raw_traceback=match.group(0),
                    suggested_fix=self._suggest_ts_fix(msg),
                )
            )

        # 2. Parse Python Tracebacks
        py_matches = list(self.PY_TRACEBACK.finditer(raw_output))
        if py_matches:
            # The last match in a traceback is usually the root cause location
            last_match = py_matches[-1]
            file_path = last_match.group("file").replace("\\", "/")
            line_num = int(last_match.group("line"))

            # Find exception type and message on subsequent lines
            lines = raw_output.splitlines()
            err_msg = "Python Exception"
            err_type = "RuntimeError"
            for line in lines[::-1]:
                line_str = line.strip()
                if line_str and not line_str.startswith("File "):
                    if ":" in line_str:
                        parts = line_str.split(":", 1)
                        err_type = parts[0].strip()
                        err_msg = parts[1].strip()
                    else:
                        err_msg = line_str
                    break

            diagnostics.append(
                DiagnosticError(
                    file_path=file_path,
                    line_number=line_num,
                    error_type=err_type,
                    message=err_msg,
                    raw_traceback=raw_output[-1500:],
                    suggested_fix=self._suggest_python_fix(err_type, err_msg),
                )
            )

        # 3. Parse Rust errors
        for match in self.RUST_ERROR.finditer(raw_output):
            file_path = match.group("file").strip().replace("\\", "/")
            line_num = int(match.group("line"))
            col_num = int(match.group("col"))
            msg = match.group("msg").strip()

            diagnostics.append(
                DiagnosticError(
                    file_path=file_path,
                    line_number=line_num,
                    column_number=col_num,
                    error_type="RustCompilerError",
                    message=msg,
                    raw_traceback=match.group(0),
                    suggested_fix=f"Review borrow checker or type constraint: {msg}",
                )
            )

        # Fallback if unparsed but failed
        if not diagnostics and ("Error" in raw_output or "FAILED" in raw_output):
            diagnostics.append(
                DiagnosticError(
                    error_type="GeneralFailure",
                    message="Process reported an error but specific file coordinates could not be extracted.",
                    raw_traceback=raw_output[-1000:],
                    suggested_fix="Inspect full stderr output and build script definition.",
                )
            )

        return diagnostics

    def _suggest_ts_fix(self, msg: str) -> str:
        if "Cannot find name" in msg:
            return "Missing import or undefined variable identifier. Check module exports."
        if "is not assignable to type" in msg:
            return "Type mismatch. Verify expected interface properties or cast with type assertions."
        if "Property" in msg and "does not exist on type" in msg:
            return "Missing property on interface. Extend type definition or verify spelling."
        return "Review TypeScript compile diagnostic and update type declaration."

    def _suggest_python_fix(self, err_type: str, msg: str) -> str:
        if err_type == "ModuleNotFoundError" or err_type == "ImportError":
            return f"Missing dependency or package not installed. Run package installer for: {msg}"
        if err_type == "AttributeError":
            return f"Object lacks requested attribute. Check object schema and spelling: {msg}"
        if err_type == "TypeError":
            return f"Argument count or type mismatch. Review function signature: {msg}"
        if err_type == "SyntaxError":
            return f"Invalid syntax or mismatched parentheses/brackets: {msg}"
        return f"Diagnose root cause in traceback for {err_type}: {msg}"
