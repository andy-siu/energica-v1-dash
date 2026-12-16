# Analysis tooling and patch builder for the VT3 V1 dashboard images (see docs/patch-format.md).
#
# The stock images are read from ENERGICA_FIRMWARE (see tools/s19img.py); they are not stored here.

VENV   ?= .venv
PYTHON := $(abspath $(VENV))/bin/python

.PHONY: help setup check roundtrip disasm build clean

help:
	@echo "make setup      create $(VENV) with capstone"
	@echo "make check      load both images and report their segments"
	@echo "make roundtrip  write the 2023 image back out and compare segments"
	@echo "make disasm A=new:2e49c:20   disassemble (image:hexaddr:count)"
	@echo "make build      transplant chrono into the 2023 image (refuses while references are unresolved)"
	@echo "make clean      remove caches and build output"

$(PYTHON):
	python3 -m venv $(VENV)
	$(abspath $(VENV))/bin/pip install capstone

setup: $(PYTHON)

check: $(PYTHON)
	cd tools && $(PYTHON) -c "import s19img as s; \
	[print(k, [(hex(a), len(d)) for a, d in s.load(p)]) for k, p in s.PATHS.items()]"

roundtrip: $(PYTHON)
	mkdir -p build
	cd tools && $(PYTHON) -c "import s19img as s, s19write as w; \
	segs = s.load(s.PATHS['new']); w.write('../build/roundtrip.s19', segs, 0x20A14); \
	print('segments equal:', s.load('../build/roundtrip.s19') == segs)"

disasm: $(PYTHON)
	@test -n "$(A)" || { echo "usage: make disasm A=new:2e49c:20"; exit 1; }
	cd tools && $(PYTHON) d.py $(A)

# Writes build/patched.s19 only when every reference is resolved. Today it is not:
# the report in build/rewrites.txt lists what is missing.
build: $(PYTHON)
	mkdir -p build
	cd tools && $(PYTHON) build.py ../build/patched.s19 --report ../build/rewrites.txt

clean:
	rm -rf build tools/__pycache__
