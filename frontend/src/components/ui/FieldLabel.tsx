import {Children,Fragment,isValidElement,cloneElement,type LabelHTMLAttributes,type ReactNode} from 'react'
type ChildProps={required?:boolean;disabled?:boolean;'aria-required'?:boolean|string;'aria-label'?:string;children?:ReactNode}
function requiresValue(nodes:ReactNode):boolean{return Children.toArray(nodes).some(node=>isValidElement<ChildProps>(node)&&((!node.props.disabled&&(node.props.required||node.props['aria-required']===true||node.props['aria-required']==='true'))||requiresValue(node.props.children)))}
function caption(nodes:ReactNode):string{return Children.toArray(nodes).map(node=>typeof node==='string'?node:isValidElement<ChildProps>(node)&&!node.props.required&&node.props['aria-required']!==true?caption(node.props.children):'').join(' ').trim()}
function redMarkers(nodes:ReactNode):ReactNode{return Children.map(nodes,node=>{
 if(typeof node==='string'&&node.includes('*'))return node.split('*').map((part,index)=><Fragment key={index}>{index>0&&<span aria-hidden="true" data-required-marker className="text-rose-600">*</span>}{part}</Fragment>)
 if(isValidElement<ChildProps>(node)&&(node.type==='option'||'value' in node.props||'defaultValue' in node.props))return node
 return isValidElement<ChildProps>(node)&&node.props.children?cloneElement(node,{},redMarkers(node.props.children)):node
})}
function nameControls(nodes:ReactNode,name:string):ReactNode{return Children.map(nodes,node=>{if(!isValidElement<ChildProps>(node))return node;if(node.props.required||node.props['aria-required'])return cloneElement(node,{'aria-label':node.props['aria-label']??name});return node.props.children?cloneElement(node,{},nameControls(node.props.children,name)):node})}
/** Asterisks reflect native requirements; accessible control names stay unchanged. */
export function FieldLabel({children,...props}:LabelHTMLAttributes<HTMLLabelElement>){
 const name=caption(children),required=requiresValue(children)&&!name.includes('*')
 let marked=false
 const marker=<span aria-hidden="true" data-required-marker className="ml-1 text-rose-600">*</span>
 const normalized=redMarkers(children)
 const named=requiresValue(children)?nameControls(normalized,name):normalized
 const contents=required?Children.toArray(named).map((node,index)=>{if(marked)return node;if(typeof node==='string'&&node.trim()){marked=true;return <Fragment key={`required-${index}`}>{node}{marker}</Fragment>}if(isValidElement<ChildProps>(node)&&caption(node.props.children).trim()){marked=true;return cloneElement(node,{},<>{node.props.children}{marker}</>)}return node}):named
 return <label {...props}>{contents}</label>
}
