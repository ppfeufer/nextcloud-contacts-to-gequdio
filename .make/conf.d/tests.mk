
PHONY: coverage.xml
coverage: check-python-venv
	@echo "Running tests under coverage for $(TEXT_BOLD)$(GENERAL__APPNAME_VERBOSE)$(TEXT_BOLD_END)…"
	@export QT_QPA_PLATFORM=offscreen; \
	coverage run -m pytest --ignore=tests nextcloud_contacts_to_gequdio; \
	coverage xml -o coverage.xml; \
	coverage html -d htmlcov; \
	coverage report -m

# Build test
.PHONY: build-test
build-test: check-python-venv
	@echo "Building the package…"
	@$(PYTHON__EXECUTABLE) -m build

# Help
.PHONY: help
help::
	@echo "  $(TEXT_UNDERLINE)Tests:$(TEXT_UNDERLINE_END)"
	@echo "    build-test                  Build the package for testing"
	@echo "    coverage                    Run tests and create a coverage report"
