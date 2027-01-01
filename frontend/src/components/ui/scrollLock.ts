let locks=0
let previousBody='', previousHtml='', previousPadding=''
export function lockPageScroll(){
 if(locks++===0){previousBody=document.body.style.overflow;previousHtml=document.documentElement.style.overflow;previousPadding=document.body.style.paddingRight;const gap=window.innerWidth-document.documentElement.clientWidth;document.body.style.overflow='hidden';document.documentElement.style.overflow='hidden';if(gap>0)document.body.style.paddingRight=`${parseFloat(getComputedStyle(document.body).paddingRight)+gap}px`}
 let released=false
 return ()=>{if(released)return;released=true;if(--locks===0){document.body.style.overflow=previousBody;document.documentElement.style.overflow=previousHtml;document.body.style.paddingRight=previousPadding}}
}
