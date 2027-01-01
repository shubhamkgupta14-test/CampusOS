// @vitest-environment jsdom
import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, expect, it } from 'vitest'
import { CertificateSheet } from './CertificateSheet'
import { IdCardSheet } from './StudentIdCard'
import { resultGrade, type Certificate } from './types'
afterEach(cleanup)
const document={id:'card',recipient_type:'STUDENT',certificate_type:'ID_CARD',certificate_no:'ID-001',snapshot_data:{school_name:'Synthetic School',school_code:'TEST',theme_color:'#059669',theme_accent:'#10b981',student_name:'Student One',admission_no:'TEST-S-26-0001',class_name:'5',section_name:'A',roll_no:3,guardian_phone:'9999999999',session_name:'2026-27',issued_on:'2027-01-01',issued_by:'Admin'}} as Certificate
it('uses CR80 portrait/landscape HTML cards with frozen colors and an optional QR',()=>{
 const view=render(<CertificateSheet document={document}/>);expect(view.container.querySelector('.id-card')).toBeTruthy();expect(screen.getByText('9999999999')).toBeTruthy();expect(view.container.querySelector('.id-watermark')).toBeNull()
 view.rerender(<CertificateSheet document={{...document,snapshot_data:{...document.snapshot_data,orientation:'PORTRAIT',school_logo:'data:image/png;base64,logo',qr_data:'data:image/png;base64,qr'}}}/>);
 expect(view.container.querySelector('.id-card-portrait')).toBeTruthy();expect(screen.getByAltText('Student admission number QR code')).toBeTruthy();expect(view.container.querySelector('.id-watermark')).toBeTruthy();expect(view.container.textContent).toContain('54mm 85.6mm')
})
it('paginates A4 sheets into ten landscape or nine portrait cards with cut lines',()=>{
 const documents=Array.from({length:11},(_,i)=>({...document,id:String(i)}));const view=render(<IdCardSheet documents={documents}/>);
 expect(view.container.querySelectorAll('.id-sheet-page')).toHaveLength(2);expect(view.container.querySelector('.id-sheet-page')?.children).toHaveLength(10)
 view.rerender(<IdCardSheet documents={documents.map(d=>({...d,snapshot_data:{...d.snapshot_data,orientation:'PORTRAIT'}}))}/>);expect(view.container.querySelector('.id-sheet-page')?.children).toHaveLength(9)
})
it('renders report identity as labeled fields, grades and a separate percentage without remarks',()=>{
 render(<CertificateSheet document={{...document,certificate_type:'REPORT_CARD',snapshot_data:{...document.snapshot_data,results:[{subject_name:'Mathematics',marks_obtained:'85',maximum_marks:'100',remarks:'Do not print this remark'}],total_obtained:'85',total_maximum:'100',percentage:'85'}}}/>);
 expect(screen.getByText('Student name')).toBeTruthy();expect(screen.getByText('Academic session')).toBeTruthy();expect(screen.getByRole('columnheader',{name:'Grade'})).toBeTruthy();expect(screen.getByText('A')).toBeTruthy();expect(screen.getByText('85%')).toBeTruthy();expect(screen.queryByText('Do not print this remark')).toBeNull();expect(resultGrade(90,100)).toBe('A+')
})


it('prints a frozen No Dues statement and saved receipt breakdown',()=>{
 const view=render(<CertificateSheet document={{...document,certificate_type:'NO_DUES',snapshot_data:{...document.snapshot_data,clearance_sessions:['2025-26','2026-27'],clearance_as_of:'2027-01-01'}}}/>);expect(screen.getByText('NO DUES CERTIFICATE')).toBeTruthy();expect(screen.getByText('2025-26, 2026-27')).toBeTruthy()
 view.rerender(<CertificateSheet document={{...document,certificate_type:'FEE_RECEIPT',snapshot_data:{...document.snapshot_data,fee_receipt:{id:'payment',receipt_no:'R-001',school_name:'Synthetic School',school_code:'TEST',student_name:'Student One',admission_no:'TEST-S-1',session_name:'2026-27',class_name:'5',section_name:'A',paid_at:'2027-01-01',mode:'CASH',reference_no:null,amount:'145',gross_total:'150',discount_amount:'5',discount_reason:'Small balance waived',lines:[{name:'Tuition',label:'Jul',kind:'MONTHLY',month_key:'2026-07',amount:'145',discount_amount:'5',settled_amount:'150'}]}}}}/>);expect(screen.getByText('Tuition / Jul 2026')).toBeTruthy();expect(screen.getByText('Small balance waived')).toBeTruthy();expect(screen.getByText('Total received')).toBeTruthy()
})
