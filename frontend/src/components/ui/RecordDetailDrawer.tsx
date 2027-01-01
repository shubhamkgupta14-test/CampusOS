import { DrawerSkeleton } from './PageSkeletons'
import type { ReactNode } from 'react'
import { Modal } from './Modal'
export function RecordDetailDrawer({open,title,children,onClose,loading=false}:{open:boolean;title:string;children:ReactNode;onClose:()=>void;onEdit?:()=>void;onDelete?:()=>void;loading?:boolean}) {
 return <Modal size="lg" open={open} title={title} onClose={onClose}>{loading?<DrawerSkeleton/>:children}</Modal>
}
