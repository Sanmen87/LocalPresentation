import type { Element, ImageAsset, ImageMedia } from '../types'

export function mediaPatch(asset: ImageAsset, previous?: Element): Partial<Element> {
  if (asset.source?.image_media) return {image_media:asset.source.image_media}
  if (asset.alpha?.has_transparency&&asset.alpha.transparent_pixels>0&&asset.alpha.visible_fraction<.995) return {image_media:{version:'1.0',kind:'isolated_object',purpose:'transparent_cutout',alpha:asset.alpha,asset_sha256:asset.sha256,overlap_policy:'no_visible_text_overlap'}}
  return previous?.image_media ? {image_media:null} : {}
}

export const mediaKinds:ImageMedia['kind'][]=['rectangular','supporting','full_bleed','isolated_object','background']
