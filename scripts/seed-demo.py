"""Create a persistent six-slide demo without GPU or model services."""
import asyncio
import json
from pathlib import Path

from app.core import Settings
from app.db import Project, Run, Store
from app.pipeline import Pipeline
from app.schemas import Brief


async def main():
    settings = Settings(provider="mock")
    store = Store(settings.data_dir)
    store.migrate()
    # Do not recover existing tasks: another local server may be running.
    brief = Brief.model_validate_json((Path(__file__).resolve().parents[1] / "examples/demo/brief.json").read_text(encoding="utf-8"))
    with store.session.begin() as session:
        project = Project(brief=brief.model_dump(mode="json"))
        session.add(project)
        session.flush()
        project_id = project.id
    pipeline = Pipeline(store, settings)
    run_id = pipeline.start(project_id)
    await asyncio.gather(*pipeline.tasks.values())
    with store.session() as session:
        assert session.get(Run, run_id).status == "completed"
    print(json.dumps({"project_id": project_id, "provider": "mock", "url": f"http://127.0.0.1:5173/#{project_id}"}))
    store.engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
