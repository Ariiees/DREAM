SHELL := /bin/bash
TARGETS := native test smoke review-smoke q1 q2 q3 q4 q5 q6 findings correctness all-public
.PHONY: $(TARGETS) image
.DEFAULT_GOAL := test

ifneq ($(DREAM_DOCKER),1)
DREAM_IMAGE ?= dream-review:$(shell git rev-parse --short HEAD)
export DREAM_IMAGE RECORDING DEVICE OUT JOBS ARGS ARCHIVES RAW
image:
	@set -eo pipefail; git archive HEAD | docker build --build-arg DREAM_COMMIT=$$(git rev-parse HEAD) -t "$(DREAM_IMAGE)" -f environment/Dockerfile -
$(TARGETS):
	@bin/review $@
else
DREAM_DATA ?= /data
DREAM_WORK ?= /work
DREAM_OUTPUT ?= $(DREAM_WORK)/reproduction
export DREAM_OUTPUT
export PYTHONPATH := $(CURDIR):$(PYTHONPATH)
export OPENBLAS_NUM_THREADS := 1
export OMP_NUM_THREADS := 1
export PYTHONDONTWRITEBYTECODE := 1
PYTHON := python3 -B
native:
	sh environment/build_native.sh
test: native
	@set -e; for name in layers receipt_inventory map_coverage roundtrip selective typed_codecs sensor_fixture; do $(PYTHON) -m tests.$$name; done
review-smoke: native
	$(PYTHON) -m tests.review_smoke --data "$(DREAM_DATA)" --work "$(DREAM_WORK)"
smoke: native
	$(PYTHON) -m tests.smoke --data "$(DREAM_DATA)" --work "$(DREAM_WORK)"
q1_dir = q1_size
q2_dir = q2_reads
q3_dir = q3_sensors
q4_dir = q4_vehicle
q5_dir = q5_cost
q6_dir = q6_boundaries
findings_dir = findings
correctness_dir = correctness
q1_args = --jobs $(or $(JOBS),1) $(if $(ARCHIVES),--archive-root "$(ARCHIVES)")
q2_args = $(if $(DEVICE),--device "$(DEVICE)") $(if $(ARCHIVES),--archives "$(ARCHIVES)")
q6_args = $(if $(DEVICE),--device "$(DEVICE)")
q4_args = $(if $(strip $(RECORDING)),,--from-receipts)
q4_display = $(if $(strip $(RECORDING) $(ARGS)),,bash environment/review-paper.sh fig8 --raw)
q1 q2 q3 q4 q5 q6 findings correctness: native
	$(PYTHON) -m evaluation.$($@_dir).run --data "$(DREAM_DATA)" --work "$(DREAM_WORK)" $(if $(RECORDING),--recording "$(RECORDING)") $(if $(OUT),--out "$(OUT)") $($@_args) $(ARGS)
	$($@_display)
all-public:
	sh environment/public.sh
endif

# These targets need no recordings, no network access and no native compilation.
FIGURES := $(addprefix fig,1 2 3 4 5 6 7 8 9)
TABLES := $(addprefix table,1 2 3 4 5 6 7)
PAPER_TARGETS := check-paper check check-strict paper-values displays $(FIGURES) $(TABLES)
.PHONY: $(PAPER_TARGETS) paper
ifneq ($(DREAM_DOCKER),1)
DREAM_OUTPUT ?= $(CURDIR)/.build/review
endif
export DREAM_OUTPUT
ifeq ($(PAPER_DOCKER):$(DREAM_DOCKER),1:)
$(PAPER_TARGETS) paper:
	@bin/review $@
else
$(PAPER_TARGETS) paper:
	@bash environment/review-paper.sh $@ $(if $(filter 1,$(RAW)),--raw)
endif
