"""Read-only project raster library, including unapplied and partial variants."""
from sqlalchemy import select
from app.db import ImageAsset,ImageTask,asset_data

def project_images(session,project_id):
    assets=list(session.scalars(select(ImageAsset).where(ImageAsset.project_id==project_id).order_by(ImageAsset.created_at.desc()).limit(128)))
    sources={};owned={a.id for a in assets}
    # A project can hold at most 128 immutable rasters. Filter empty/failed jobs
    # before the limit so old successful batches survive long failure histories.
    tasks=session.scalars(select(ImageTask).where(ImageTask.project_id==project_id,ImageTask.result['asset']['id'].as_string().is_not(None)).order_by(ImageTask.created_at.desc()).limit(128))
    for task in tasks:
        result=task.result or {}
        for variant in result.get('variants') or [result]:
            asset=variant.get('asset') or {};patch=variant.get('patch') or {};aid=asset.get('id')
            if aid in owned and aid not in sources:
                sources[aid]={'task_id':task.id,'slide_id':result.get('slide_id'),'element_id':result.get('element_id'),
                    'prompt':patch.get('image_prompt',''),'image_generation':patch.get('image_generation'),'ai':patch.get('ai'),'mock':task.provider=='mock'}
    return [{**asset_data(a),'source':sources.get(a.id)} for a in assets]
