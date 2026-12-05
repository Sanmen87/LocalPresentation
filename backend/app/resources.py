import asyncio
import logging
from contextlib import asynccontextmanager

import psutil

from app.providers.text import TextProvider

log = logging.getLogger(__name__)


class ResourceManager:
    """One physical provider group at a time, including local image workflows."""
    def __init__(self):
        self.lock = asyncio.Lock()
        self.active_provider: str | None = None
        self.release_warning: str | None = None
        self.gpu: dict | None = None
        self.before_lease = None

    @asynccontextmanager
    async def lease(self, provider: TextProvider, owner_job: str | None = None):
        async with self.lock:
            if self.before_lease:
                await self.before_lease(owner_job)
            self.active_provider = provider.name
            self.release_warning = None
            try:
                yield
            finally:
                # Shield the cleanup from the task cancellation used by the orchestrator.
                release = asyncio.create_task(provider.release())
                try:
                    await asyncio.wait_for(asyncio.shield(release), timeout=12)
                    if getattr(provider, "unload_verified", None) is False:
                        self.release_warning = f"{provider.name} model unload was not verified; physical VRAM release is unknown"
                except (Exception, asyncio.CancelledError):
                    self.release_warning = "Model unload could not be verified; physical VRAM release is unknown"
                    release.cancel()
                    await asyncio.gather(release, return_exceptions=True)
                    log.warning(self.release_warning)
                finally:
                    self.active_provider = None

    def snapshot(self):
        memory = psutil.virtual_memory()
        return {"cpu_percent": psutil.cpu_percent(), "ram_total_bytes": memory.total, "ram_used_bytes": memory.used,
                "ram_percent": memory.percent, "active_provider": self.active_provider, "release_warning": self.release_warning,
                "gpu": self.gpu, "gpu_note": "ComfyUI measurements are cached; image admission uses an estimated memory budget"}
