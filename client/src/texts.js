// US 91 – טקסטים שנגזרים מלשון הפנייה שהמשתמשת בחרה

export const SALUTATIONS = [
  { value: 'female', label: 'אישה (לשון נקבה)' },
  { value: 'male', label: 'גבר (לשון זכר)' }
];


export function salutationLabel(salutation) {
  return salutation === 'male' ? 'לשון זכר' : 'לשון נקבה';
}


export function salutationBadge(salutation) {
  return salutation === 'male' ? 'גבר' : 'אישה';
}


// ברכת הכניסה, בלשון שנבחרה
export function welcome(salutation, fullName) {
  const firstName = String(fullName || '').split(' ').filter(Boolean)[0];
  const greeting = salutation === 'male' ? 'ברוך הבא' : 'ברוכה הבאה';

  return firstName
    ? `${greeting} ל-MeetUp, ${firstName}`
    : `${greeting} ל-MeetUp`;
}


// פנייה למשתמשת בגוף שני, לפי לשון הפנייה
export function youCan(salutation) {
  return salutation === 'male' ? 'אתה יכול' : 'את יכולה';
}


// US 91 קריטריון 3 – בוחר את הניסוח שמתאים ללשון הפנייה שנבחרה.
// ברירת המחדל היא לשון נקבה, כמו בשרת.
export function pick(salutation, female, male) {
  return salutation === 'male' ? male : female;
}
