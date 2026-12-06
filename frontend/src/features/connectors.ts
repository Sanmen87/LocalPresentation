import type { Element } from '../types'

export function connectorPoints(edge: Element, elements: Element[]) {
  const a = elements.find(e => e.id === edge.connector_from), b = elements.find(e => e.id === edge.connector_to)
  if (!a || !b) return ''
  const dx = b.x + b.width / 2 - a.x - a.width / 2, dy = b.y + b.height / 2 - a.y - a.height / 2
  if ([a,b].some(n => n.effects?.rotation)) {
    function boundary(n: Element, vx: number, vy: number) {
      const angle = (n.effects?.rotation || 0) * Math.PI / 180
      const lx = vx * Math.cos(angle) + vy * Math.sin(angle), ly = -vx * Math.sin(angle) + vy * Math.cos(angle)
      const scale = Math.min(lx ? n.width / (2 * Math.abs(lx)) : Infinity, ly ? n.height / (2 * Math.abs(ly)) : Infinity)
      if (!Number.isFinite(scale)) return [n.x + n.width / 2,n.y + n.height / 2]
      return [Number((n.x+n.width/2+scale*(lx*Math.cos(angle)-ly*Math.sin(angle))).toFixed(6)),Number((n.y+n.height/2+scale*(lx*Math.sin(angle)+ly*Math.cos(angle))).toFixed(6))]
    }
    const [x1,y1] = boundary(a,dx,dy), [x2,y2] = boundary(b,-dx,-dy)
    if (Math.abs(dx) >= Math.abs(dy)) { const mid = (x1+x2)/2; return `${x1},${y1} ${mid},${y1} ${mid},${y2} ${x2},${y2}` }
    const mid = (y1+y2)/2; return `${x1},${y1} ${x1},${mid} ${x2},${mid} ${x2},${y2}`
  }
  if (Math.abs(dx) >= Math.abs(dy)) {
    const x1 = dx >= 0 ? a.x + a.width : a.x, y1 = a.y + a.height / 2
    const x2 = dx >= 0 ? b.x : b.x + b.width, y2 = b.y + b.height / 2, mid = (x1 + x2) / 2
    return `${x1},${y1} ${mid},${y1} ${mid},${y2} ${x2},${y2}`
  }
  const left = edge.connector_anchor === 'left'
  const x1 = left ? a.x : a.x + a.width / 2, y1 = dy >= 0 ? a.y + a.height : a.y
  const x2 = left ? b.x : b.x + b.width / 2, y2 = dy >= 0 ? b.y : b.y + b.height, mid = (y1 + y2) / 2
  return `${x1},${y1} ${x1},${mid} ${x2},${mid} ${x2},${y2}`
}

export function removeConnected(elements: Element[], id: string) {
  return elements.filter(e => e.id !== id && e.connector_from !== id && e.connector_to !== id)
}
