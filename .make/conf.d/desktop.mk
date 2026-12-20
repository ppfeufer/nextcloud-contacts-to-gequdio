.PHONY: desktop-deps
desktop-deps: check-python-venv
	@python -m pip install --upgrade pip
	@python -m pip install -e ".[development]"

.PHONY: desktop-icon
desktop-icon:
	@mkdir -p nextcloud_contacts_to_gequdio/desktop_app/resources
	@if command -v rsvg-convert >/dev/null 2>&1; then \
		rsvg-convert -w 256 -h 256 \
			nextcloud_contacts_to_gequdio/desktop_app/resources/appicon.svg \
			-o nextcloud_contacts_to_gequdio/desktop_app/resources/appicon.png; \
	elif command -v magick >/dev/null 2>&1; then \
		magick -background none \
			nextcloud_contacts_to_gequdio/desktop_app/resources/appicon.svg \
			-resize 256x256 \
			nextcloud_contacts_to_gequdio/desktop_app/resources/appicon.png; \
	elif command -v convert >/dev/null 2>&1; then \
		convert -background none \
			nextcloud_contacts_to_gequdio/desktop_app/resources/appicon.svg \
			-resize 256x256 \
			nextcloud_contacts_to_gequdio/desktop_app/resources/appicon.png; \
	else \
		echo "An SVG-to-PNG converter is required: install rsvg-convert, ImageMagick, or GraphicsMagick."; \
		exit 1; \
	fi

.PHONY: l10n-pot
l10n-pot:
	@python3 nextcloud_contacts_to_gequdio/desktop_app/scripts/l10n.py pot

.PHONY: l10n-add
l10n-add:
	@if [ -z "$(lang)" ]; then echo "Usage: make l10n-add lang=de_DE"; exit 1; fi
	@python3 nextcloud_contacts_to_gequdio/desktop_app/scripts/l10n.py add "$(lang)"

.PHONY: l10n-update
l10n-update: l10n-pot
	@python3 nextcloud_contacts_to_gequdio/desktop_app/scripts/l10n.py update

.PHONY: l10n-compile
l10n-compile:
	@if ! command -v msgfmt >/dev/null 2>&1; then \
		echo "msgfmt is required to compile PO catalogs. Install gettext tools."; \
		exit 1; \
	fi
	@while IFS= read -r -d '' po_file; do \
		mo_file="$${po_file%.po}.mo"; \
		echo "Compiling $$po_file -> $$mo_file"; \
		msgfmt --check --output-file="$$mo_file" "$$po_file"; \
	done < <(find nextcloud_contacts_to_gequdio/desktop_app/l10n -type f -name '*.po' -print0)

.PHONY: desktop
desktop: desktop-deps desktop-icon
	@mkdir -p dist
	@if [ "$$(uname -s)" = "Linux" ]; then \
		mkdir -p build/linux/pyinstaller build/linux/dist; \
		separator=:; \
		pyinstaller --clean --noconfirm --onefile --windowed \
			--name NextcloudContactsToGequdio \
			--distpath build/linux/dist \
			--workpath build/linux/pyinstaller \
			--specpath build/linux/pyinstaller \
			--icon "$$(pwd)/nextcloud_contacts_to_gequdio/desktop_app/resources/appicon.ico" \
			--add-data "$$(pwd)/nextcloud_contacts_to_gequdio/desktop_app/resources/appicon.png$${separator}nextcloud_contacts_to_gequdio/desktop_app/resources" \
			--add-data "$$(pwd)/nextcloud_contacts_to_gequdio/desktop_app/resources/flags$${separator}nextcloud_contacts_to_gequdio/desktop_app/resources/flags" \
			--add-data "$$(pwd)/CHANGELOG.md$${separator}." \
			--add-data "$$(pwd)/nextcloud_contacts_to_gequdio/desktop_app/l10n$${separator}nextcloud_contacts_to_gequdio/desktop_app/l10n" \
			--hidden-import PySide6.QtCore \
			--hidden-import PySide6.QtGui \
			--hidden-import PySide6.QtWidgets \
			--hidden-import babel \
			--collect-all babel \
			nextcloud_contacts_to_gequdio/desktop_app/desktop.py; \
	else \
		mkdir -p build/windows/pyinstaller build/windows/dist; \
		separator=';'; \
		pyinstaller --clean --noconfirm --onefile --windowed \
			--name NextcloudContactsToGequdio \
			--distpath build/windows/dist \
			--workpath build/windows/pyinstaller \
			--specpath build/windows/pyinstaller \
			--icon "$$(pwd)/nextcloud_contacts_to_gequdio/desktop_app/resources/appicon.ico" \
			--add-data "$$(pwd)/nextcloud_contacts_to_gequdio/desktop_app/resources/appicon.png$${separator}nextcloud_contacts_to_gequdio/desktop_app/resources" \
			--add-data "$$(pwd)/nextcloud_contacts_to_gequdio/desktop_app/resources/flags$${separator}nextcloud_contacts_to_gequdio/desktop_app/resources/flags" \
			--add-data "$$(pwd)/CHANGELOG.md$${separator}." \
			--add-data "$$(pwd)/nextcloud_contacts_to_gequdio/desktop_app/l10n$${separator}nextcloud_contacts_to_gequdio/desktop_app/l10n" \
			--hidden-import PySide6.QtCore \
			--hidden-import PySide6.QtGui \
			--hidden-import PySide6.QtWidgets \
			nextcloud_contacts_to_gequdio/desktop_app/desktop.py; \
	fi

.PHONY: desktop-linux
desktop-linux: desktop desktop-icon
	@if [ "$$(uname -s)" != "Linux" ]; then echo "desktop-linux must run on Linux"; exit 1; fi
	@rm -rf build/linux/AppDir
	@mkdir -p build/linux/AppDir/usr/bin build/linux/AppDir/usr/share/applications
	@mkdir -p build/linux/AppDir/usr/share/icons/hicolor/256x256/apps
	@mkdir -p build/linux/AppDir/usr/share/metainfo
	@cp build/linux/dist/NextcloudContactsToGequdio build/linux/AppDir/usr/bin/
	@cp nextcloud_contacts_to_gequdio/desktop_app/resources/appicon.png build/linux/AppDir/nextcloud-contacts-to-gequdio.png
	@cp nextcloud_contacts_to_gequdio/desktop_app/resources/appicon.png build/linux/AppDir/usr/share/icons/hicolor/256x256/apps/nextcloud-contacts-to-gequdio.png
	@cp nextcloud_contacts_to_gequdio/desktop_app/resources/appicon.png build/linux/AppDir/.DirIcon
	@printf '%s\n' \
		'[Desktop Entry]' \
		'Type=Application' \
		'Name=Nextcloud Contacts to GEQUDIO' \
		'Exec=NextcloudContactsToGequdio' \
		'Icon=nextcloud-contacts-to-gequdio' \
		'StartupWMClass=NextcloudContactsToGequdio' \
		'X-AppImage-Name=Nextcloud Contacts to GEQUDIO' \
		'X-AppImage-Version=__VERSION__' \
		'X-AppImage-UpdateInformation=gh-releases-zsync|ppfeufer|nextcloud-contacts-to-gequdio|latest|*.AppImage.zsync' \
		'Categories=Utility;' \
		> build/linux/AppDir/usr/share/applications/nextcloud-contacts-to-gequdio.desktop
	@version=$$(python3 -c 'import re; print(re.search(r"__version__ = \"([^\"]+)\"", open("nextcloud_contacts_to_gequdio/__init__.py").read()).group(1))'); \
	sed -i "s|__VERSION__|$$version|" build/linux/AppDir/usr/share/applications/nextcloud-contacts-to-gequdio.desktop
	@ln -sf usr/share/applications/nextcloud-contacts-to-gequdio.desktop build/linux/AppDir/nextcloud-contacts-to-gequdio.desktop
	@printf '%s\n' '#!/bin/sh' 'HERE="$$(dirname "$$(readlink -f "$$0")")"' 'exec "$$HERE/usr/bin/NextcloudContactsToGequdio" "$$@"' > build/linux/AppDir/AppRun
	@chmod +x build/linux/AppDir/AppRun
	@python3 nextcloud_contacts_to_gequdio/desktop_app/scripts/create_appstream.py
	@mkdir -p build/linux/tools
	@if ! command -v mksquashfs >/dev/null 2>&1; then \
		echo "mksquashfs is required to create the AppImage"; exit 1; \
	fi
	@if [ ! -x build/linux/tools/runtime-x86_64 ]; then \
		curl -L --fail --retry 3 \
			"https://github.com/AppImage/type2-runtime/releases/download/continuous/runtime-x86_64" \
			-o build/linux/tools/runtime-x86_64; \
		chmod +x build/linux/tools/runtime-x86_64; \
	fi
	@rm -f build/linux/rootfs.squashfs dist/NextcloudContactsToGequdio.AppImage
	@mksquashfs build/linux/AppDir build/linux/rootfs.squashfs \
		-comp gzip -noappend -root-owned -all-root
	@cat build/linux/tools/runtime-x86_64 build/linux/rootfs.squashfs \
		> dist/NextcloudContactsToGequdio.AppImage
	@rm -f build/linux/rootfs.squashfs
	@chmod +x dist/NextcloudContactsToGequdio.AppImage
	@if command -v zsyncmake >/dev/null 2>&1; then \
		rm -f dist/NextcloudContactsToGequdio.AppImage.zsync; \
		zsyncmake -e -u "NextcloudContactsToGequdio.AppImage" \
			-o dist/NextcloudContactsToGequdio.AppImage.zsync \
			dist/NextcloudContactsToGequdio.AppImage; \
	else \
		echo "zsyncmake not found; AppImage updates will not include a zsync file"; \
	fi

.PHONY: desktop-windows-wine
desktop-windows-wine: desktop-icon
	@if [ "$$(uname -s)" != "Linux" ]; then echo "desktop-windows-wine requires Linux with Wine"; exit 1; fi
	@python3 nextcloud_contacts_to_gequdio/desktop_app/scripts/build_windows_desktop.py

.PHONY: desktop-windows
desktop-windows:
	@if [ "$$(uname -s)" = "Linux" ]; then \
		$(MAKE) desktop-windows-wine; \
	else \
		$(MAKE) desktop; \
		cp build/windows/dist/NextcloudContactsToGequdio.exe dist/NextcloudContactsToGequdio.exe; \
	fi

.PHONY: help
help::
	@echo "  $(TEXT_UNDERLINE)Desktop Application:$(TEXT_UNDERLINE_END)"
	@echo "    desktop                     Build a Qt6 desktop executable for the current OS"
	@echo "    desktop-icon                Convert the SVG application icon to a 256px PNG"
	@echo "    desktop-windows             Build the Windows Qt6 executable"
	@echo "    desktop-windows-wine        Build Windows Qt6 executable on Linux using Wine"
	@echo "    desktop-linux               Build the Linux Qt6 AppImage"
	@echo "    l10n-pot                    Generate the desktop gettext POT template"
	@echo "    l10n-add lang=<locale>      Add a new language PO file"
	@echo "    l10n-update                 Update all existing PO files from the POT template"
	@echo "    l10n-compile                Compile all PO files to MO catalogs"
	@echo ""
