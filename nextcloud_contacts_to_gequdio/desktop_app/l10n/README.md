# Desktop application translations

Translation source files live below this directory:

```text
l10n/
  nextcloud_contacts_to_gequdio_desktop.pot
  de/
    LC_MESSAGES/
      nextcloud_contacts_to_gequdio_desktop.po
      nextcloud_contacts_to_gequdio_desktop.mo
```

Generate the POT and add a locale from the project root:

```bash
make l10n-pot
make l10n-add lang=de_DE
```
