"""
OMNIFORGE Autonomous Error Detector.
Parses logs, compiler streams, test suites, and terminal output into categorized CapturedError instances.
"""

from __future__ import annotations

import re
import uuid
from typing import List, Optional, Tuple
from .types import CapturedError, ErrorCategory, StackFrame


class AutonomousErrorDetector:
    """
    Detects, classifies, and extracts stack traces from software execution outputs across 10 error categories.
    """

    # --- REGEX PATTERNS FOR CLASSIFICATION ---

    # 1. Syntax Errors
    SYNTAX_PATTERNS = [
        re.compile(r"SyntaxError:\s*(?P<msg>.*)", re.IGNORECASE),
        re.compile(r"IndentationError:\s*(?P<msg>.*)", re.IGNORECASE),
        re.compile(r"error TS1\d{3}:\s*(?P<msg>.*)", re.IGNORECASE),
        re.compile(r"Parsing error:\s*(?P<msg>.*)", re.IGNORECASE),
        re.compile(r"SyntaxError:\s*Unexpected token\s*(?P<msg>.*)", re.IGNORECASE),
    ]

    # 2. Runtime Exceptions
    RUNTIME_PATTERNS = [
        re.compile(r"(?:Uncaught\s+)?TypeError:\s*(?P<msg>.*)", re.IGNORECASE),
        re.compile(r"NameError:\s*(?P<msg>name\s+'\w+'\s+is not defined.*)", re.IGNORECASE),
        re.compile(r"AttributeError:\s*(?P<msg>.*)", re.IGNORECASE),
        re.compile(r"KeyError:\s*(?P<msg>.*)", re.IGNORECASE),
        re.compile(r"IndexError:\s*(?P<msg>.*)", re.IGNORECASE),
        re.compile(r"ZeroDivisionError:\s*(?P<msg>.*)", re.IGNORECASE),
        re.compile(r"NullPointerException:\s*(?P<msg>.*)", re.IGNORECASE),
        re.compile(r"ReferenceError:\s*(?P<msg>.*)", re.IGNORECASE),
    ]

    # 3. Dependency Conflicts
    DEPENDENCY_PATTERNS = [
        re.compile(r"npm ERR!\s*code\s*ERESOLVE", re.IGNORECASE),
        re.compile(r"Could not resolve dependency:\s*(?P<msg>.*)", re.IGNORECASE),
        re.compile(r"ModuleNotFoundError:\s*No module named\s*['\"](?P<pkg>[^'\"]+)['\"]", re.IGNORECASE),
        re.compile(r"Cannot find module\s*['\"](?P<pkg>[^'\"]+)['\"]", re.IGNORECASE),
        re.compile(r"pip's dependency resolver does not currently take into account\s*(?P<msg>.*)", re.IGNORECASE),
        re.compile(r"ImportError:\s*cannot import name\s*(?P<msg>.*)", re.IGNORECASE),
    ]

    # 4. Type Errors
    TYPE_PATTERNS = [
        re.compile(r"error\s+(?P<code>TS2\d{3}):\s*(?P<msg>.*)"),
        re.compile(r"mypy.*error:\s*Incompatible\s+(?:types|return value type)\s*(?P<msg>.*)", re.IGNORECASE),
        re.compile(r"TypeError:\s*Argument\s+\d+\s+must be\s*(?P<msg>.*)", re.IGNORECASE),
    ]

    # 5. Build Failures
    BUILD_PATTERNS = [
        re.compile(r"\[vite\]\s+Internal server error:\s*(?P<msg>.*)", re.IGNORECASE),
        re.compile(r"vite\s+build\s+failed\s*(?P<msg>.*)", re.IGNORECASE),
        re.compile(r"webpack\s+compiled\s+with\s+(?:\d+)\s+errors?", re.IGNORECASE),
        re.compile(r"Module build failed:\s*(?P<msg>.*)", re.IGNORECASE),
        re.compile(r"RollupError:\s*(?P<msg>.*)", re.IGNORECASE),
        re.compile(r"fatal error:\s*(?P<msg>.*)", re.IGNORECASE),
    ]

    # 6. Database Errors
    DATABASE_PATTERNS = [
        re.compile(r"sqlite3\.(?:OperationalError|IntegrityError):\s*(?P<msg>.*)", re.IGNORECASE),
        re.compile(r"no such table:\s*(?P<table>\w+)", re.IGNORECASE),
        re.compile(r"UNIQUE constraint failed:\s*(?P<col>.*)", re.IGNORECASE),
        re.compile(r"foreign key constraint failed", re.IGNORECASE),
        re.compile(r"psycopg2\.(?:errors|OperationalError):\s*(?P<msg>.*)", re.IGNORECASE),
        re.compile(r"PrismaClient(?:KnownRequestError|InitializationError):\s*(?P<msg>.*)", re.IGNORECASE),
    ]

    # 7. API Errors
    API_PATTERNS = [
        re.compile(r"(?:AxiosError|HTTPError):\s*Request failed with status code\s*(?P<code>5\d\d)", re.IGNORECASE),
        re.compile(r"connect\s+ECONNREFUSED\s*(?P<addr>.*)", re.IGNORECASE),
        re.compile(r"502\s+Bad Gateway", re.IGNORECASE),
        re.compile(r"500\s+Internal Server Error", re.IGNORECASE),
        re.compile(r"ConnectionRefusedError:\s*(?P<msg>.*)", re.IGNORECASE),
    ]

    # 8. Configuration Errors
    CONFIG_PATTERNS = [
        re.compile(r"JSONDecodeError:\s*(?P<msg>.*)", re.IGNORECASE),
        re.compile(r"SyntaxError:\s*Unexpected token.*in JSON", re.IGNORECASE),
        re.compile(r"Missing required environment variable\s*['\"](?P<var>[^'\"]+)['\"]", re.IGNORECASE),
        re.compile(r"Failed to load config from\s*['\"](?P<file>[^'\"]+)['\"]", re.IGNORECASE),
        re.compile(r"KeyError:\s*['\"](?:DATABASE_URL|SECRET_KEY|API_KEY|PORT)['\"]", re.IGNORECASE),
    ]

    # 9. Frontend Rendering Errors
    FRONTEND_PATTERNS = [
        re.compile(r"Minified React error #(?P<id>\d+);", re.IGNORECASE),
        re.compile(r"Hydration failed because the initial UI does not match", re.IGNORECASE),
        re.compile(r"Text content does not match server-rendered HTML", re.IGNORECASE),
        re.compile(r"Cannot read properties of undefined \(reading\s*['\"](?:map|filter|forEach|length)['\"]\)", re.IGNORECASE),
        re.compile(r"\[Vue warn\]:\s*Error in render:\s*(?P<msg>.*)", re.IGNORECASE),
    ]

    # 10. Test Failures
    TEST_PATTERNS = [
        re.compile(r"FAILED\s+(?P<test>[^\s]+)::\s*(?P<case>[^\s]+)", re.IGNORECASE),
        re.compile(r"FAIL\s+(?P<test>[^\s]+\.(?:test|spec)\.[tj]sx?)", re.IGNORECASE),
        re.compile(r"AssertionError:\s*(?P<msg>.*)", re.IGNORECASE),
        re.compile(r"Expected:\s*(?P<exp>.*)\s*\n\s*Received:\s*(?P<rec>.*)", re.IGNORECASE),
        re.compile(r"assert\s+(?P<left>.*?)\s*==\s*(?P<right>.*)"),
    ]

    # --- STACK TRACE REGEXES ---
    PY_FRAME = re.compile(
        r'File\s+["\'](?P<file>[^"\']+)["\'],\s+line\s+(?P<line>\d+)(?:,\s+in\s+(?P<func>[^\n]+))?'
    )
    JS_FRAME_PAREN = re.compile(
        r"at\s+(?:(?P<func>[^\(]+)\s+\()?(?P<file>[a-zA-Z0-9_\-\./\\]+\.(?:ts|tsx|js|jsx|mjs|cjs)):(?P<line>\d+):(?P<col>\d+)\)?"
    )
    COMPILER_FRAME = re.compile(
        r"(?P<file>[a-zA-Z0-9_\-\./\\]+\.(?:ts|tsx|js|jsx|py|rs|go|cpp|c|h))[:\(](?P<line>\d+)[:,\s](?P<col>\d+)?"
    )

    def detect(self, raw_logs: str, exit_code: Optional[int] = None) -> Optional[CapturedError]:
        """
        Scans raw logs and exit code to detect if an error occurred, classifies it into
        one of the 10 categories, and extracts stack frames and affected files.
        """
        if not raw_logs or not raw_logs.strip():
            if exit_code and exit_code != 0:
                return CapturedError(
                    error_id=f"err-{uuid.uuid4().hex[:8]}",
                    category=ErrorCategory.BUILD_FAILURE,
                    title="Process Exited with Non-Zero Status",
                    message=f"Process terminated with exit code {exit_code} with no output",
                    raw_logs="",
                    exit_code=exit_code,
                    severity="high",
                )
            return None

        # 1. Determine error category and title
        category, title, message = self._classify(raw_logs)

        # If no specific pattern matched, but exit code is non-zero or log contains error keywords
        if category is None:
            if exit_code and exit_code != 0:
                category = ErrorCategory.BUILD_FAILURE
                title = f"Command Failed (Exit Code {exit_code})"
                message = self._extract_last_meaningful_line(raw_logs)
            elif "error" in raw_logs.lower() or "exception" in raw_logs.lower() or "failed" in raw_logs.lower():
                category = ErrorCategory.RUNTIME_EXCEPTION
                title = "Unclassified Runtime Error"
                message = self._extract_last_meaningful_line(raw_logs)
            else:
                return None

        # 2. Extract stack frames
        stack_frames = self._extract_stack_frames(raw_logs)

        # 3. Identify user-affected files
        affected_files: List[str] = []
        for frame in stack_frames:
            if frame.is_user_code and frame.file_path not in affected_files:
                affected_files.append(frame.file_path)

        severity = "medium"
        if category in (ErrorCategory.SYNTAX_ERROR, ErrorCategory.BUILD_FAILURE, ErrorCategory.DATABASE_ERROR):
            severity = "high"
        if category in (ErrorCategory.TEST_FAILURE, ErrorCategory.TYPE_ERROR):
            severity = "medium"

        return CapturedError(
            error_id=f"err-{uuid.uuid4().hex[:8]}",
            category=category,
            title=title,
            message=message,
            raw_logs=raw_logs,
            stack_trace=stack_frames,
            affected_files=affected_files,
            exit_code=exit_code,
            severity=severity,
        )

    def _classify(self, logs: str) -> Tuple[Optional[ErrorCategory], str, str]:
        """
        Matches logs against category patterns in precedence order.
        """
        # Precedence: Syntax -> Database -> Frontend -> Dependency -> Type -> Build -> API -> Config -> Test -> Runtime

        # 1. Syntax Error
        for pat in self.SYNTAX_PATTERNS:
            m = pat.search(logs)
            if m:
                msg = m.group("msg").strip() if "msg" in m.groupdict() else m.group(0)
                return ErrorCategory.SYNTAX_ERROR, "Syntax / Parsing Error", msg

        # 2. Database Error
        for pat in self.DATABASE_PATTERNS:
            m = pat.search(logs)
            if m:
                msg = m.group("msg").strip() if "msg" in m.groupdict() else m.group(0)
                return ErrorCategory.DATABASE_ERROR, "Database / SQL Error", msg

        # 3. Frontend Rendering Error
        for pat in self.FRONTEND_PATTERNS:
            m = pat.search(logs)
            if m:
                msg = m.group("msg").strip() if "msg" in m.groupdict() and m.group("msg") else m.group(0)
                return ErrorCategory.FRONTEND_RENDERING_ERROR, "Frontend Rendering Error", msg

        # 4. Dependency Conflict
        for pat in self.DEPENDENCY_PATTERNS:
            m = pat.search(logs)
            if m:
                msg = m.group("msg").strip() if "msg" in m.groupdict() else m.group(0)
                return ErrorCategory.DEPENDENCY_CONFLICT, "Dependency Resolution Conflict", msg

        # 5. Type Error
        for pat in self.TYPE_PATTERNS:
            m = pat.search(logs)
            if m:
                msg = m.group("msg").strip() if "msg" in m.groupdict() else m.group(0)
                return ErrorCategory.TYPE_ERROR, "Type Check Failure", msg

        # 6. Build Failure
        for pat in self.BUILD_PATTERNS:
            m = pat.search(logs)
            if m:
                msg = m.group("msg").strip() if "msg" in m.groupdict() else m.group(0)
                return ErrorCategory.BUILD_FAILURE, "Compilation / Build Failure", msg

        # 7. API Error
        for pat in self.API_PATTERNS:
            m = pat.search(logs)
            if m:
                msg = m.group("msg").strip() if "msg" in m.groupdict() else m.group(0)
                return ErrorCategory.API_ERROR, "API / Network Communication Error", msg

        # 8. Configuration Error
        for pat in self.CONFIG_PATTERNS:
            m = pat.search(logs)
            if m:
                msg = m.group("msg").strip() if "msg" in m.groupdict() else m.group(0)
                return ErrorCategory.CONFIGURATION_ERROR, "Configuration Parsing / Environment Error", msg

        # 9. Test Failure
        for pat in self.TEST_PATTERNS:
            m = pat.search(logs)
            if m:
                msg = m.group(0)
                return ErrorCategory.TEST_FAILURE, "Automated Test Suite Failure", msg

        # 10. Runtime Exception
        for pat in self.RUNTIME_PATTERNS:
            m = pat.search(logs)
            if m:
                msg = m.group("msg").strip() if "msg" in m.groupdict() else m.group(0)
                return ErrorCategory.RUNTIME_EXCEPTION, "Unhandled Runtime Exception", msg

        return None, "", ""

    def _extract_stack_frames(self, logs: str) -> List[StackFrame]:
        """
        Parses stack frames from Python tracebacks, JS/TS stacks, and compiler line pointers.
        """
        frames: List[StackFrame] = []
        seen = set()

        # Check Python frames
        for m in self.PY_FRAME.finditer(logs):
            fp = m.group("file").replace("\\", "/")
            ln = int(m.group("line"))
            fn = m.group("func").strip() if m.group("func") else None
            key = (fp, ln)
            if key not in seen:
                seen.add(key)
                is_user = not any(p in fp for p in ["site-packages", "lib/python", "dist-packages"])
                frames.append(StackFrame(file_path=fp, line_number=ln, function_name=fn, is_user_code=is_user))

        # Check JS/TS paren frames
        for m in self.JS_FRAME_PAREN.finditer(logs):
            fp = m.group("file").replace("\\", "/")
            ln = int(m.group("line"))
            col = int(m.group("col")) if m.group("col") else None
            fn = m.group("func").strip() if m.group("func") else None
            key = (fp, ln)
            if key not in seen:
                seen.add(key)
                is_user = not any(p in fp for p in ["node_modules", ".vite", "dist/"])
                frames.append(StackFrame(file_path=fp, line_number=ln, column_number=col, function_name=fn, is_user_code=is_user))

        # Check compiler frames
        for m in self.COMPILER_FRAME.finditer(logs):
            fp = m.group("file").replace("\\", "/")
            ln = int(m.group("line"))
            col = int(m.group("col")) if m.group("col") else None
            key = (fp, ln)
            if key not in seen:
                seen.add(key)
                is_user = not any(p in fp for p in ["node_modules", "site-packages", "dist"])
                frames.append(StackFrame(file_path=fp, line_number=ln, column_number=col, is_user_code=is_user))

        return frames

    def _extract_last_meaningful_line(self, logs: str) -> str:
        lines = [line.strip() for line in logs.splitlines() if line.strip()]
        for line in reversed(lines):
            if any(term in line.lower() for term in ["error", "fail", "exception", "cannot", "expected"]):
                return line
        return lines[-1] if lines else "Unknown Error"
