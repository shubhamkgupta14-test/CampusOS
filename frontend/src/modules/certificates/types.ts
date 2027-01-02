export type CertificateRow=Record<string,unknown>&{id:string;recipient_type:'STUDENT'|'TEACHER';student_id:string|null;teacher_id:string|null;academic_session_id:string|null;certificate_type:string;certificate_no:string;purpose:string;issued_at:string;recipient_name:string;recipient_code:string;session_name:string;issue_date?:string;issued_by?:string;details?:string}
import type { Receipt } from '../fees/types'
export type Snapshot={fee_receipt?:Receipt;clearance_sessions?:string[];clearance_as_of?:string;school_name:string;school_code:string;school_address?:string;school_logo?:string;school_email?:string;school_phone?:string;theme_accent?:string;orientation?:'LANDSCAPE'|'PORTRAIT';qr_data?:string;last_working_date?:string|null;affiliation_no?:string;theme_color?:string;recipient_name?:string;recipient_code?:string;student_name?:string;teacher_name?:string;admission_no?:string;employee_code?:string;guardian_name?:string;guardian_phone?:string;phone?:string;dob?:string;gender?:string;class_name?:string;section_name?:string|null;roll_no?:number;session_name?:string;designation?:string;joining_date?:string;employment_type?:string;issued_on:string;issued_by:string;purpose?:string;assessment_name?:string;total_obtained?:string;total_maximum?:string;percentage?:string;results?:Array<{subject_name:string;marks_obtained:string;maximum_marks:string;remarks?:string;grade?:string}>}
export type Certificate=CertificateRow&{snapshot_data:Snapshot}
export type Recipient={type:'STUDENT'|'TEACHER';id:string;name?:string}
export const documentLabel=(type:string)=>({BONAFIDE:'Bonafide certificate',NO_DUES:'No Dues certificate',FEE_RECEIPT:'Fee receipt',TC:'Transfer certificate',ID_CARD:'ID card',REPORT_CARD:'Report card',EMPLOYMENT_CERTIFICATE:'Experience letter',EXPERIENCE_LETTER:'Experience letter',RELIEVING_LETTER:'Relieving letter'}[type]??type)

export function resultGrade(obtained:string|number,maximum:string|number){
 const percentage=Number(obtained)/Number(maximum)*100
 if(!Number.isFinite(percentage))return '-'
 return [90,80,70,60,50,40,33].map((minimum,index)=>({minimum,label:['A+','A','B+','B','C+','C','D'][index]})).find(item=>percentage>=item.minimum)?.label??'F'
}
