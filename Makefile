PYTHON ?= python3
DATA ?= local/data
WORK ?= local/work
ARGS ?=
export PYTHONPATH := $(CURDIR):$(PYTHONPATH)
export OPENBLAS_NUM_THREADS := 1
export OMP_NUM_THREADS := 1
export PYTHONDONTWRITEBYTECODE := 1

.PHONY: native test smoke paper check map correctness findings q1 q2 q3 q4 q5 q6 all
native:
	sh environment/build_native.sh
test: native
	$(PYTHON) -m tests.roundtrip
	$(PYTHON) -m tests.typed_codecs
	$(PYTHON) -m tests.sensor_fixture
smoke: native
ifeq ($(wildcard data/manifest.csv data/streams.json results/raw/q1/programs),)
	@echo "Code-only smoke test with generated ROS messages"
	$(PYTHON) -m tests.sensor_fixture
else
	$(PYTHON) -m tests.smoke --data "$(DATA)" --work "$(WORK)" $(ARGS)
endif
paper:
	$(PYTHON) results/scripts/make_values.py
	$(PYTHON) results/scripts/make_tables.py
	$(PYTHON) results/scripts/make_figures.py
map:
	$(PYTHON) results/scripts/make_map.py
check: paper
	$(PYTHON) results/check_paper.py
q1_dir = q1_sizes
q2_dir = q2_reads
q3_dir = q3_new_sensors
q4_dir = q4_cost
q5_dir = q5_vehicle
q6_dir = q6_boundaries
findings_dir = findings
correctness_dir = correctness
q1 q2 q3 q4 q5 q6 findings correctness: native
	$(PYTHON) -m experiments.$($@_dir).run --data "$(DATA)" --work "$(WORK)" $(ARGS)
all: test smoke paper correctness findings q1 q2 q3 q4 q5 q6
	$(PYTHON) results/check_paper.py
