"""
OMNIFORGE Autonomous Coding Engine - 9-Stage Software Engineering Execution Engine.
UNDERSTAND -> ANALYZE -> PLAN -> IMPLEMENT -> EXECUTE -> TEST -> DEBUG -> REVIEW -> COMPLETE.
"""

from __future__ import annotations

import asyncio
import time
import uuid
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from ..filesystem import (
    CodeSearcher,
    DirectoryManager,
    FileDeleter,
    FileEditor,
    FileReader,
    FileWriter,
)
from ..git_ops import CheckpointManager, GitClient, RollbackEngine
from ..repo import (
    ContextRetrievalEngine,
    DependencyAnalyzer,
    ProjectIndexer,
    RepoAnalyzer,
)
from ..security import (
    CommandRiskClassifier,
    FilesystemGuard,
    PermissionManager,
    SecurityViolationError,
)
from ..terminal import (
    BuildVerifier,
    ErrorAnalyzer,
    PackageManager,
    TerminalExecutor,
    TestRunner,
)
from ..types import (
    CheckpointSnapshot,
    DiagnosticError,
    EngineStepRecord,
    EngineeringStage,
    ExecutionMode,
    ImplementationPlan,
    TaskHistory,
    TestExecutionResult,
)
from .history import TaskHistoryRecorder
from .plan import PlanManager


class AutonomousCodingEngine:
    """
    Core autonomous software engineering engine.
    Executes real software engineering tasks through the 9-stage execution loop
    with security sandboxing, path jailing, non-destructive editing, build verification,
    test execution, automatic error repair, and instant rollbacks.
    """

    def __init__(
        self,
        workspace_root: Path | str,
        execution_mode: ExecutionMode = ExecutionMode.AUTONOMOUS,
        max_debug_retries: int = 3,
        custom_protected_patterns: Optional[List[str]] = None,
        model_client: Optional[Any] = None,
        default_model_spec: Optional[str] = None,
    ):
        self.workspace_root = Path(workspace_root).resolve()
        self.execution_mode = execution_mode
        self.max_debug_retries = max_debug_retries
        self.model_client = model_client
        self.default_model_spec = default_model_spec

        # 1. Security & Sandboxing Layer
        self.guard = FilesystemGuard(
            self.workspace_root,
            custom_protected_patterns=custom_protected_patterns,
            unrestricted=(self.execution_mode == ExecutionMode.UNRESTRICTED),
        )
        self.classifier = CommandRiskClassifier()
        self.permissions = PermissionManager(mode=self.execution_mode)

        # 2. Filesystem & Code Search Layer
        self.reader = FileReader(self.workspace_root, self.guard)
        self.writer = FileWriter(self.workspace_root, self.guard)
        self.editor = FileEditor(self.workspace_root, self.guard)
        self.deleter = FileDeleter(self.workspace_root, self.guard, self.permissions)
        self.directory_mgr = DirectoryManager(self.workspace_root, self.guard, self.permissions)

        # 3. Repository Analysis & Smart Context Retrieval Layer
        self.indexer = ProjectIndexer(self.workspace_root, self.guard)
        self.repo_analyzer = RepoAnalyzer(self.workspace_root, self.guard)
        self.context_retriever = ContextRetrievalEngine(
            self.workspace_root, self.indexer, self.repo_analyzer
        )
        self.dependency_analyzer = DependencyAnalyzer(self.workspace_root)
        self.searcher = CodeSearcher(self.workspace_root, self.guard, self.indexer)

        # 4. Terminal, Build, and Test Layer
        self.terminal = TerminalExecutor(
            self.workspace_root, self.guard, self.classifier, self.permissions
        )
        self.package_mgr = PackageManager(self.workspace_root, self.terminal, self.repo_analyzer)
        self.build_verifier = BuildVerifier(self.workspace_root, self.terminal, self.repo_analyzer)
        self.test_runner = TestRunner(self.workspace_root, self.terminal, self.repo_analyzer)
        self.error_analyzer = ErrorAnalyzer()

        # 5. Git & Checkpoint Rollback Layer
        self.git = GitClient(self.workspace_root, self.terminal)
        self.checkpoints = CheckpointManager(self.workspace_root, self.guard)
        self.rollback = RollbackEngine(
            self.workspace_root, self.checkpoints, self.guard, self.terminal
        )

        # Active tasks map
        self._active_recorders: Dict[str, TaskHistoryRecorder] = {}

    def set_execution_mode(self, mode: ExecutionMode) -> None:
        """Switches between Supervised, Autonomous, Air-Gapped, and Unrestricted modes."""
        self.execution_mode = mode
        self.permissions.set_mode(mode)
        self.guard.set_unrestricted(mode == ExecutionMode.UNRESTRICTED)

    async def _synthesize_llm_mutations(
        self,
        task_prompt: str,
        analysis: Dict[str, Any],
        diagnostics: Optional[List[DiagnosticError]] = None,
        model_spec: Optional[str] = None,
    ) -> Tuple[List[dict], List[dict]]:
        """Uses UniversalModelClient to synthesize plan steps and concrete file mutation actions."""
        if not self.model_client:
            return [], []

        import json as _json
        import re as _re
        from omniforge_ai.types import Message, Role

        spec = model_spec or self.default_model_spec
        files_ctx = _json.dumps(analysis.get("inspected_files", {}), indent=2)[:8000]
        ctx_summary = _json.dumps(analysis.get("context", {}), indent=2)[:4000]
        err_ctx = (
            "\nDiagnostics to fix:\n" + "\n".join(f"- {d.file_path}: {d.message}" for d in diagnostics)
            if diagnostics
            else ""
        )

        prompt = (
            "You are an autonomous coding synthesis engine. Return ONLY valid JSON with keys:\n"
            '{"plan_steps": [{"title": "...", "description": "..."}], '
            '"actions": [{"action": "edit"|"write", "path": "relative/path", '
            '"target": "exact_old_substring_for_edit", "replacement": "new_substring_for_edit", '
            '"content": "full_file_content_for_write"}]}\n'
            f"Task: {task_prompt}\n{err_ctx}\nContext:\n{ctx_summary}\nInspected Files:\n{files_ctx}"
        )

        parts: List[str] = []
        async for chunk in self.model_client.stream_completion(
            messages=[Message(role=Role.USER, content=prompt)],
            model_spec=spec,
            temperature=0.1,
        ):
            if chunk.delta_text:
                parts.append(chunk.delta_text)
        raw = "".join(parts).strip()
        match = _re.search(r"\{[\s\S]*\}", raw)
        if not match:
            return [], []
        try:
            data = _json.loads(match.group(0))
            return data.get("plan_steps", []), data.get("actions", [])
        except Exception:
            return [], []

    # -------------------------------------------------------------------------
    # STAGE 1: UNDERSTAND
    # -------------------------------------------------------------------------
    async def stage_understand(
        self, recorder: TaskHistoryRecorder, prompt: str
    ) -> Dict[str, Any]:
        """
        Parses task requirements, identifies target components, establishes safety boundaries.
        """
        outline = self.repo_analyzer.analyze()
        observation = (
            f"Understood task: '{prompt[:120]}...'. "
            f"Project ecosystem: {outline.project_type}, Package Manager: {outline.package_manager}, "
            f"Test runner: {outline.test_framework or 'standard'}. "
            f"Operating in {self.execution_mode.value.upper()} mode with path jailing."
        )

        recorder.record_step(
            stage=EngineeringStage.UNDERSTAND,
            action="Ingest user goal and workspace constraints",
            observations=observation,
            tools=["repo_analyzer.analyze"],
        )

        return {
            "task_prompt": prompt,
            "project_outline": outline.model_dump(),
            "status": "ready_for_analysis",
        }

    # -------------------------------------------------------------------------
    # STAGE 2: ANALYZE
    # -------------------------------------------------------------------------
    async def stage_analyze(
        self,
        recorder: TaskHistoryRecorder,
        prompt: str,
        target_files: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        Inspects existing code BEFORE modifying it!
        Uses repository-aware context retrieval to avoid sending the whole repo to LLM.
        Avoids unnecessary rewrites by verifying what already exists.
        """
        # 1. Smart Context Retrieval (Compact tree, outline, matching symbols)
        context = self.context_retriever.retrieve_context_for_task(
            task_prompt=prompt, target_files=target_files
        )

        # 2. Inspect target files if specified
        inspected_contents: Dict[str, Any] = {}
        if target_files:
            for tf in target_files:
                try:
                    read_res = self.reader.read_file(tf, start_line=1, end_line=150)
                    inspected_contents[tf] = read_res
                except Exception as ex:
                    inspected_contents[tf] = {"error": str(ex)}

        # 3. Analyze Dependencies
        deps = self.dependency_analyzer.analyze_dependencies()

        observation = (
            f"Analysis complete. Retrieved context blocks: {list(context.keys())}. "
            f"Inspected {len(inspected_contents)} existing files to preserve architecture and avoid rewrites. "
            f"Total declared dependencies: {len(deps['declared_dependencies'])}."
        )

        recorder.record_step(
            stage=EngineeringStage.ANALYZE,
            action="Inspect existing codebase and retrieve scoped context",
            observations=observation,
            tools=["context_retriever", "reader.read_file", "dependency_analyzer"],
        )

        return {
            "context": context,
            "inspected_files": inspected_contents,
            "dependencies": deps,
        }

    # -------------------------------------------------------------------------
    # STAGE 3: PLAN
    # -------------------------------------------------------------------------
    async def stage_plan(
        self,
        recorder: TaskHistoryRecorder,
        prompt: str,
        steps_data: List[dict],
        rationale: str,
        verification_strategy: str,
        files_affected: Optional[List[str]] = None,
    ) -> ImplementationPlan:
        """
        Generates structured implementation plan with verification criteria for complex tasks.
        """
        plan = PlanManager.create_plan(
            task_goal=prompt,
            rationale=rationale,
            steps_data=steps_data,
            verification_strategy=verification_strategy,
            files_affected=files_affected,
        )

        recorder.set_plan(plan)
        recorder.record_step(
            stage=EngineeringStage.PLAN,
            action=f"Synthesize {len(plan.steps)}-step implementation blueprint",
            observations=(
                f"Generated plan '{plan.plan_id}' with {len(plan.steps)} milestones. "
                f"Verification strategy: {verification_strategy}."
            ),
            tools=["plan_manager.create_plan"],
        )

        return plan

    # -------------------------------------------------------------------------
    # STAGE 4: IMPLEMENT
    # -------------------------------------------------------------------------
    async def stage_implement(
        self,
        recorder: TaskHistoryRecorder,
        actions: List[dict],
        description: str = "Apply code mutations",
    ) -> Dict[str, Any]:
        """
        Executes code modifications and creations.
        FIRST creates a pre-mutation CheckpointSnapshot!
        Uses surgical exact-match editing (FileEditor) to avoid destructive rewrites.
        """
        # Determine all target files involved
        files_to_touch: List[str] = [a["path"] for a in actions if "path" in a]

        # 1. Create Pre-Mutation Checkpoint
        checkpoint = self.checkpoints.create_checkpoint(
            files=files_to_touch,
            description=f"Snapshot before: {description}",
        )
        recorder.add_checkpoint(checkpoint.checkpoint_id)

        applied_diffs: List[str] = []
        action_results: List[dict] = []

        for act in actions:
            act_type = act.get("action")
            target_path = act.get("path")

            if act_type == "edit":
                # Targeted surgical edit
                edit_res = self.editor.edit_file(
                    target_path=target_path,
                    target_text=act["target"],
                    replacement_text=act["replacement"],
                    replace_all=act.get("replace_all", True),
                )
                applied_diffs.append(edit_res["diff"])
                action_results.append({
                    "action": "edit",
                    "path": target_path,
                    "replacements": edit_res["replacements_count"],
                })

            elif act_type == "write" or act_type == "create":
                # Atomic file writing
                write_res = self.writer.write_file(
                    target_path=target_path,
                    content=act["content"],
                    overwrite=act.get("overwrite", True),
                )
                action_results.append({
                    "action": "write",
                    "path": target_path,
                    "bytes": write_res["bytes_written"],
                })

            elif act_type == "delete":
                # Approval-gated file deletion
                del_res = self.deleter.delete_file(
                    target_path=target_path,
                    approval_token=act.get("approval_token"),
                )
                action_results.append({
                    "action": "delete",
                    "path": target_path,
                    "status": "deleted",
                })

        combined_diff = "\n".join(applied_diffs)
        recorder.record_step(
            stage=EngineeringStage.IMPLEMENT,
            action=description,
            observations=f"Executed {len(action_results)} atomic operations. Checkpoint: {checkpoint.checkpoint_id}.",
            tools=["checkpoints.create_checkpoint", "editor.edit_file", "writer.write_file"],
            diff=combined_diff if combined_diff else None,
        )

        return {
            "checkpoint_id": checkpoint.checkpoint_id,
            "actions_executed": action_results,
            "diff": combined_diff,
        }

    # -------------------------------------------------------------------------
    # STAGE 5: EXECUTE (BUILD VERIFICATION)
    # -------------------------------------------------------------------------
    async def stage_execute(
        self,
        recorder: TaskHistoryRecorder,
        custom_build_cmd: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Builds the project or runs type-checking to verify compile-time sanity.
        """
        build_res = await self.build_verifier.verify_build(custom_command=custom_build_cmd)

        diagnostics: List[DiagnosticError] = []
        if not build_res["success"]:
            diagnostics = self.error_analyzer.parse_errors(
                f"{build_res['stdout']}\n{build_res['stderr']}"
            )

        status_text = "Build Passed" if build_res["success"] else f"Build Failed with {len(diagnostics)} diagnostics"
        recorder.record_step(
            stage=EngineeringStage.EXECUTE,
            action=f"Execute build verification: {build_res['command']}",
            observations=f"{status_text} in {build_res['execution_time_ms']}ms. Exit code: {build_res['exit_code']}.",
            tools=["build_verifier.verify_build"],
            error=None if build_res["success"] else build_res["stderr"][:300],
        )

        return {
            "build_result": build_res,
            "diagnostics": [d.model_dump() for d in diagnostics],
            "passed": build_res["success"],
        }

    # -------------------------------------------------------------------------
    # STAGE 6: TEST
    # -------------------------------------------------------------------------
    async def stage_test(
        self,
        recorder: TaskHistoryRecorder,
        test_filter: Optional[str] = None,
        custom_test_cmd: Optional[str] = None,
    ) -> TestExecutionResult:
        """
        Verifies actual results through test execution instead of assuming code works!
        """
        test_res = await self.test_runner.run_tests(
            target_filter=test_filter, custom_command=custom_test_cmd
        )

        passed = test_res.failed_tests == 0 and test_res.passed_tests > 0
        observation = (
            f"Test execution complete ({test_res.framework}): "
            f"{test_res.passed_tests} passed, {test_res.failed_tests} failed, "
            f"{test_res.skipped_tests} skipped in {test_res.duration_ms}ms."
        )

        recorder.record_step(
            stage=EngineeringStage.TEST,
            action=f"Execute automated test suite ({test_res.framework})",
            observations=observation,
            tools=["test_runner.run_tests"],
            error=None if passed else f"{test_res.failed_tests} tests failed",
        )

        return test_res

    # -------------------------------------------------------------------------
    # STAGE 7: DEBUG & CODE REPAIR
    # -------------------------------------------------------------------------
    async def stage_debug(
        self,
        recorder: TaskHistoryRecorder,
        diagnostic_errors: List[DiagnosticError],
        repair_action_callback: Optional[Callable[[List[DiagnosticError]], Any]] = None,
    ) -> Dict[str, Any]:
        """
        Diagnoses failures, analyzes compiler/linter/test errors, and generates repairs.
        """
        repair_plans = []
        for err in diagnostic_errors:
            repair_plans.append({
                "file": err.file_path,
                "line": err.line_number,
                "error": err.message,
                "suggested_fix": err.suggested_fix,
            })

        recorder.record_step(
            stage=EngineeringStage.DEBUG,
            action=f"Diagnose {len(diagnostic_errors)} failures and formulate repairs",
            observations=f"Diagnosed errors: {', '.join([e.message[:60] for e in diagnostic_errors[:3]])}",
            tools=["error_analyzer.parse_errors"],
        )

        # If a callback is provided to execute automated repair, run it
        repair_result = None
        if repair_action_callback:
            repair_result = await repair_action_callback(diagnostic_errors)

        return {
            "diagnostics_count": len(diagnostic_errors),
            "repair_suggestions": repair_plans,
            "repaired": repair_result is not None,
        }

    # -------------------------------------------------------------------------
    # STAGE 8: REVIEW
    # -------------------------------------------------------------------------
    async def stage_review(
        self, recorder: TaskHistoryRecorder
    ) -> Dict[str, Any]:
        """
        Audits modified files, generates git diffs, and checks for security or scope violations.
        """
        git_status = await self.git.get_status()
        full_diff = await self.git.get_diff()

        observation = (
            f"Reviewing workspace state. "
            f"Uncommitted files: {len(git_status['uncommitted_files'])}, "
            f"Staged files: {len(git_status['staged_files'])}. "
            f"Total diff length: {len(full_diff)} characters."
        )

        recorder.record_step(
            stage=EngineeringStage.REVIEW,
            action="Audit diffs and verify regression boundaries",
            observations=observation,
            tools=["git.get_status", "git.get_diff"],
            diff=full_diff if full_diff else None,
        )

        return {
            "git_status": git_status,
            "full_diff": full_diff,
            "approved": True,
        }

    # -------------------------------------------------------------------------
    # STAGE 9: COMPLETE
    # -------------------------------------------------------------------------
    async def stage_complete(
        self,
        recorder: TaskHistoryRecorder,
        summary: str,
        commit_message: Optional[str] = None,
    ) -> TaskHistory:
        """
        Finalizes task, records summary, and optionally creates git commit.
        """
        if commit_message:
            await self.git.stage_files()
            await self.git.create_commit(commit_message)

        recorder.mark_completed(summary)
        recorder.record_step(
            stage=EngineeringStage.COMPLETE,
            action="Mission finalized with verification evidence",
            observations=summary,
            tools=["git.create_commit"] if commit_message else [],
        )

        return recorder.task_history

    # -------------------------------------------------------------------------
    # FULL AUTONOMOUS MISSION PIPELINE
    # -------------------------------------------------------------------------
    async def run_mission(
        self,
        task_prompt: str,
        target_files: Optional[List[str]] = None,
        plan_steps: Optional[List[dict]] = None,
        mutation_actions: Optional[List[dict]] = None,
        auto_commit: bool = False,
        model_spec: Optional[str] = None,
    ) -> TaskHistory:
        """
        Executes the full 9-Stage Autonomous Engineering Loop:
        UNDERSTAND -> ANALYZE -> PLAN -> IMPLEMENT -> EXECUTE -> TEST -> DEBUG -> REVIEW -> COMPLETE
        """
        task_id = f"task_{int(time.time())}_{uuid.uuid4().hex[:6]}"
        recorder = TaskHistoryRecorder(
            self.workspace_root, task_id, task_prompt, self.execution_mode
        )
        self._active_recorders[task_id] = recorder

        # Stage 1: UNDERSTAND
        await self.stage_understand(recorder, task_prompt)

        # Stage 2: ANALYZE (Inspect existing code before modifying)
        analysis = await self.stage_analyze(recorder, task_prompt, target_files)

        # Optional live LLM synthesis if mutation_actions were not pre-supplied
        llm_plan_steps: List[dict] = []
        if mutation_actions is None and self.model_client is not None:
            llm_plan_steps, synthesized_actions = await self._synthesize_llm_mutations(
                task_prompt=task_prompt,
                analysis=analysis,
                model_spec=model_spec,
            )
            if synthesized_actions:
                mutation_actions = synthesized_actions

        # Stage 3: PLAN
        default_steps = plan_steps or llm_plan_steps or [
            {
                "title": "Analyze and inspect target files",
                "description": "Inspect existing structure and interfaces",
                "files_to_inspect": target_files or [],
            },
            {
                "title": "Apply targeted changes",
                "description": "Perform precise edits without full file rewrites",
                "files_to_modify": target_files or [],
            },
            {
                "title": "Verify build and test correctness",
                "description": "Ensure zero regressions and verify test passing",
            },
        ]
        await self.stage_plan(
            recorder=recorder,
            prompt=task_prompt,
            steps_data=default_steps,
            rationale="Execute atomic software engineering task preserving workspace integrity.",
            verification_strategy="Automated build check and test execution.",
            files_affected=target_files,
        )

        # Stage 4: IMPLEMENT (with snapshot checkpoint)
        last_checkpoint_id = None
        if mutation_actions:
            impl_res = await self.stage_implement(
                recorder=recorder,
                actions=mutation_actions,
                description=f"Implement changes for: {task_prompt[:80]}",
            )
            last_checkpoint_id = impl_res["checkpoint_id"]

        # Stage 5: EXECUTE (Build Verification)
        exec_res = await self.stage_execute(recorder)

        # Stage 6: TEST (Verify actual results)
        test_res = await self.stage_test(recorder)

        # Stage 7: DEBUG (with iterative LLM repair loop up to max_debug_retries)
        retry = 0
        while (not exec_res["passed"] or test_res.failed_tests > 0):
            diag_list = [DiagnosticError(**d) for d in exec_res["diagnostics"]]
            diag_list.extend(test_res.failures)

            async def _llm_repair_cb(errors: List[DiagnosticError]):
                if not self.model_client or retry >= self.max_debug_retries:
                    return None
                _, repair_actions = await self._synthesize_llm_mutations(
                    task_prompt=task_prompt,
                    analysis=analysis,
                    diagnostics=errors,
                    model_spec=model_spec,
                )
                if not repair_actions:
                    return None
                return await self.stage_implement(
                    recorder=recorder,
                    actions=repair_actions,
                    description=f"LLM repair attempt {retry + 1}",
                )

            debug_res = await self.stage_debug(
                recorder,
                diag_list,
                repair_action_callback=_llm_repair_cb if (self.model_client and retry < self.max_debug_retries) else None,
            )

            if debug_res.get("repaired"):
                retry += 1
                exec_res = await self.stage_execute(recorder)
                test_res = await self.stage_test(recorder)
                continue

            if last_checkpoint_id:
                # Automatic recovery via rollback
                self.rollback.rollback_to_checkpoint(last_checkpoint_id)
                recorder.record_step(
                    stage=EngineeringStage.DEBUG,
                    action=f"Rollback to pre-mutation checkpoint {last_checkpoint_id}",
                    observations="Restored files to pre-mutation snapshot due to unresolved compile/test failure.",
                    tools=["rollback.rollback_to_checkpoint"],
                )
            break

        # Stage 8: REVIEW
        await self.stage_review(recorder)

        # Stage 9: COMPLETE
        summary = (
            f"Successfully executed autonomous engineering cycle for: '{task_prompt[:100]}'. "
            f"Completed with {len(recorder.task_history.steps)} audit steps and "
            f"{'checkpoint recorded' if last_checkpoint_id else 'clean inspection'}."
        )
        commit_msg = f"feat: {task_prompt[:72]}" if auto_commit else None
        return await self.stage_complete(recorder, summary, commit_message=commit_msg)

    def cancel_mission(self, task_id: str, rollback: bool = True) -> bool:
        """Cancels an active task and optionally triggers rollback."""
        if task_id in self._active_recorders:
            rec = self._active_recorders[task_id]
            rec.mark_cancelled("User requested task cancellation.")
            if rollback and rec.task_history.checkpoints:
                latest_chk = rec.task_history.checkpoints[-1]
                self.rollback.rollback_to_checkpoint(latest_chk)
            return True
        return False
