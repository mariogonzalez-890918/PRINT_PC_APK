import React,{useId,useState} from 'react';

type Props=Omit<React.InputHTMLAttributes<HTMLInputElement>,'id'|'type'>&{label:string};
export function PasswordField({label,...input}:Props){
 const id=useId();
 const [visible,setVisible]=useState(false);
 return <div className="field">
  <label className="password-label" htmlFor={id}>{label}</label>
  <div className="password-controls">
   <input {...input} id={id} type={visible?'text':'password'} autoCapitalize="none" spellCheck={false}/>
   <button type="button" aria-controls={id} aria-label={`${visible?'Ocultar':'Mostrar'}: ${label}`} onClick={()=>setVisible(value=>!value)}>{visible?'Ocultar':'Mostrar'}</button>
  </div>
 </div>;
}
