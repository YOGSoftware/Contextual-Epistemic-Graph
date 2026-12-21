#!/bin/sh
set -eu
export PYTHONDONTWRITEBYTECODE=1

repository_dir=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)

cd "$repository_dir/ceg/core"
"${CEG_PYTHON:-.venv/bin/python}" -m pytest -p no:cacheprovider
"${CEG_PYTHON:-.venv/bin/python}" -m mypy --explicit-package-bases \
  --cache-dir=/tmp/ceg-core-mypy core/
"${CEG_PYTHON:-.venv/bin/python}" -m ruff check --no-cache core/ tests/
"${CEG_PYTHON:-.venv/bin/python}" -m ruff format --check --no-cache core/ tests/

cd "$repository_dir/ceg/ontology"
"${CEG_PYTHON:-.venv/bin/python}" -m pytest -p no:cacheprovider
MYPYPATH=.:tests:../core "${CEG_PYTHON:-.venv/bin/python}" -m mypy --explicit-package-bases \
  --cache-dir=/tmp/ceg-ontology-mypy ontology
"${CEG_PYTHON:-.venv/bin/python}" -m ruff check --no-cache ontology tests
"${CEG_PYTHON:-.venv/bin/python}" -m ruff format --check --no-cache ontology tests

cd "$repository_dir/ceg/provenance"
"${CEG_PYTHON:-.venv/bin/python}" -m pytest -p no:cacheprovider
MYPYPATH=.:tests:../core "${CEG_PYTHON:-.venv/bin/python}" -m mypy --explicit-package-bases \
  --cache-dir=/tmp/ceg-provenance-mypy provenance tests
"${CEG_PYTHON:-.venv/bin/python}" -m ruff check --no-cache provenance tests
"${CEG_PYTHON:-.venv/bin/python}" -m ruff format --check --no-cache provenance tests

cd "$repository_dir/ceg/context"
"${CEG_PYTHON:-.venv/bin/python}" -m pytest -p no:cacheprovider
MYPYPATH=.:tests:../core:../ontology "${CEG_PYTHON:-.venv/bin/python}" -m mypy --explicit-package-bases \
  --cache-dir=/tmp/ceg-context-mypy context tests
"${CEG_PYTHON:-.venv/bin/python}" -m ruff check --no-cache context tests
"${CEG_PYTHON:-.venv/bin/python}" -m ruff format --check --no-cache context tests

cd "$repository_dir/ceg/evidence"
"${CEG_PYTHON:-.venv/bin/python}" -m pytest -p no:cacheprovider
MYPYPATH=.:tests:../core "${CEG_PYTHON:-.venv/bin/python}" -m mypy --explicit-package-bases \
  --cache-dir=/tmp/ceg-evidence-mypy evidence tests
"${CEG_PYTHON:-.venv/bin/python}" -m ruff check --no-cache evidence tests
"${CEG_PYTHON:-.venv/bin/python}" -m ruff format --check --no-cache evidence tests

cd "$repository_dir/ceg/models"
"${CEG_PYTHON:-../context/.venv/bin/python}" -m pytest -p no:cacheprovider
MYPYPATH=.:tests:../core:../ontology:../context:../graph:../retrieval:../evidence:../models:../provenance:../reasoning:../reasoning/symbolic:../reasoning/probabilistic:../reasoning/argumentation "${CEG_PYTHON:-../context/.venv/bin/python}" -m mypy --explicit-package-bases \
  --cache-dir=/tmp/ceg-models-mypy models tests
"${CEG_PYTHON:-../context/.venv/bin/python}" -m ruff check --no-cache models tests
"${CEG_PYTHON:-../context/.venv/bin/python}" -m ruff format --check --no-cache models tests

cd "$repository_dir/ceg/graph"
"${CEG_PYTHON:-../context/.venv/bin/python}" -m pytest -p no:cacheprovider
MYPYPATH=.:tests:../core:../ontology "${CEG_PYTHON:-../context/.venv/bin/python}" -m mypy --explicit-package-bases \
  --cache-dir=/tmp/ceg-graph-mypy graph tests
"${CEG_PYTHON:-../context/.venv/bin/python}" -m ruff check --no-cache graph tests
"${CEG_PYTHON:-../context/.venv/bin/python}" -m ruff format --check --no-cache graph tests

cd "$repository_dir/ceg/retrieval"
"${CEG_PYTHON:-../context/.venv/bin/python}" -m pytest -p no:cacheprovider
MYPYPATH=.:tests:../core:../ontology:../graph "${CEG_PYTHON:-../context/.venv/bin/python}" -m mypy --explicit-package-bases \
  --cache-dir=/tmp/ceg-retrieval-mypy retrieval tests
"${CEG_PYTHON:-../context/.venv/bin/python}" -m ruff check --no-cache retrieval tests
"${CEG_PYTHON:-../context/.venv/bin/python}" -m ruff format --check --no-cache retrieval tests

cd "$repository_dir/ceg/storage"
"${CEG_PYTHON:-../context/.venv/bin/python}" -m pytest -p no:cacheprovider
MYPYPATH=.:tests:../core "${CEG_PYTHON:-../context/.venv/bin/python}" -m mypy --explicit-package-bases \
  --cache-dir=/tmp/ceg-storage-mypy storage tests
"${CEG_PYTHON:-../context/.venv/bin/python}" -m ruff check --no-cache storage tests
"${CEG_PYTHON:-../context/.venv/bin/python}" -m ruff format --check --no-cache storage tests

cd "$repository_dir/ceg/reasoning"
"${CEG_PYTHON:-../context/.venv/bin/python}" -m pytest -p no:cacheprovider
MYPYPATH=.:tests:../core:../ontology:../graph:../context:../evidence:../models:../provenance:symbolic:probabilistic:argumentation \
  "${CEG_PYTHON:-../context/.venv/bin/python}" -m mypy --explicit-package-bases \
  --cache-dir=/tmp/ceg-reasoning-mypy \
  reasoning symbolic/symbolic probabilistic/probabilistic \
  argumentation/argumentation tests symbolic/tests probabilistic/tests \
  argumentation/tests
"${CEG_PYTHON:-../context/.venv/bin/python}" -m ruff check --no-cache \
  reasoning symbolic probabilistic argumentation tests conftest.py benchmarks
"${CEG_PYTHON:-../context/.venv/bin/python}" -m ruff format --check --no-cache \
  reasoning symbolic probabilistic argumentation tests conftest.py benchmarks

cd "$repository_dir/ceg/novelty"
PYTHONDONTWRITEBYTECODE=1 "${CEG_PYTHON:-../context/.venv/bin/python}" -m pytest -p no:cacheprovider
MYPYPATH=.:tests:../core:../ontology:../context:../graph:../retrieval:../evidence:../models:../provenance:../reasoning:../reasoning/symbolic:../reasoning/probabilistic:../reasoning/argumentation "${CEG_PYTHON:-../context/.venv/bin/python}" -m mypy --explicit-package-bases \
  --cache-dir=/tmp/ceg-novelty-mypy novelty tests
"${CEG_PYTHON:-../context/.venv/bin/python}" -m ruff check --no-cache novelty tests
"${CEG_PYTHON:-../context/.venv/bin/python}" -m ruff format --check --no-cache novelty tests

cd "$repository_dir/ceg/validation"
PYTHONDONTWRITEBYTECODE=1 "${CEG_PYTHON:-../context/.venv/bin/python}" -m pytest -p no:cacheprovider
MYPYPATH=.:tests:../core:../ontology:../provenance:../context:../evidence:../models:../graph:../reasoning:../reasoning/symbolic:../reasoning/probabilistic:../reasoning/argumentation:../retrieval:../novelty \
  "${CEG_PYTHON:-../context/.venv/bin/python}" -m mypy --explicit-package-bases \
  --cache-dir=/tmp/ceg-validation-mypy validation tests
"${CEG_PYTHON:-../context/.venv/bin/python}" -m ruff check --no-cache validation tests benchmarks
"${CEG_PYTHON:-../context/.venv/bin/python}" -m ruff format --check --no-cache validation tests benchmarks
PYTHONDONTWRITEBYTECODE=1 "${CEG_PYTHON:-../context/.venv/bin/python}" benchmarks/benchmark_validation.py --smoke

cd "$repository_dir/ceg/reputation"
PYTHONDONTWRITEBYTECODE=1 "${CEG_PYTHON:-../context/.venv/bin/python}" -m pytest -p no:cacheprovider
MYPYPATH=.:../core:../ontology:../provenance:../context:../evidence:../models:../graph:../reasoning:../reasoning/symbolic:../reasoning/probabilistic:../reasoning/argumentation:../retrieval:../novelty:../validation \
  "${CEG_PYTHON:-../context/.venv/bin/python}" -m mypy --explicit-package-bases \
  --cache-dir=/tmp/ceg-reputation-mypy reputation tests
"${CEG_PYTHON:-../context/.venv/bin/python}" -m ruff check --no-cache reputation tests benchmarks
"${CEG_PYTHON:-../context/.venv/bin/python}" -m ruff format --check --no-cache reputation tests benchmarks
PYTHONDONTWRITEBYTECODE=1 "${CEG_PYTHON:-../context/.venv/bin/python}" benchmarks/benchmark_reputation.py --smoke

cd "$repository_dir/ceg/ai"
PYTHONDONTWRITEBYTECODE=1 "${CEG_PYTHON:-../context/.venv/bin/python}" -m pytest -p no:cacheprovider
MYPYPATH=.:../core:../ontology:../provenance:../context:../evidence:../models:../graph:../reasoning:../reasoning/symbolic:../reasoning/probabilistic:../reasoning/argumentation:../retrieval:../novelty:../validation \
  "${CEG_PYTHON:-../context/.venv/bin/python}" -m mypy --explicit-package-bases \
  --cache-dir=/tmp/ceg-ai-mypy ai tests
"${CEG_PYTHON:-../context/.venv/bin/python}" -m ruff check --no-cache ai tests benchmarks
"${CEG_PYTHON:-../context/.venv/bin/python}" -m ruff format --check --no-cache ai tests benchmarks
PYTHONDONTWRITEBYTECODE=1 "${CEG_PYTHON:-../context/.venv/bin/python}" benchmarks/benchmark_ai.py --smoke

cd "$repository_dir/ceg/api"
PYTHONDONTWRITEBYTECODE=1 "${CEG_PYTHON:-../context/.venv/bin/python}" -m pytest -p no:cacheprovider
MYPYPATH=.:../core "${CEG_PYTHON:-../context/.venv/bin/python}" -m mypy --explicit-package-bases \
  --cache-dir=/tmp/ceg-api-mypy api tests benchmarks
"${CEG_PYTHON:-../context/.venv/bin/python}" -m ruff check --no-cache api tests benchmarks
"${CEG_PYTHON:-../context/.venv/bin/python}" -m ruff format --check --no-cache api tests benchmarks
PYTHONDONTWRITEBYTECODE=1 "${CEG_PYTHON:-../context/.venv/bin/python}" benchmarks/benchmark_api.py --smoke

cd "$repository_dir/ceg/security"
PYTHONDONTWRITEBYTECODE=1 "${CEG_PYTHON:-../context/.venv/bin/python}" -m pytest -p no:cacheprovider
MYPYPATH=.:../core "${CEG_PYTHON:-../context/.venv/bin/python}" -m mypy --explicit-package-bases \
  --cache-dir=/tmp/ceg-security-mypy security tests benchmarks
"${CEG_PYTHON:-../context/.venv/bin/python}" -m ruff check --no-cache security tests benchmarks
"${CEG_PYTHON:-../context/.venv/bin/python}" -m ruff format --check --no-cache security tests benchmarks
PYTHONDONTWRITEBYTECODE=1 "${CEG_PYTHON:-../context/.venv/bin/python}" benchmarks/benchmark_security.py --smoke

cd "$repository_dir/ceg/economics"
PYTHONDONTWRITEBYTECODE=1 "${CEG_PYTHON:-../context/.venv/bin/python}" -m pytest -p no:cacheprovider
MYPYPATH=.:../core:../ontology:../provenance:../context:../evidence:../models:../graph:../reasoning:../reasoning/symbolic:../reasoning/probabilistic:../reasoning/argumentation:../retrieval:../novelty:../validation:../reputation \
  "${CEG_PYTHON:-../context/.venv/bin/python}" -m mypy --explicit-package-bases \
  --cache-dir=/tmp/ceg-economics-mypy economics tests benchmarks
"${CEG_PYTHON:-../context/.venv/bin/python}" -m ruff check --no-cache economics tests benchmarks
"${CEG_PYTHON:-../context/.venv/bin/python}" -m ruff format --check --no-cache economics tests benchmarks
PYTHONDONTWRITEBYTECODE=1 "${CEG_PYTHON:-../context/.venv/bin/python}" benchmarks/benchmark_economics.py --smoke

cd "$repository_dir/ceg/governance"
PYTHONDONTWRITEBYTECODE=1 "${CEG_PYTHON:-../context/.venv/bin/python}" -m pytest -p no:cacheprovider
MYPYPATH=.:../core:../ontology:../provenance:../context:../evidence:../models:../graph:../reasoning:../reasoning/symbolic:../reasoning/probabilistic:../reasoning/argumentation:../retrieval:../novelty:../validation:../reputation:../economics \
  "${CEG_PYTHON:-../context/.venv/bin/python}" -m mypy --explicit-package-bases \
  --cache-dir=/tmp/ceg-governance-mypy governance tests benchmarks
"${CEG_PYTHON:-../context/.venv/bin/python}" -m ruff check --no-cache governance tests benchmarks
"${CEG_PYTHON:-../context/.venv/bin/python}" -m ruff format --check --no-cache governance tests benchmarks
PYTHONDONTWRITEBYTECODE=1 "${CEG_PYTHON:-../context/.venv/bin/python}" benchmarks/benchmark_governance.py --smoke

cd "$repository_dir"
PYTHONPATH=.:ceg/core:ceg/ontology:ceg/provenance:ceg/context:ceg/evidence:ceg/models:ceg/graph:ceg/storage:ceg/reasoning:ceg/reasoning/symbolic:ceg/reasoning/probabilistic:ceg/reasoning/argumentation:ceg/retrieval:ceg/novelty:ceg/validation:ceg/reputation:ceg/ai:ceg/api:ceg/security:ceg/economics:ceg/governance \
  "${CEG_PYTHON:-ceg/context/.venv/bin/python}" -m pytest -p no:cacheprovider \
  tests/integration tests/benchmarks tests/ux
MYPYPATH=.:ceg/core:ceg/ontology:ceg/provenance:ceg/context:ceg/evidence:ceg/models:ceg/graph:ceg/storage:ceg/reasoning:ceg/reasoning/symbolic:ceg/reasoning/probabilistic:ceg/reasoning/argumentation:ceg/retrieval:ceg/novelty:ceg/validation \
  "${CEG_PYTHON:-ceg/context/.venv/bin/python}" -m mypy --python-version 3.10 \
  --explicit-package-bases \
  --cache-dir=/tmp/ceg-benchmarks-mypy \
  benchmarks tests/benchmarks ceg/__init__.py ceg/dataset.py ceg/errors.py \
  ceg/workbench.py ceg/community examples scripts/bootstrap.py tests/ux \
  simulations/knowledgefi/panel_risk.py tests/integration/test_knowledgefi.py tests/integration/test_community_panel.py
"${CEG_PYTHON:-ceg/context/.venv/bin/python}" -m ruff check --no-cache \
  benchmarks ceg/__init__.py ceg/dataset.py ceg/errors.py ceg/workbench.py ceg/community \
  examples scripts/bootstrap.py simulations/knowledgefi/panel_risk.py \
  tests/integration tests/benchmarks tests/ux
"${CEG_PYTHON:-ceg/context/.venv/bin/python}" -m ruff format --check --no-cache \
  benchmarks ceg/__init__.py ceg/dataset.py ceg/errors.py ceg/workbench.py ceg/community \
  examples scripts/bootstrap.py simulations/knowledgefi/panel_risk.py \
  tests/integration tests/benchmarks tests/ux

"${CEG_PYTHON:-ceg/context/.venv/bin/python}" simulations/knowledgefi/panel_risk.py
