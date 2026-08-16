#!/bin/sh
set -eu

repository_dir=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)

cd "$repository_dir/ceg/core"
.venv/bin/python -m pytest -p no:cacheprovider
.venv/bin/python -m mypy --cache-dir=/tmp/ceg-core-mypy core/
.venv/bin/python -m ruff check --no-cache core/ tests/
.venv/bin/python -m ruff format --check --no-cache core/ tests/

cd "$repository_dir/ceg/ontology"
.venv/bin/python -m pytest -p no:cacheprovider
MYPYPATH=../core .venv/bin/python -m mypy \
  --cache-dir=/tmp/ceg-ontology-mypy ontology
.venv/bin/python -m ruff check --no-cache ontology tests
.venv/bin/python -m ruff format --check --no-cache ontology tests

cd "$repository_dir/ceg/provenance"
.venv/bin/python -m pytest -p no:cacheprovider
MYPYPATH=../core .venv/bin/python -m mypy \
  --cache-dir=/tmp/ceg-provenance-mypy provenance tests
.venv/bin/python -m ruff check --no-cache provenance tests
.venv/bin/python -m ruff format --check --no-cache provenance tests

cd "$repository_dir/ceg/context"
.venv/bin/python -m pytest -p no:cacheprovider
MYPYPATH=../core:../ontology .venv/bin/python -m mypy \
  --cache-dir=/tmp/ceg-context-mypy context tests
.venv/bin/python -m ruff check --no-cache context tests
.venv/bin/python -m ruff format --check --no-cache context tests

cd "$repository_dir/ceg/evidence"
.venv/bin/python -m pytest -p no:cacheprovider
MYPYPATH=../core .venv/bin/python -m mypy \
  --cache-dir=/tmp/ceg-evidence-mypy evidence tests
.venv/bin/python -m ruff check --no-cache evidence tests
.venv/bin/python -m ruff format --check --no-cache evidence tests

cd "$repository_dir/ceg/models"
../context/.venv/bin/python -m pytest -p no:cacheprovider
MYPYPATH=../core:../ontology:../context ../context/.venv/bin/python -m mypy \
  --cache-dir=/tmp/ceg-models-mypy models tests
../context/.venv/bin/python -m ruff check --no-cache models tests
../context/.venv/bin/python -m ruff format --check --no-cache models tests

cd "$repository_dir/ceg/graph"
../context/.venv/bin/python -m pytest -p no:cacheprovider
MYPYPATH=../core:../ontology ../context/.venv/bin/python -m mypy \
  --cache-dir=/tmp/ceg-graph-mypy graph tests
../context/.venv/bin/python -m ruff check --no-cache graph tests
../context/.venv/bin/python -m ruff format --check --no-cache graph tests

cd "$repository_dir/ceg/storage"
../context/.venv/bin/python -m pytest -p no:cacheprovider
MYPYPATH=../core ../context/.venv/bin/python -m mypy \
  --cache-dir=/tmp/ceg-storage-mypy storage tests
../context/.venv/bin/python -m ruff check --no-cache storage tests
../context/.venv/bin/python -m ruff format --check --no-cache storage tests

cd "$repository_dir"
PYTHONPATH=ceg/core:ceg/ontology:ceg/provenance:ceg/context:ceg/evidence:ceg/models:ceg/graph:ceg/storage \
  ceg/context/.venv/bin/python -m pytest -p no:cacheprovider \
  tests/integration/test_completed_modules.py
ceg/context/.venv/bin/python -m ruff check --no-cache tests/integration
ceg/context/.venv/bin/python -m ruff format --check --no-cache tests/integration
