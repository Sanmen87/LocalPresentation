import type { Element, Theme } from '../types'

// Every preset produces ordinary IR elements. No alternate HTML document is stored.
export const blockKinds = ['heading', 'paragraph', 'list', 'quote', 'stat', 'columns', 'cards', 'divider', 'rectangle'] as const
export type BlockKind = typeof blockKinds[number]
export const blockCost = (kind: BlockKind) => kind === 'cards' ? 6 : kind === 'columns' || kind === 'quote' || kind === 'stat' ? 2 : 1

export function createBlock(kind: BlockKind, theme: Theme, labels: Record<BlockKind, string>, body: string): Element[] {
  const text = (value: string, x = 72, y = 280, width = 600, height = 120, font_size = 28): Element => ({
    id: crypto.randomUUID(), kind: 'text', role: 'body', x, y, width, height, z_index: 10, text: value,
    font_size, color: theme.foreground, fill: theme.surface, weight: 400, radius: 0,
  })
  const shape = (x: number, y: number, width: number, height: number, fill = theme.surface): Element => ({
    ...text('', x, y, width, height), kind: 'shape', role: 'decoration', z_index: 8, fill, radius: 16,
  })
  switch (kind) {
    case 'heading': return [{ ...text(labels.heading, 72, 240, 1100, 90, 48), weight: 700 }]
    case 'paragraph': return [text(body)]
    case 'list': return [text(`• ${body}\n• ${labels.paragraph}\n• ${labels.heading}`, 72, 280, 1000, 200)]
    case 'quote': return [shape(72, 260, 8, 160, theme.accent), { ...text(`“${body}”`, 110, 270, 1000, 150, 36), weight: 600 }]
    case 'stat': return [{ ...text('75%', 72, 250, 400, 130, 88), color: theme.accent, weight: 700 }, text(body, 72, 400, 600, 90)]
    case 'columns': return [text(body, 72, 280, 530, 220), text(body, 660, 280, 530, 220)]
    case 'cards': return [0, 1, 2].flatMap(i => [shape(72 + i * 384, 280, 360, 240), text(body, 96 + i * 384, 310, 312, 170)])
    case 'divider': return [{ ...shape(72, 350, 1100, 4, theme.accent), radius: 0 }]
    case 'rectangle': return [shape(72, 280, 400, 220)]
  }
}
