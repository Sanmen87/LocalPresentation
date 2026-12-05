# Demo materials

`brief.json` is the same six-slide brief used by the demo button. `reference.svg` is original programmatic vector artwork and a visual reference, not a generated image. `style_profile.json` documents its palette and typography.

The built-in renderer is `backend/app/renderers/deck.html.j2`, with native IR geometry from `backend/app/presentation.py` and the semantic layout modules. These original demo fixtures are separate from the application's reusable template library and supported reference-upload workflow; running the seed script does not import external reference material.

Generate a real local project with `python scripts/seed-demo.py` from the repository root after installing the backend. The script always uses mock and never downloads models. Generated IR and HTML are retained in the project's data folder.
