#!/bin/sh
set -eu
export PYTHONDONTWRITEBYTECODE=1

repository_dir=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)

cd "$repository_dir/ceg/core"
.venv/bin/python -m pytest -p no:cacheprovider
.venv/bin/python -m mypy --explicit-package-bases \
  --cache-dir=/tmp/ceg-core-mypy core/
.venv/bin/python -m ruff check --no-cache core/ tests/
.venv/bin/python -m ruff format --check --no-cache core/ tests/

cd "$repository_dir/ceg/ontology"
.venv/bin/python -m pytest -p no:cacheprovider
MYPYPATH=.:tests:../core .venv/bin/python -m mypy --explicit-package-bases \
  --cache-dir=/tmp/ceg-ontology-mypy ontology
.venv/bin/python -m ruff check --no-cache ontology tests
.venv/bin/python -m ruff format --check --no-cache ontology tests

cd "$repository_dir/ceg/provenance"
.venv/bin/python -m pytest -p no:cacheprovider
MYPYPATH=.:tests:../core .venv/bin/python -m mypy --explicit-package-bases \
  --cache-dir=/tmp/ceg-provenance-mypy provenance tests
.venv/bin/python -m ruff check --no-cache provenance tests
.venv/bin/python -m ruff format --check --no-cache provenance tests

cd "$repository_dir/ceg/context"
.venv/bin/python -m pytest -p no:cacheprovider
MYPYPATH=.:tests:../core:../ontology .venv/bin/python -m mypy --explicit-package-bases \
  --cache-dir=/tmp/ceg-context-mypy context tests
.venv/bin/python -m ruff check --no-cache context tests
.venv/bin/python -m ruff format --check --no-cache context tests

cd "$repository_dir/ceg/evidence"
.venv/bin/python -m pytest -p no:cacheprovider
MYPYPATH=.:tests:../core .venv/bin/python -m mypy --explicit-package-bases \
  --cache-dir=/tmp/ceg-evidence-mypy evidence tests
.venv/bin/python -m ruff check --no-cache evidence tests
.venv/bin/python -m ruff format --check --no-cache evidence tests

cd "$repository_dir/ceg/models"
../context/.venv/bin/python -m pytest -p no:cacheprovider
MYPYPATH=.:tests:../core:../ontology:../context:../graph:../retrieval:../evidence:../models:../provenance:../reasoning:../reasoning/symbolic:../reasoning/probabilistic:../reasoning/argumentation ../context/.venv/bin/python -m mypy --explicit-package-bases \
  --cache-dir=/tmp/ceg-models-mypy models tests
../context/.venv/bin/python -m ruff check --no-cache models tests
../context/.venv/bin/python -m ruff format --check --no-cache models tests

cd "$repository_dir/ceg/graph"
../context/.venv/bin/python -m pytest -p no:cacheprovider
MYPYPATH=.:tests:../core:../ontology ../context/.venv/bin/python -m mypy --explicit-package-bases \
  --cache-dir=/tmp/ceg-graph-mypy graph tests
../context/.venv/bin/python -m ruff check --no-cache graph tests
../context/.venv/bin/python -m ruff format --check --no-cache graph tests

cd "$repository_dir/ceg/retrieval"
../context/.venv/bin/python -m pytest -p no:cacheprovider
MYPYPATH=.:tests:../core:../ontology:../graph ../context/.venv/bin/python -m mypy --explicit-package-bases \
  --cache-dir=/tmp/ceg-retrieval-mypy retrieval tests
../context/.venv/bin/python -m ruff check --no-cache retrieval tests
../context/.venv/bin/python -m ruff format --check --no-cache retrieval tests

cd "$repository_dir/ceg/storage"
../context/.venv/bin/python -m pytest -p no:cacheprovider
MYPYPATH=.:tests:../core ../context/.venv/bin/python -m mypy --explicit-package-bases \
  --cache-dir=/tmp/ceg-storage-mypy storage tests
../context/.venv/bin/python -m ruff check --no-cache storage tests
../context/.venv/bin/python -m ruff format --check --no-cache storage tests

cd "$repository_dir/ceg/reasoning"
../context/.venv/bin/python -m pytest -p no:cacheprovider
MYPYPATH=.:tests:../core:../ontology:../graph:../context:../evidence:../models:../provenance:symbolic:probabilistic:argumentation \
  ../context/.venv/bin/python -m mypy --explicit-package-bases \
  --cache-dir=/tmp/ceg-reasoning-mypy \
  reasoning symbolic/symbolic probabilistic/probabilistic \
  argumentation/argumentation tests symbolic/tests probabilistic/tests \
  argumentation/tests
../context/.venv/bin/python -m ruff check --no-cache \
  reasoning symbolic probabilistic argumentation tests conftest.py benchmarks
../context/.venv/bin/python -m ruff format --check --no-cache \
  reasoning symbolic probabilistic argumentation tests conftest.py benchmarks

cd "$repository_dir/ceg/novelty"
PYTHONDONTWRITEBYTECODE=1 ../context/.venv/bin/python -m pytest -p no:cacheprovider
MYPYPATH=.:tests:../core:../ontology:../context:../graph:../retrieval:../evidence:../models:../provenance:../reasoning:../reasoning/symbolic:../reasoning/probabilistic:../reasoning/argumentation ../context/.venv/bin/python -m mypy --explicit-package-bases \
  --cache-dir=/tmp/ceg-novelty-mypy novelty tests
../context/.venv/bin/python -m ruff check --no-cache novelty tests
../context/.venv/bin/python -m ruff format --check --no-cache novelty tests

cd "$repository_dir/ceg/validation"
PYTHONDONTWRITEBYTECODE=1 ../context/.venv/bin/python -m pytest -p no:cacheprovider
MYPYPATH=.:tests:../core:../ontology:../provenance:../context:../evidence:../models:../graph:../reasoning:../reasoning/symbolic:../reasoning/probabilistic:../reasoning/argumentation:../retrieval:../novelty \
  ../context/.venv/bin/python -m mypy --explicit-package-bases \
  --cache-dir=/tmp/ceg-validation-mypy validation tests
../context/.venv/bin/python -m ruff check --no-cache validation tests benchmarks
../context/.venv/bin/python -m ruff format --check --no-cache validation tests benchmarks
PYTHONDONTWRITEBYTECODE=1 ../context/.venv/bin/python benchmarks/benchmark_validation.py --smoke

cd "$repository_dir/ceg/reputation"
PYTHONDONTWRITEBYTECODE=1 ../context/.venv/bin/python -m pytest -p no:cacheprovider
MYPYPATH=.:../core:../ontology:../provenance:../context:../evidence:../models:../graph:../reasoning:../reasoning/symbolic:../reasoning/probabilistic:../reasoning/argumentation:../retrieval:../novelty:../validation \
  ../context/.venv/bin/python -m mypy --explicit-package-bases \
  --cache-dir=/tmp/ceg-reputation-mypy reputation tests
../context/.venv/bin/python -m ruff check --no-cache reputation tests benchmarks
../context/.venv/bin/python -m ruff format --check --no-cache reputation tests benchmarks
PYTHONDONTWRITEBYTECODE=1 ../context/.venv/bin/python benchmarks/benchmark_reputation.py --smoke

cd "$repository_dir/ceg/ai"
PYTHONDONTWRITEBYTECODE=1 ../context/.venv/bin/python -m pytest -p no:cacheprovider
MYPYPATH=.:../core:../ontology:../provenance:../context:../evidence:../models:../graph:../reasoning:../reasoning/symbolic:../reasoning/probabilistic:../reasoning/argumentation:../retrieval:../novelty:../validation \
  ../context/.venv/bin/python -m mypy --explicit-package-bases \
  --cache-dir=/tmp/ceg-ai-mypy ai tests
../context/.venv/bin/python -m ruff check --no-cache ai tests benchmarks
../context/.venv/bin/python -m ruff format --check --no-cache ai tests benchmarks
PYTHONDONTWRITEBYTECODE=1 ../context/.venv/bin/python benchmarks/benchmark_ai.py --smoke

cd "$repository_dir/ceg/api"
PYTHONDONTWRITEBYTECODE=1 ../context/.venv/bin/python -m pytest -p no:cacheprovider
MYPYPATH=.:../core ../context/.venv/bin/python -m mypy --explicit-package-bases \
  --cache-dir=/tmp/ceg-api-mypy api tests benchmarks
../context/.venv/bin/python -m ruff check --no-cache api tests benchmarks
../context/.venv/bin/python -m ruff format --check --no-cache api tests benchmarks
PYTHONDONTWRITEBYTECODE=1 ../context/.venv/bin/python benchmarks/benchmark_api.py --smoke

cd "$repository_dir/ceg/security"
PYTHONDONTWRITEBYTECODE=1 ../context/.venv/bin/python -m pytest -p no:cacheprovider
MYPYPATH=.:../core ../context/.venv/bin/python -m mypy --explicit-package-bases \
  --cache-dir=/tmp/ceg-security-mypy security tests benchmarks
../context/.venv/bin/python -m ruff check --no-cache security tests benchmarks
../context/.venv/bin/python -m ruff format --check --no-cache security tests benchmarks
PYTHONDONTWRITEBYTECODE=1 ../context/.venv/bin/python benchmarks/benchmark_security.py --smoke

cd "$repository_dir/ceg/economics"
PYTHONDONTWRITEBYTECODE=1 ../context/.venv/bin/python -m pytest -p no:cacheprovider
MYPYPATH=.:../core:../ontology:../provenance:../context:../evidence:../models:../graph:../reasoning:../reasoning/symbolic:../reasoning/probabilistic:../reasoning/argumentation:../retrieval:../novelty:../validation:../reputation \
  ../context/.venv/bin/python -m mypy --explicit-package-bases \
  --cache-dir=/tmp/ceg-economics-mypy economics tests benchmarks
../context/.venv/bin/python -m ruff check --no-cache economics tests benchmarks
../context/.venv/bin/python -m ruff format --check --no-cache economics tests benchmarks
PYTHONDONTWRITEBYTECODE=1 ../context/.venv/bin/python benchmarks/benchmark_economics.py --smoke

cd "$repository_dir/ceg/governance"
PYTHONDONTWRITEBYTECODE=1 ../context/.venv/bin/python -m pytest -p no:cacheprovider
MYPYPATH=.:../core:../ontology:../provenance:../context:../evidence:../models:../graph:../reasoning:../reasoning/symbolic:../reasoning/probabilistic:../reasoning/argumentation:../retrieval:../novelty:../validation:../reputation:../economics \
  ../context/.venv/bin/python -m mypy --explicit-package-bases \
  --cache-dir=/tmp/ceg-governance-mypy governance tests benchmarks
../context/.venv/bin/python -m ruff check --no-cache governance tests benchmarks
../context/.venv/bin/python -m ruff format --check --no-cache governance tests benchmarks
PYTHONDONTWRITEBYTECODE=1 ../context/.venv/bin/python benchmarks/benchmark_governance.py --smoke

cd "$repository_dir"
PYTHONPATH=.:ceg/core:ceg/ontology:ceg/provenance:ceg/context:ceg/evidence:ceg/models:ceg/graph:ceg/storage:ceg/reasoning:ceg/reasoning/symbolic:ceg/reasoning/probabilistic:ceg/reasoning/argumentation:ceg/retrieval:ceg/novelty:ceg/validation:ceg/reputation:ceg/ai:ceg/api:ceg/security:ceg/economics:ceg/governance \
  ceg/context/.venv/bin/python -m pytest -p no:cacheprovider \
  tests/integration tests/benchmarks tests/ux
MYPYPATH=.:ceg/core:ceg/ontology:ceg/provenance:ceg/context:ceg/evidence:ceg/models:ceg/graph:ceg/storage:ceg/reasoning:ceg/reasoning/symbolic:ceg/reasoning/probabilistic:ceg/reasoning/argumentation:ceg/retrieval:ceg/novelty \
  ceg/context/.venv/bin/python -m mypy --python-version 3.10 \
  --explicit-package-bases \
  --cache-dir=/tmp/ceg-benchmarks-mypy \
  benchmarks tests/benchmarks ceg/__init__.py ceg/dataset.py ceg/errors.py \
  ceg/workbench.py examples scripts/bootstrap.py tests/ux
ceg/context/.venv/bin/python -m ruff check --no-cache \
  benchmarks ceg/__init__.py ceg/dataset.py ceg/errors.py ceg/workbench.py \
  examples scripts/bootstrap.py \
  tests/integration tests/benchmarks tests/ux
ceg/context/.venv/bin/python -m ruff format --check --no-cache \
  benchmarks ceg/__init__.py ceg/dataset.py ceg/errors.py ceg/workbench.py \
  examples scripts/bootstrap.py \
  tests/integration tests/benchmarks tests/ux
