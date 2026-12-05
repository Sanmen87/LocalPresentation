import type { ReactNode } from 'react'
import type { Element } from '../types'
import { effectLayout } from '../features/photoFrameLayout'

export function PhotoFrameContent({ element, children }: { element: Element; children: ReactNode }) {
  const layout = effectLayout(element)
  return <>{layout.layers.filter(l => l.back).map((layer,i) => <span className={`effect-layer effect-${layer.kind}`} key={`back-${i}`} style={layer.style} aria-hidden="true"/>)}<div className="image-content" style={layout.inner}>{children}</div>{layout.layers.filter(l => !l.back).map((layer,i) => <span className={`effect-layer effect-${layer.kind}`} key={`front-${i}`} style={layer.style} aria-hidden="true"/>)}{layout.caption && <div className="effect-caption" style={layout.captionStyle}>{layout.caption}</div>}</>
}
