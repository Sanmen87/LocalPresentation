from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from sqlalchemy import JSON, ForeignKey, Integer, LargeBinary, String, create_engine, event, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

from app.core import write_json


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


class Base(DeclarativeBase):
    pass


class Project(Base):
    __tablename__ = "projects"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid4()))
    brief: Mapped[dict] = mapped_column(JSON)
    presentation: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    storyboard: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    template_snapshot: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    style_profile: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    revision: Mapped[int] = mapped_column(Integer, default=1)
    deleted_at: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[str] = mapped_column(String, default=now)
    updated_at: Mapped[str] = mapped_column(String, default=now)


class Run(Base):
    __tablename__ = "runs"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid4()))
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"), index=True)
    status: Mapped[str] = mapped_column(String, default="queued")
    stage: Mapped[str] = mapped_column(String, default="outline")
    progress: Mapped[int] = mapped_column(Integer, default=0)
    sequence: Mapped[int] = mapped_column(Integer, default=1)
    input: Mapped[dict] = mapped_column(JSON)
    provider: Mapped[str] = mapped_column(String)
    model: Mapped[str] = mapped_column(String, default="")
    artifacts: Mapped[dict] = mapped_column(JSON, default=dict)
    attempts: Mapped[dict] = mapped_column(JSON, default=dict)
    error: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[str] = mapped_column(String, default=now)
    updated_at: Mapped[str] = mapped_column(String, default=now)


class ImageAsset(Base):
    __tablename__ = "image_assets"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid4()))
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"), index=True)
    name: Mapped[str] = mapped_column(String)
    media_type: Mapped[str] = mapped_column(String)
    width: Mapped[int] = mapped_column(Integer)
    height: Mapped[int] = mapped_column(Integer)
    byte_size: Mapped[int] = mapped_column(Integer)
    sha256: Mapped[str] = mapped_column(String)
    created_at: Mapped[str] = mapped_column(String, default=now)


class ImageTask(Base):
    __tablename__='image_tasks'
    id:Mapped[str]=mapped_column(String,primary_key=True,default=lambda:str(uuid4()))
    project_id:Mapped[str]=mapped_column(ForeignKey('projects.id'),index=True)
    project_revision:Mapped[int]=mapped_column(Integer)
    status:Mapped[str]=mapped_column(String,default='queued')
    stage:Mapped[str]=mapped_column(String,default='prepare')
    progress:Mapped[int]=mapped_column(Integer,default=0)
    provider:Mapped[str]=mapped_column(String)
    input:Mapped[dict]=mapped_column(JSON)
    artifacts:Mapped[dict]=mapped_column(JSON,default=dict)
    result:Mapped[dict|None]=mapped_column(JSON,nullable=True)
    error:Mapped[str|None]=mapped_column(String,nullable=True)
    sequence:Mapped[int]=mapped_column(Integer,default=1)
    attempts:Mapped[int]=mapped_column(Integer,default=0)
    created_at:Mapped[str]=mapped_column(String,default=now)
    updated_at:Mapped[str]=mapped_column(String,default=now)


def image_task_data(row):
    completed=len(row.result.get('variants') or [row.result]) if row.result else 0
    requested=row.input.get('parameters',{}).get('variant_count',1)
    return {**{key:getattr(row,key) for key in ('id','project_id','project_revision','status','stage','progress','provider','result','error','sequence','attempts','created_at','updated_at')}, 'remote_unconfirmed': bool(row.artifacts.get('remote_unconfirmed')), 'completed_variants':completed, 'requested_variants':requested}


class ProjectFile(Base):
    __tablename__ = 'project_files'
    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid4()))
    project_id: Mapped[str] = mapped_column(ForeignKey('projects.id'), index=True)
    name: Mapped[str] = mapped_column(String)
    role: Mapped[str] = mapped_column(String)
    media_type: Mapped[str] = mapped_column(String)
    original: Mapped[bytes] = mapped_column(LargeBinary)
    byte_size: Mapped[int] = mapped_column(Integer)
    sha256: Mapped[str] = mapped_column(String)
    extracted: Mapped[dict] = mapped_column(JSON)
    settings: Mapped[dict] = mapped_column(JSON, default=dict)
    analysis: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[str] = mapped_column(String, default=now)


class PendingFilePurge(Base):
    __tablename__ = 'pending_file_purges'
    id: Mapped[str] = mapped_column(String, primary_key=True)
    project_id: Mapped[str] = mapped_column(String)


def asset_data(asset: ImageAsset) -> dict:
    return {key: getattr(asset, key) for key in ("id", "project_id", "name", "media_type", "width", "height", "byte_size", "created_at")}


class FontAsset(Base):
    __tablename__ = "font_assets"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"), index=True)
    name: Mapped[str] = mapped_column(String)
    family: Mapped[str] = mapped_column(String)
    byte_size: Mapped[int] = mapped_column(Integer)
    sha256: Mapped[str] = mapped_column(String)
    created_at: Mapped[str] = mapped_column(String, default=now)


class PendingPurge(Base):
    __tablename__ = "pending_purges"
    project_id: Mapped[str] = mapped_column(String, primary_key=True)
    created_at: Mapped[str] = mapped_column(String, default=now)


class DesignTemplate(Base):
    __tablename__ = "design_templates"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str] = mapped_column(String)
    description: Mapped[str] = mapped_column(String, default="")
    category: Mapped[str] = mapped_column(String, default='personal')
    builtin_key: Mapped[str | None] = mapped_column(String, nullable=True)
    spec: Mapped[dict] = mapped_column(JSON)
    fonts: Mapped[dict] = mapped_column(JSON, default=dict)
    revision: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[str] = mapped_column(String, default=now)


class PendingTemplatePurge(Base):
    __tablename__ = "pending_template_purges"
    template_id: Mapped[str] = mapped_column(String, primary_key=True)
    created_at: Mapped[str] = mapped_column(String, default=now)


def font_data(asset: FontAsset) -> dict:
    return {key: getattr(asset, key) for key in ("id", "project_id", "name", "family", "byte_size", "created_at")}


def project_data(project: Project) -> dict:
    return {**{key: getattr(project, key) for key in ("id", "brief", "presentation", "revision", "created_at", "updated_at", "deleted_at")},
            "template_name": project.template_snapshot.get("name") if project.template_snapshot else None,
            'style_profile': project.style_profile, 'storyboard': project.storyboard}


def run_data(run: Run) -> dict:
    return {**{key: getattr(run, key) for key in ("id", "project_id", "status", "stage", "progress", "sequence", "provider", "model", "attempts", "error", "created_at", "updated_at")},
            'workflow': run.artifacts.get('workflow', 'legacy'),
            'has_visual': bool(run.artifacts.get('visual_version')),
            'has_composition': run.artifacts.get('composition_version') in ('2.0','2.1','2.2'),
            'has_deck_director':bool(run.artifacts.get('deck_director_version')),
            'has_visual_assets':bool(run.artifacts.get('visual_assets_version')),
            "completed_slides": len((run.artifacts.get("outline") or run.artifacts.get("outline_partial") or {}).get("slides", [])),
            'has_planning': bool(run.artifacts.get('planning_version')), 'plan_ready': 'plan' in run.artifacts,
            'planned_slide_count': run.artifacts.get('plan', {}).get('slide_count'),
            'analyzed_chunks': run.artifacts.get('planning_partial', {}).get('analyzed', 0)}


class Store:
    def __init__(self, directory: Path):
        self.directory = directory.resolve()
        self.directory.mkdir(parents=True, exist_ok=True)
        self.engine = create_engine(f"sqlite:///{(self.directory / 'studio.sqlite3').as_posix()}", connect_args={"check_same_thread": False, "timeout": 15})

        @event.listens_for(self.engine, "connect")
        def pragmas(connection, _):
            connection.execute("PRAGMA foreign_keys=ON")
            connection.execute("PRAGMA journal_mode=WAL")
            connection.execute("PRAGMA synchronous=FULL")

        self.session = sessionmaker(self.engine, expire_on_commit=False)

    def migrate(self):
        from alembic import command
        from alembic.config import Config

        config = Config()
        config.set_main_option("script_location", str(Path(__file__).resolve().parent / "migrations"))
        with self.engine.begin() as connection:
            config.attributes["connection"] = connection
            command.upgrade(config, "head")

    def project_dir(self, project_id: str) -> Path:
        from uuid import UUID
        return self.directory / "projects" / str(UUID(project_id))

    def mirror(self, project_id: str):
        with self.session() as session:
            project = session.get(Project, project_id)
            if project is None:
                return
            folder = self.project_dir(project_id)
            write_json(folder / "project.json", project_data(project))
            write_json(folder / "brief.json", project.brief)
            write_json(folder / "template.json", project.template_snapshot)
            write_json(folder / 'style-profile.json', project.style_profile)
            write_json(folder / 'storyboard.json', project.storyboard)
            if project.presentation:
                write_json(folder / "presentation.json", project.presentation)
            assets = [asset_data(asset) for asset in session.scalars(select(ImageAsset).where(ImageAsset.project_id == project_id))]
            if assets:
                write_json(folder / "assets" / "images" / "index.json", assets)
            fonts = [font_data(asset) for asset in session.scalars(select(FontAsset).where(FontAsset.project_id == project_id))]
            if fonts:
                write_json(folder / "assets" / "fonts" / "index.json", fonts)
            for run in session.scalars(select(Run).where(Run.project_id == project_id)):
                write_json(folder / "runs" / run.id / "state.json", {**run_data(run), "input": run.input})
                for stage, artifact in run.artifacts.items():
                    write_json(folder / "runs" / run.id / f"{stage}.json", artifact)

    def recover(self):
        self.finish_purges()
        from app.documents import DocumentStore
        DocumentStore(self).purge()
        from app.templates import TemplateStore
        TemplateStore(self).recover()
        with self.session.begin() as session:
            for run in session.scalars(select(Run).where(Run.status.in_(["running", "queued"]))):
                run.status = "interrupted"
                run.error = "Application stopped. Resume from the saved checkpoint."
                run.sequence += 1
                run.updated_at = now()
            for task in session.scalars(select(ImageTask).where(ImageTask.status.in_(['queued', 'running']))):
                task.status = 'interrupted'
                task.error = 'Application stopped. Resume the saved image checkpoint.'
                task.sequence += 1
                task.updated_at = now()
                if task.provider == 'comfyui' and task.artifacts.get('prompt_id') and (not task.result or task.artifacts.get('image_variants_version')):
                    task.artifacts = {**task.artifacts, 'remote_unconfirmed': True}
        with self.session() as session:
            ids = list(session.scalars(select(Project.id)))
        for project_id in ids:
            self.mirror(project_id)
            with self.session() as session: DocumentStore(self).mirror(session, project_id)
            with self.session() as session:
                for task in session.scalars(select(ImageTask).where(ImageTask.project_id == project_id)):
                    write_json(self.project_dir(project_id) / 'image-tasks' / f'{task.id}.json', {**image_task_data(task), 'input': task.input, 'artifacts': task.artifacts})

    def finish_purges(self, project_id: str | None = None) -> bool:
        import logging
        import shutil
        with self.session() as session:
            query = select(PendingPurge.project_id)
            ids = list(session.scalars(query.where(PendingPurge.project_id == project_id) if project_id else query))
        success = True
        for pid in ids:
            try:
                folder = self.project_dir(pid)
                root_path = self.directory / "projects"
                root = root_path.resolve()
                # Resolve and check the final absolute target before recursive deletion.
                if root_path.is_symlink() or root.parent != self.directory or folder.is_symlink() or folder.resolve().parent != root or folder.resolve().name != pid:
                    raise OSError("Project directory escapes the data root")
                if folder.exists():
                    shutil.rmtree(folder)
                with self.session.begin() as session:
                    tombstone = session.get(PendingPurge, pid)
                    if tombstone:
                        session.delete(tombstone)
            except OSError:
                logging.getLogger(__name__).exception("project_file_cleanup_pending project=%s", pid)
                success = False
        return success
