"""Properties of `ci.yml` itself whose failure mode is a build that looks fine.

`test_ci_parity.py` next door asks whether `make check` runs what CI runs. This
file asks a different question about the same file: whether CI *runs at all*, and
whether it is bounded when it does.

  - `pull_request: branches: [main, master]` matches on the **base**, so a pull
    request stacked on a feature branch matched no trigger and executed nothing.
    The checks list was then empty rather than red - "no checks reported", which
    reads as *starting* rather than *absent* - and four pull requests merged that
    way in one day (#359).
  - `changes` was the only job declaring `timeout-minutes`, so every other job
    inherited GitHub's default of 360 minutes, and a stalled required check would
    have been held for six hours with nothing in this repository ending it sooner
    (#364). That bound was written against a stall nobody had seen yet; fourteen
    e2e runs then hit it in four days (#879).
  - Which is how the third property arrived. A job ended by its own bound reports
    `cancelled`, indistinguishable at a glance from a run somebody superseded - so
    a step reaching a third-party apt mirror on every run is a step that can put a
    green diff behind a conclusion that reads as somebody else's doing.

None is testable by running CI, which is the whole difficulty: a workflow that does
not trigger produces no evidence at all, and a bound is only exercised by the
incident it exists to shorten.
"""

from pathlib import Path
from typing import Any

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "ci.yml"

# Leave room for cold runs while retaining a bound on every CI job.
MAX_TIMEOUT_MINUTES = 90


@pytest.fixture(scope="module")
def workflow() -> dict[str, Any]:
    with WORKFLOW.open() as handle:
        loaded: dict[str, Any] = yaml.safe_load(handle)
    return loaded


@pytest.fixture(scope="module")
def triggers(workflow: dict[str, Any]) -> dict[str, Any]:
    """The `on:` block.

    Keyed by `True`, not by `"on"`. YAML 1.1 resolves a bare `on` to a boolean and
    PyYAML implements 1.1, so the obvious spelling of this lookup raises `KeyError`
    against a workflow that is perfectly valid to GitHub.
    """
    block: dict[str, Any] = workflow[True]
    return block


class TestEveryPullRequestIsChecked:
    """A pull request that runs nothing must not be possible to open."""

    def test_the_pull_request_trigger_matches_whatever_the_base_is(
        self, triggers: dict[str, Any]
    ) -> None:
        assert "pull_request" in triggers, "CI no longer runs on pull requests at all"
        event = triggers["pull_request"]
        filters = sorted(set(event or {}) & {"branches", "branches-ignore", "paths"})
        assert not filters, (
            f"the `pull_request` trigger filters on {filters}. A `branches` filter matches "
            "the base, so a pull request stacked on a feature branch would run no jobs and "
            "report an empty checks list rather than a red one - #359. A `paths` filter is "
            "worse: the required checks never report and the merge button stays grey."
        )

    def test_no_trigger_is_filtered_by_path(self, triggers: dict[str, Any]) -> None:
        """A job-level `if:` skips and satisfies a required check; a `paths:` filter never reports.

        `docs/branching.md` records why the change-scope gate had to be written as
        the former. This is the assertion that keeps it written that way.

        It reads the `on:` block, because that is the only place GitHub looks for a
        path filter. The first spelling of this asserted `"paths" not in workflow`
        against the *top level* of the file, where the schema has no `paths` key to
        find - so it passed whatever anybody wrote, a `paths:` under `push`
        included, and guarded nothing.
        """
        filtered = sorted(
            event
            for event, config in triggers.items()
            if {"paths", "paths-ignore"} & set(config or {})
        )
        assert not filtered, (
            f"the {filtered} trigger(s) filter on a path. A filtered-out workflow never posts "
            "its required contexts at all, so `main`'s ruleset waits for checks that will "
            "never arrive and the merge button stays grey forever - see docs/branching.md. "
            "Gate the individual jobs on `changes` instead, where a skip still satisfies the "
            "check."
        )


class TestEveryJobBoundsItsOwnRuntime:
    """Six hours of a hung job is a required check nothing in this repository ends."""

    def test_every_job_declares_a_timeout(self, workflow: dict[str, Any]) -> None:
        missing = sorted(
            name for name, job in workflow["jobs"].items() if "timeout-minutes" not in job
        )
        assert not missing, (
            f"{missing} declare no `timeout-minutes`, so each inherits GitHub's default of "
            "360 minutes - #364. Give the job a bound several times its observed worst case."
        )

    def test_no_timeout_is_so_generous_it_bounds_nothing(self, workflow: dict[str, Any]) -> None:
        excessive = sorted(
            name
            for name, job in workflow["jobs"].items()
            if job.get("timeout-minutes", 0) > MAX_TIMEOUT_MINUTES
        )
        assert not excessive, (
            f"{excessive} allow more than {MAX_TIMEOUT_MINUTES} minutes, which is several "
            "times the slowest job this workflow has ever run."
        )

    def test_lint_allows_a_cold_vcs_dependency_install(self, workflow: dict[str, Any]) -> None:
        assert workflow["jobs"]["lint"]["timeout-minutes"] >= 20, (
            "the exact-SHA Mirage and Chroma requirements can make a cold `uv sync` take "
            "nearly ten minutes before lint starts; the job needs bounded execution time "
            "for both installation and the whole-tree lint gates"
        )

    def test_security_scan_allows_cold_install_and_all_gates(
        self, workflow: dict[str, Any]
    ) -> None:
        assert workflow["jobs"]["security"]["timeout-minutes"] >= 30, (
            "the Security Scan must allow a cold immutable VCS install plus backend audits, "
            "frontend installation, licence inventory, and frontend audit"
        )

    def test_backend_aggregate_allows_a_cold_vcs_install(self, workflow: dict[str, Any]) -> None:
        assert workflow["jobs"]["test"]["timeout-minutes"] >= 20, (
            "the backend aggregate repeats the immutable VCS sync before merging shard "
            "coverage and needs a cold-install budget"
        )

    def test_e2e_shards_allow_cold_install_and_browser_journeys(
        self, workflow: dict[str, Any]
    ) -> None:
        assert workflow["jobs"]["e2e-shards"]["timeout-minutes"] >= 45, (
            "each E2E shard owns a full backend/frontend/browser stack; a cold immutable "
            "VCS install must not consume the journey and artifact-upload budget"
        )

    def test_docs_allow_cold_install_and_strict_build(self, workflow: dict[str, Any]) -> None:
        assert workflow["jobs"]["docs"]["timeout-minutes"] >= 20, (
            "the docs job performs a cold immutable VCS sync before generating and strictly "
            "building every published page"
        )


class TestNoStepInstallsSystemPackages:
    """The one stall this workflow has actually had, and the shape of it.

    `playwright install --with-deps` runs `apt-get` against the runner's Azure
    mirror. When that mirror is unreachable apt falls back to the public archive
    and stalls with no bound of its own - fourteen `e2e` runs between 14 and 18
    August, every one in that step, every one ended at 25 minutes by the job's
    `timeout-minutes` and reported as `cancelled` (#879).

    It is worth a test rather than a comment because re-adding the flag is the
    obvious thing to do: it is what Playwright's own documentation recommends, it
    is what the step said for months, and on a runner whose mirror answers it
    costs seconds and looks harmless.
    """

    def test_no_step_shells_out_to_apt(self, workflow: dict[str, Any]) -> None:
        offenders = [
            f"{job_name}/{step.get('name', step['run'].splitlines()[0])}"
            for job_name, job in workflow["jobs"].items()
            for step in job.get("steps", [])
            if "run" in step and ("--with-deps" in step["run"] or "apt-get" in step["run"])
        ]
        assert not offenders, (
            f"{offenders} install system packages during the run. apt reaches a mirror this "
            "repository does not control and stalls unbounded when it is unavailable, which "
            "ends the job at its `timeout-minutes` and reports `cancelled` rather than a "
            "failure naming the step - #879. The runner image already carries every library "
            "Chromium links against."
        )


class TestTyDiagnosticsAreVisibleOnGitHub:
    """A `ty` diagnostic's default output is plain text on stdout, so a run
    carrying 61 of them looked identical to one with zero: green check, no
    annotation, nothing pointing a reader at the log - true whether or not the
    diagnostic failed the run.

    `ty` switches to GitHub's own `::warning file=…,line=…::` annotation syntax
    when `TY_OUTPUT_FORMAT=github` is set in its environment - the `lint` job sets
    it, so the exact same `make lint-backend` call surfaces every diagnostic as an
    inline annotation on the run and the diff. This is what stops that setting
    silently reverting; `test_coverage_gate.py::TestTypeGateMatchesCoverageGate`
    is the matching guard for `error-on-warning`, which now decides whether that
    same diagnostic also fails the run.
    """

    def test_the_lint_job_asks_ty_for_github_annotations(self, workflow: dict[str, Any]) -> None:
        env = workflow["jobs"]["lint"].get("env", {})
        assert env.get("TY_OUTPUT_FORMAT") == "github", (
            "the `lint` job no longer sets TY_OUTPUT_FORMAT=github, so a ty diagnostic "
            "goes back to being plain text on stdout - a green check with nothing on the "
            "run or the diff pointing anyone at it."
        )


class TestFrontendJobsFitTheHostedRunner:
    """The TypeScript and Next.js processes must not inherit Node's ~2 GiB heap."""

    @pytest.mark.parametrize(
        ("job_name", "step_name"),
        [
            ("lint-frontend", "Lint, format-check and type-check the frontend"),
            ("build-frontend", "Build the production frontend"),
        ],
    )
    def test_memory_heavy_frontend_steps_raise_the_node_heap(
        self, workflow: dict[str, Any], job_name: str, step_name: str
    ) -> None:
        step = next(
            item for item in workflow["jobs"][job_name]["steps"] if item.get("name") == step_name
        )
        assert step.get("env", {}).get("NODE_OPTIONS") == "--max-old-space-size=4096"

    def test_frontend_shards_limit_worker_contention(self, workflow: dict[str, Any]) -> None:
        step = next(
            item
            for item in workflow["jobs"]["frontend-shards"]["steps"]
            if item.get("name") == "Run a quarter of the frontend tests"
        )
        assert "--maxWorkers=2" in step["env"]["VITEST_ARGS"]
