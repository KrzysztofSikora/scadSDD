.PHONY: setup build validate test lint typecheck render view all clean release releases process-check scale-check \
	rifle-build rifle-validate rifle-render rifle-all rifle-clean rifle-view \
	rifle-release rifle-releases \
	planter-variants planter-build planter-validate planter-render planter-all \
	planter-clean planter-view planter-release planter-releases \
	pipe-cover-build pipe-cover-validate pipe-cover-render pipe-cover-all \
	pipe-cover-release pipe-cover-releases pipe-cover-clean \
	moss-build moss-validate moss-render moss-all moss-release moss-releases moss-openscad moss-clean \
	rosette-build rosette-validate rosette-render rosette-all rosette-release rosette-releases rosette-openscad rosette-clean \
	lid-build lid-validate lid-render lid-all lid-release lid-releases lid-clean \
	aqua-build aqua-validate aqua-render aqua-all aqua-release aqua-releases aqua-clean \
	filter-build filter-validate filter-render filter-all filter-release filter-releases filter-clean \
	wave-build wave-validate wave-render wave-all wave-release wave-releases wave-clean

VENV_PYTHON := .venv/bin/python
VENV_PYTEST := .venv/bin/pytest
VENV_RUFF := .venv/bin/ruff
VENV_MYPY := .venv/bin/mypy

setup:
	bash scripts/setup.sh

build:
	bash scripts/build.sh

validate:
	bash scripts/validate.sh

test:
	$(VENV_PYTEST) tests/ -v

lint:
	$(VENV_RUFF) check src tests

typecheck:
	$(VENV_MYPY) src

render:
	bash scripts/render.sh

view:
	bash scripts/view.sh

all:
	$(VENV_PYTHON) -m cad_project.cli all

clean:
	bash scripts/clean.sh

# Process checks (see .claude/commands/change-request.md): YAML mirrors in
# sync + requirements ledgers verified. Exit != 0 = stop and ask the user.
process-check:
	$(VENV_PYTHON) tools/spec_sync.py bracket --check
	$(VENV_PYTHON) tools/spec_sync.py rifle-mount --check
	$(VENV_PYTHON) tools/spec_sync.py planter --check
	$(VENV_PYTHON) tools/spec_sync.py pipe-cover --check
	$(VENV_PYTHON) tools/spec_sync.py moss-pole-planter --check
	$(VENV_PYTHON) tools/spec_sync.py pipe-rosette --check
	$(VENV_PYTHON) tools/spec_sync.py vase-lid --check
	$(VENV_PYTHON) tools/spec_sync.py aquarium-lid --check
	$(VENV_PYTHON) tools/spec_sync.py vase-filter --check
	$(VENV_PYTHON) tools/spec_sync.py flower-wave-vase --check
	$(VENV_PYTHON) tools/check_requirements.py planter
	$(VENV_PYTHON) tools/check_requirements.py pipe-cover
	$(VENV_PYTHON) tools/check_requirements.py moss-pole-planter
	$(VENV_PYTHON) tools/check_requirements.py pipe-rosette
	$(VENV_PYTHON) tools/check_requirements.py vase-lid
	$(VENV_PYTHON) tools/check_requirements.py aquarium-lid
	$(VENV_PYTHON) tools/check_requirements.py vase-filter
	$(VENV_PYTHON) tools/check_requirements.py flower-wave-vase
	$(VENV_PYTHON) tools/check_print_scale.py --lint

# Allowed slicer scale: make scale-check MODEL=planter SCALE=21.95
scale-check:
	$(VENV_PYTHON) tools/check_print_scale.py $(MODEL) $(if $(SCALE),--scale $(SCALE),)

# Frozen, versioned archive: output/releases/v<spec_version>/ (see src/cad_project/releases.py)
release:
	$(VENV_PYTHON) -m cad_project.cli release

releases:
	$(VENV_PYTHON) -m cad_project.cli releases

# --- Magnetic rifle barrel mount (independent second model) -----------------

rifle-build:
	$(VENV_PYTHON) -m cad_project.rifle_mount.cli build

rifle-validate:
	$(VENV_PYTHON) -m cad_project.rifle_mount.cli validate

rifle-render:
	$(VENV_PYTHON) -m cad_project.rifle_mount.cli render

rifle-all:
	$(VENV_PYTHON) -m cad_project.rifle_mount.cli all

rifle-clean:
	$(VENV_PYTHON) -m cad_project.rifle_mount.cli clean

rifle-view:
	bash scripts/view.sh output/rifle-mount/step/base.step output/rifle-mount/step/arm.step

rifle-release:
	$(VENV_PYTHON) -m cad_project.rifle_mount.cli release

rifle-releases:
	$(VENV_PYTHON) -m cad_project.rifle_mount.cli releases

# --- Self-watering planter (generic system, one build per variant) ----------
# Usage: make planter-all VARIANT=medium   (variants: make planter-variants)

VARIANT ?= medium

planter-variants:
	$(VENV_PYTHON) -m cad_project.planter.cli variants

planter-build:
	$(VENV_PYTHON) -m cad_project.planter.cli build --variant $(VARIANT)

planter-validate:
	$(VENV_PYTHON) -m cad_project.planter.cli validate --variant $(VARIANT)

planter-render:
	$(VENV_PYTHON) -m cad_project.planter.cli render --variant $(VARIANT)

planter-all:
	$(VENV_PYTHON) -m cad_project.planter.cli all --variant $(VARIANT)

planter-clean:
	$(VENV_PYTHON) -m cad_project.planter.cli clean --variant $(VARIANT)

planter-view:
	bash scripts/view.sh output/planter/$(VARIANT)/step/reservoir.step output/planter/$(VARIANT)/step/insert.step

planter-release:
	$(VENV_PYTHON) -m cad_project.planter.cli release --variant $(VARIANT)

planter-releases:
	$(VENV_PYTHON) -m cad_project.planter.cli releases

# Pipe cover (split rosette) — output/pipe-cover/
pipe-cover-build pipe-cover-validate pipe-cover-render pipe-cover-all pipe-cover-release pipe-cover-releases pipe-cover-clean:
	$(VENV_PYTHON) -m cad_project.pipe_cover.cli $(subst pipe-cover-,,$@)

# Moss-pole planter (screw-together moss pole + pot) — output/moss-pole-planter/
moss-build moss-validate moss-render moss-all moss-release moss-releases moss-openscad moss-clean:
	$(VENV_PYTHON) -m cad_project.moss_pole_planter.cli $(subst moss-,,$@)

# Pipe rosette (split, snap-fit, MakerWorld) — output/pipe-rosette/
rosette-build rosette-validate rosette-render rosette-all rosette-release rosette-releases rosette-openscad rosette-clean:
	$(VENV_PYTHON) -m cad_project.pipe_rosette.cli $(subst rosette-,,$@)

# Vase lid (ring + collar, plexi from below) — output/vase-lid/
lid-build lid-validate lid-render lid-all lid-release lid-releases lid-clean:
	$(VENV_PYTHON) -m cad_project.vase_lid.cli $(subst lid-,,$@)

# Modular aquarium lid (base + GU10 hood, bayonet) — output/aquarium-lid/
aqua-build aqua-validate aqua-render aqua-all aqua-release aqua-releases aqua-clean:
	$(VENV_PYTHON) -m cad_project.aquarium_lid.cli $(subst aqua-,,$@)

# Air-driven mini filter for the vase (stacked wall column) — output/vase-filter/
filter-build filter-validate filter-render filter-all filter-release filter-releases filter-clean:
	$(VENV_PYTHON) -m cad_project.vase_filter.cli $(subst filter-,,$@)

# Wavy twisted vase "Fala Kwiatu" (one part) — output/flower-wave-vase/
wave-build wave-validate wave-render wave-all wave-release wave-releases wave-clean:
	$(VENV_PYTHON) -m cad_project.flower_wave_vase.cli $(subst wave-,,$@)
