.DEFAULT_GOAL := help
.PHONY: help run diagnose test test-extra test-all
PYTHON ?= /home/usr/venvs/midi/bin/python
NODE ?= /mnt/c/Program Files/nodejs/node.exe
export PYTHONDONTWRITEBYTECODE := 1
# Frozen phase-3/phase-4 code imports `pipeline` and the vendored packages as top-level names.
export PYTHONPATH := $(CURDIR)/phase4_emotion/emotion/vendor:$(CURDIR)/phase4_emotion/emotion_r2/vendor:$(CURDIR)/phase3_pipeline:$(PYTHONPATH)
export NUMBA_CACHE_DIR := $(CURDIR)/phase4_emotion/emotion_r2/scratch/task_g_numba
export XDG_CACHE_HOME := $(CURDIR)/phase4_emotion/emotion_r2/scratch/task_g_xdg

help:
	@echo "run ARGS='--song aespa-attitude'; diagnose ARGS='--song aespa-attitude --start 0 --end 20'; test; test-extra; test-all"

run:
	$(PYTHON) -m phase3_pipeline.pipeline run $(ARGS)

diagnose:
	$(PYTHON) -m phase3_pipeline.pipeline diagnose $(ARGS)

# The same five suites as before the 2026-12-08 reorganisation: 144 + 17 + 22 + 2 + 40 = 225
# (round 2 was 37 before Task K and its 15 tests were removed on 2026-12-08).
test:
	@mkdir -p "$(NUMBA_CACHE_DIR)" "$(XDG_CACHE_HOME)"
	$(PYTHON) -B -m unittest discover -s phase3_pipeline/tests -v
	$(PYTHON) -B -m unittest discover -s phase4_emotion/emotion -p 'test_*.py' -v
	$(PYTHON) -B -m unittest discover -s phase4_emotion/emotion_r2 -p 'test_*.py' -v
	$(PYTHON) -B -m unittest discover -s phase3_pipeline/frontend -p 'test_*.py' -v
	"$(NODE)" --test phase3_pipeline/frontend/test.mjs phase3_pipeline/frontend/test_summaries.mjs phase3_pipeline/frontend/test_emotion.mjs phase3_pipeline/frontend/test_music.mjs

# Suites that were never part of `make test` (display 6, audio-host worker 5, rhythm player 1).
test-extra:
	$(PYTHON) -B -m unittest discover -s phase4_emotion/emotion_r2/display -p 'test_*.py' -v
	"$(NODE)" --test phase2_onion/instrumental_audio_host/worker.test.mjs
	"$(NODE)" phase2_onion/scripts/rhythm_layers/test_player.cjs

test-all: test test-extra
