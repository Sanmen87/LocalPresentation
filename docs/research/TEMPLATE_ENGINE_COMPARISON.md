# Template engine comparison

SlideForge's typed layout/schema files are a useful architectural reference for a catalog of predictable, validated components. Importing its whole application also introduces services and persistence unrelated to this local SQLite application. Presenton templates and GrapesJS components have different contracts and need explicit IR adapters.

For this change, catalog entries produce ordinary validated text/shape/image elements. They are editable with the existing controls, share undo/redo and export, and cannot inject HTML, scripts or external URLs. Multi-element presets are inserted as a single history action; adding a preset must respect the 30-element slide limit. This is original implementation of a general pattern, not copied layout code.

Future template POCs should compare geometry preservation, font fallback, supported blocks and migrations before allowing arbitrary HTML. [Pinned sources](OPEN_SOURCE_AUDIT.md).
