# Makefile fragment for development tasks

.PHONY: dev-install
dev-install: check-python-venv
	@echo "Installing $(TEXT_BOLD)$(GENERAL__APPNAME_VERBOSE)$(TEXT_BOLD_END) for development…"
	@pip install -e .[development]

.PHONY: readme-requirements
readme-requirements:
	@/usr/bin/env python3 .make/update_readme_requirements.py

.PHONY: readme-changelog
readme-changelog:
	@/usr/bin/env python3 .make/update_readme_changelog.py

.PHONY: help
help::
	@echo "  $(TEXT_UNDERLINE)Development:$(TEXT_UNDERLINE_END)"
	@echo "    dev-install                 Install the application in development mode."
	@echo "    readme-changelog            Update README.md with the latest released changelog section"
	@echo "    readme-requirements         Update README.md requirements from pyproject.toml"
	@echo ""
