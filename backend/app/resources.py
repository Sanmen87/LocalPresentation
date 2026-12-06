import asyncio
import logging
import time
from uuid import uuid4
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
        self.observations=[]

    @asynccontextmanager
    async def lease(self, provider: TextProvider, owner_job: str | None = None):
        async with self.lock:
            if self.before_lease:
                await self.before_lease(owner_job)
            self.active_provider = provider.name
            self.release_warning = None
            started=time.perf_counter()
            management=dict(getattr(provider,'management',{}))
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
                    self.observations.append(dict(lease_id=str(uuid4()),provider=provider.name,owner_job=owner_job,seconds=round(time.perf_counter()-started,3),
                        image_provider_id=getattr(provider,'provider_id',None),endpoint=getattr(provider,'url',None),
                        unload_verified=getattr(provider,'unload_verified',None),release_report=getattr(provider,'release_report',None),
                        model_management={k:v-management.get(k,0) for k,v in getattr(provider,'management',{}).items()} or None,
                        ram_available_bytes=psutil.virtual_memory().available))
                    self.observations=self.observations[-512:]

    def preflight(self,minimum_available=512*1024**2):
        value=psutil.virtual_memory()
        if value.available<minimum_available:raise ValueError('Insufficient available system RAM for the next local inference stage; checkpoints retained. Free memory before resume.')
        return dict(available_bytes=value.available,minimum_bytes=minimum_available,source='psutil',estimate=True)

    def snapshot(self):
        memory = psutil.virtual_memory()
        return {"cpu_percent": psutil.cpu_percent(), "ram_total_bytes": memory.total, "ram_used_bytes": memory.used,
                "ram_percent": memory.percent, "active_provider": self.active_provider, "release_warning": self.release_warning,
                "gpu": self.gpu, "gpu_note": "ComfyUI measurements are cached; image admission uses an estimated memory budget"}
