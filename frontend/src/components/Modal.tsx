import * as Dialog from '@radix-ui/react-dialog'
import { X } from 'lucide-react'
import type { ReactNode } from 'react'
import { useText } from '../i18n'

export function Modal({ open, onOpenChange, title, description, children, className = '' }: {
  open: boolean; onOpenChange: (open: boolean) => void; title: string; description?: string; children: ReactNode; className?: string
}) {
  const t = useText()
  return <Dialog.Root open={open} onOpenChange={onOpenChange}><Dialog.Portal>
    <Dialog.Overlay className="modal-overlay"/>
    <Dialog.Content className={`modal ${className}`} aria-describedby={description ? 'dialog-description' : undefined}
      onEscapeKeyDown={event => { if (event.target instanceof Element && event.target.closest('[data-escape-boundary]')) event.preventDefault() }}>
      <Dialog.Title className="modal-title">{title}</Dialog.Title>
      {description && <Dialog.Description id="dialog-description" className="muted">{description}</Dialog.Description>}
      <Dialog.Close className="icon-button modal-close" aria-label={t.close}><X size={20}/></Dialog.Close>
      {children}
    </Dialog.Content>
  </Dialog.Portal></Dialog.Root>
}
