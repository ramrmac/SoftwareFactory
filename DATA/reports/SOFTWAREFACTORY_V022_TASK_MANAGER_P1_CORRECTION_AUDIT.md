# Independent Audit — Task Manager P1 Correction

**Project:** SoftwareFactory v0.2.2
**Audited implementation:** PROMPT 62
**Previous audit:** PROMPT 61 — `REJECTED`
**Verdict:** `REJECTED`

## 1. Executive summary

The correction resolves the principal PROMPT 61 defects in the audited P1 flows. Independent tests confirmed that task creation and history are committed together; connections and cursors close on success and SQL errors; a real trigger failure rolls back the task, propagates, and allows a later write; schema DDL rolls back atomically; query errors propagate; and `get_task_by_id` queries directly.

P1 is nevertheless **not approved**. An existing `tasks` table with an incompatible definition is accepted by initialization because the implementation uses `CREATE TABLE IF NOT EXISTS` without verifying existing columns or constraints. A later `create_task` then fails with `OperationalError: table tasks has no column named project_id`. This directly fails audit criterion A5. The test named `test_schema_has_five_tables` also checks that the expected names are a subset, not that no unexpected user tables exist; the actual fresh-schema result was independently checked and contained exactly the five expected user tables.

The Task Manager and Persistence suites passed. No protected database was opened, queried, or modified. The verdict applies only to the stated P1 criteria; it does not mean all of Phase A is recovered.

## 2. Identification and integrity

| Item | Initial | Final |
|---|---|---|
| Local time | 2026-12-02 18:30:18 -06:00 | 2026-12-02 18:37:49 -06:00 |
| Branch | `feature/v022-phase-a-stabilization` | `feature/v022-phase-a-stabilization` |
| HEAD | `4334f9db689ad50b446e0d7a3b5e9dd53799fcac` | `4334f9db689ad50b446e0d7a3b5e9dd53799fcac` |

### Initial working-tree status

```text
 M CORE/persistence/__init__.py
 M CORE/persistence/__pycache__/__init__.cpython-311.pyc
 M CORE/persistence/__pycache__/__init__.cpython-314.pyc
 M CORE/project_manager/__init__.py
 M CORE/task_manager/__init__.py
 M CORE/task_manager/__pycache__/__init__.cpython-311.pyc
 M CORE/task_manager/__pycache__/__init__.cpython-314.pyc
 M CORE/tests/test_project_manager.py
 M CORE/tests/test_task_manager.py
 D DATA/agents.db
 D DATA/operations_security.db
?? CORE/tests/__pycache__/test_task_manager.cpython-314-pytest-9.2.0.pyc
?? CORE/tests/__pycache__/test_task_manager.cpython-314.pyc
?? DATA/reports/SOFTWAREFACTORY_V022_PM_PERSISTENCE_PATH_AUDIT.md
?? DATA/reports/SOFTWAREFACTORY_V022_PM_PERSISTENCE_PATH_DIAGNOSIS.md
?? DATA/reports/SOFTWAREFACTORY_V022_PM_PERSISTENCE_PATH_IMPLEMENTATION.md
?? DATA/reports/SOFTWAREFACTORY_V022_PM_TEST_CLEANUP_AUDIT.md
?? DATA/reports/SOFTWAREFACTORY_V022_PM_TEST_CLEANUP_IMPLEMENTATION.md
?? DATA/reports/SOFTWAREFACTORY_V022_TASK_MANAGER_DIAGNOSIS.md
?? DATA/reports/SOFTWAREFACTORY_V022_TASK_MANAGER_P1_AUDIT.md
?? DATA/reports/SOFTWAREFACTORY_V022_TASK_MANAGER_P1_CORRECTION.md
?? DATA/reports/SOFTWAREFACTORY_V022_TASK_MANAGER_P1_IMPLEMENTATION.md
?? DATA/tasks.db
```

These were present before this audit. They are not attributed to this audit.

### SHA-256

| Inspected file | Initial | Final |
|---|---|---|
| [`CORE/task_manager/__init__.py`](../../CORE/task_manager/__init__.py) | `33c7d2acbfff171c82221707df124f0583ee839c24d389f256e2a706343b3194` | `33c7d2acbfff171c82221707df124f0583ee839c24d389f256e2a706343b3194` |
| [`CORE/tests/test_task_manager.py`](../../CORE/tests/test_task_manager.py) | `4b9767776105e5fe8e6ce5d281eb870b959ae33d6c61798d6ba9fe13b510dd6b` | `4b9767776105e5fe8e6ce5d281eb870b959ae33d6c61798d6ba9fe13b510dd6b` |
| [`CORE/persistence/__init__.py`](../../CORE/persistence/__init__.py) | `c4f35363e7b0b8b90ae62d648cbc094958ba6c1217fac63ccbe6dffaf3b0cd04` | `c4f35363e7b0b8b90ae62d648cbc094958ba6c1217fac63ccbe6dffaf3b0cd04` |
| [`CORE/tests/test_persistence.py`](../../CORE/tests/test_persistence.py) | `ab16a66cef9c671c3f67efabfad8920227d5e5f4edb9ba86a1c88b83cfc5b2dd` | `ab16a66cef9c671c3f67efabfad8920227d5e5f4edb9ba86a1c88b83cfc5b2dd` |
| [`DATA/reports/SOFTWAREFACTORY_V022_TASK_MANAGER_P1_CORRECTION.md`](./SOFTWAREFACTORY_V022_TASK_MANAGER_P1_CORRECTION.md) | `413f29a7338511d6cb58669958eab441b7a6979afcdddf584a286c60e9ec8710` | `413f29a7338511d6cb58669958eab441b7a6979afcdddf584a286c60e9ec8710` |

Protected database presence was checked by path existence only:

| Path | Initial | Final | Access |
|---|---|---|---|
| `DATA/tasks.db` | Exists | Exists | Not opened, queried, hashed, or modified |
| `DATA/agents.db` | Absent | Absent | Not opened |
| `DATA/softwarefactory.db` | Absent | Absent | Not opened |

## 3. Files and methods inspected

- [`CORE/task_manager/__init__.py`](../../CORE/task_manager/__init__.py): `TaskManager.__init__` (line 68), `_create_schema_if_needed` (74), `_validate_create_task_inputs` (164), `_execute_query` (195), `_execute_with_commit` (218), `create_task` (242), `_record_history` (649), `list_all_tasks` (679), `get_task_by_id` (693), and both historical wrappers (748, 769).
- [`CORE/tests/test_task_manager.py`](../../CORE/tests/test_task_manager.py): temporary fixture (15), schema and partial-repair tests (49–70), authorizer test (71), validations (102), trigger rollback test (114), query/direct-ID tests (131, 137), wrapper isolation (142), resource tracking (155), and cleanup test (163).
- [`CORE/persistence/__init__.py`](../../CORE/persistence/__init__.py) and [`CORE/tests/test_persistence.py`](../../CORE/tests/test_persistence.py), read-only.
- [`DATA/reports/SOFTWAREFACTORY_V022_TASK_MANAGER_P1_CORRECTION.md`](./SOFTWAREFACTORY_V022_TASK_MANAGER_P1_CORRECTION.md), compared with observed behavior.
- [`DATA/reports/SOFTWAREFACTORY_V022_TASK_MANAGER_P1_AUDIT.md`](./SOFTWAREFACTORY_V022_TASK_MANAGER_P1_AUDIT.md), for comparison with PROMPT 61.

No inspected file was edited. This audit created only this report.

## 4. Findings by criterion

| Criterion | Result | Evidence |
|---|---|---|
| A1 — New schema and expected tables/columns/constraints | `PASS` | A fresh temporary DB had exactly the five expected user tables. Independent `PRAGMA table_info` checks matched the expected columns; SQL definitions included the priority, boolean, dependency, and foreign-key constraints. Initialization resources closed. |
| A2 — `create_db=False` | `PASS` | With a pool that raises if constructed, initialization did not access the pool and did not create an absent DB file. |
| A3 — Repair compatible partial schema | `PASS` | A temporary DB with a valid `tasks` table, one row, and four missing tables was completed. Existing task columns and row remained identical. |
| A4 — Atomic DDL and recovery | `PASS` | A real SQLite authorizer denied creation of `task_criteria`. The constructor propagated `sqlite3.DatabaseError`; no user tables remained, the connection/cursor closed, and rollback was recorded. Removing the denial allowed a subsequent initialization. |
| A5 — Existing incompatible schema validation | `FAIL` | A temporary `tasks(id INTEGER PRIMARY KEY, title TEXT)` was accepted by `create_db=True`. No column/constraint verification occurred; a subsequent valid `create_task` failed because `project_id` was missing. This violates the explicit requirement not to treat an incompatible existing schema as valid merely through `IF NOT EXISTS`. |
| B1 — Successful create, history, commit and lifecycle | `PASS` | Instrumented SQLite observed one connection opened/closed and two cursors opened/closed for `create_task` plus `_record_history`; one operation commit; task and `created` history row persisted. |
| B2/B4 — SQL error rollback and transaction coherence | `PASS` | A real `BEFORE INSERT` trigger aborted history insertion. The original `IntegrityError` propagated; rollback count was one; task/history counts remained `(1, 1)` before and after the failed operation; connection and cursors closed. |
| B3 — Write following an error | `PASS` | After dropping the temporary trigger, a later task creation succeeded and persisted. |
| Helpers — `_execute_query` / `_execute_with_commit` lifecycle | `PASS` | Controlled SQL errors propagated. A triggered write error in `_execute_with_commit` recorded one rollback; connection and cursor counts balanced. |
| C1 — List contracts and SQL error | `PASS` | Empty valid DB returned `[]`; a missing-table SQL error propagated. Instrumented resources closed on error. |
| C2 — ID lookup contract | `PASS` | Existing ID returned the six-field record; absent ID returned `None`; monkeypatching `list_all_tasks` to raise did not affect lookup, proving the direct query. SQL errors propagated and resources closed. |
| C3/D — Creation and validation | `PASS` | Valid task persisted across instances. Thirteen invalid input combinations covering all requested categories raised `ValueError` before pool construction or file creation. |
| E — Historical wrappers | `PASS` | Signatures matched the required forms. Replacing the module-level `TaskManager` factory routed both wrappers to a temporary DB; creation returned only `id` and `title`, and listing returned the persisted row. Wrappers were never called against their default protected path. |
| F — Temporary test isolation and cleanup | `PASS` | Every test gets a `TemporaryDirectory`; the fixture checks CWD stability and asserts the directory is absent after context exit. The suite passed on Windows. Static search found no protected DB path references in the test file. |
| Test assertion strength | `FAIL` (limited) | `test_schema_has_five_tables` asserts `TABLES <= names`, not exact equality, so that assertion alone would not detect extra user tables. The independent audit did check exact equality and found no extras in the actual fresh schema. |
| Scope and compatibility | `PASS` for audited P1 flows | Basic create/history/list/get paths do not call the older subtasks, dependencies, editing, criteria, or result methods. Those methods remain outside the P1 correction scope and were not certified here. |

### Connection and transaction counters

| Scenario | Connections opened/closed | Cursors opened/closed | Commits | Rollbacks |
|---|---:|---:|---:|---:|
| Schema initialization | 1 / 1 | 1 / 1 | 1 | 0 |
| Successful task plus history | 1 / 1 | 2 / 2 | 1 | 0 |
| Trigger failure during history insert | 1 / 1 | 2 / 2 | 0 | 1 |
| Denied intermediate DDL | 1 / 1 | 1 / 1 | 0 | 1 |

## 5. Comparison with PROMPT 61

| PROMPT 61 defect | PROMPT 63 result | Evidence |
|---|---|---|
| Connections not closed | `PASS` | Instrumented real SQLite connections balance in create, schema, error, and query paths. |
| Rollback absent | `PASS` | Triggered history and helper write failures each record rollback and close resources. |
| SQL errors hidden | `PASS` | Create, list, ID lookup, and initialization propagate their controlled SQL errors. |
| Schema not atomic | `PASS` | Authorizer-denied DDL leaves no partial objects; a later initialization succeeds. |
| Constructor hides errors | `PASS` | DDL denial escapes the constructor as `sqlite3.DatabaseError`. |
| Partial schema not repaired | `PASS` for compatible missing tables | Missing tables are created while existing valid `tasks` columns/data remain unchanged. |
| ID query indirect | `PASS` | Lookup works while `list_all_tasks` is replaced with a raising function. |
| Wrappers not isolated | `PASS` in tests | Both wrappers use the injected temporary factory; no default wrapper call was made. |
| Fixtures lack cleanup | `PASS` | `TemporaryDirectory` teardown plus post-context absence assertion; suite passed. |
| Weak test assertions | `FAIL` (limited) | The “five tables” test checks subset membership rather than excluding additional user tables. Independent verification found no extra tables in the observed result. |
| Access to `DATA/tasks.db` | `PASS` for this audit and suite | Existence only was checked; `rg` found no protected path references in the test file; all tests and reproductions used temp DBs. |
| Trailing whitespace | `PASS` | `git diff --check` exited 0. Git emitted only LF/CRLF conversion warnings. |
| Existing incompatible schema accepted | `FAIL` | Demonstrated separately: initialization succeeds, later insert fails due to missing column. |

## 6. Test execution

The test file was inspected before execution. Its fixtures pass unique temporary paths to managers; the wrapper test replaces the module-level `TaskManager` constructor before invoking either wrapper. No test references a protected DB path. The full suite was therefore safe to run.

### Task Manager

Exact command:

```text
python -B -m pytest CORE/tests/test_task_manager.py -q -p no:cacheprovider
```

Result: **21 passed**, 0 failed, in `0.19s` (pytest-reported). The cases include parametrized validation inputs; no duplicate tests were counted.

### Persistence

Exact command:

```text
python -B -m pytest CORE/tests/test_persistence.py -q -p no:cacheprovider
```

Result: **16 passed**, 0 failed, in `0.15s`.

### Diff check

`git diff --check` exited **0**. Git printed LF-to-CRLF conversion warnings for existing working-copy files; no whitespace errors were reported.

### Independent temporary reproductions

All databases were created under uniquely named system temporary directories outside the repository. Reproductions covered new schema, `create_db=False`, compatible partial repair, incompatible existing schema, authorizer-injected DDL failure, valid task/history creation, trigger-injected history failure, post-error write, ID lookup, SQL query failures, input validation before connection, and isolated wrappers. Temporary directories from successful reproductions were removed automatically.

One initial audit probe failed to clean its own temporary directory because that probe used SQLite connection context managers without explicitly closing them. The exact auditor-created directory was identified and removed; subsequent probes explicitly closed connections and verified automatic cleanup. No external temporary residue remains.

## 7. Git scope and protected resources

The final branch and HEAD match the initial values. Source, tests, Persistence files, and the PROMPT 62 report have identical initial/final hashes. No commit was created. No protected DB was opened, queried, hashed, or modified; no test or reproduction used a protected DB. No test-created file remained in the repository.

The initial working tree was already dirty, including Task Manager code/tests and unrelated Persistence, Project Manager, bytecode, database-path, and report entries. These were not created by this audit. The final status is the initial status plus this report:

```text
 M CORE/persistence/__init__.py
 M CORE/persistence/__pycache__/__init__.cpython-311.pyc
 M CORE/persistence/__pycache__/__init__.cpython-314.pyc
 M CORE/project_manager/__init__.py
 M CORE/task_manager/__init__.py
 M CORE/task_manager/__pycache__/__init__.cpython-311.pyc
 M CORE/task_manager/__pycache__/__init__.cpython-314.pyc
 M CORE/tests/test_project_manager.py
 M CORE/tests/test_task_manager.py
 D DATA/agents.db
 D DATA/operations_security.db
?? CORE/tests/__pycache__/test_task_manager.cpython-314-pytest-9.2.0.pyc
?? CORE/tests/__pycache__/test_task_manager.cpython-314.pyc
?? DATA/reports/SOFTWAREFACTORY_V022_PM_PERSISTENCE_PATH_AUDIT.md
?? DATA/reports/SOFTWAREFACTORY_V022_PM_PERSISTENCE_PATH_DIAGNOSIS.md
?? DATA/reports/SOFTWAREFACTORY_V022_PM_PERSISTENCE_PATH_IMPLEMENTATION.md
?? DATA/reports/SOFTWAREFACTORY_V022_PM_TEST_CLEANUP_AUDIT.md
?? DATA/reports/SOFTWAREFACTORY_V022_PM_TEST_CLEANUP_IMPLEMENTATION.md
?? DATA/reports/SOFTWAREFACTORY_V022_TASK_MANAGER_DIAGNOSIS.md
?? DATA/reports/SOFTWAREFACTORY_V022_TASK_MANAGER_P1_AUDIT.md
?? DATA/reports/SOFTWAREFACTORY_V022_TASK_MANAGER_P1_CORRECTION.md
?? DATA/reports/SOFTWAREFACTORY_V022_TASK_MANAGER_P1_CORRECTION_AUDIT.md
?? DATA/reports/SOFTWAREFACTORY_V022_TASK_MANAGER_P1_IMPLEMENTATION.md
?? DATA/tasks.db
```

The sole audit-created repository file is the report named above; no other repository file was modified.

## 8. Outstanding issue and recommendation

**P1 blocker:** verify the complete existing `tasks` schema before accepting it as initialized. Preserve the supported behavior of adding missing tables to a compatible partial DB, but reject an incompatible table definition with a clear propagated error. Do not silently migrate or rewrite existing data as part of this audit.

Also strengthen `test_schema_has_five_tables` to assert exact user-table equality (excluding SQLite internal objects), so future unexpected tables are detected by the suite itself.

Older editing, subtask, dependency, criteria, and result flows retain behavior outside the audited P1 call paths. This report does not certify those methods or the wider Phase A.

## 9. Final verdict

**`REJECTED` — Task Manager P1 correction is not approved.** The primary PROMPT 61 resource, rollback, error-propagation, atomicity, direct-query, wrapper-isolation, and cleanup defects were independently shown to be corrected. However, the unverified acceptance of an incompatible existing `tasks` schema is a demonstrated failure of criterion A5. The limited weakness in the table-count assertion is separately documented. Do not treat this verdict as recovery of all Phase A.
