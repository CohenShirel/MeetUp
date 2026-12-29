import React from 'react';

import friendsStyles from '../friendsStyles';
import Avatar from './Avatar';


// רקע וצבע טקסט לעיגול של ראשי התיבות
const TONES = [
  ['#ede4ff', '#5b21b6'],
  ['#e3eaff', '#3730a3'],
  ['#fde6f1', '#9d174d'],
  ['#def5ef', '#115e59'],
  ['#fdf0d5', '#854d0e']
];


// הצבע נקבע לפי המייל, כדי שלכל משתמשת יהיה אותו צבע בכל הרשימות
function toneOf(email) {
  const sum = [...String(email || '').toLowerCase()].reduce(
    (total, char) => total + char.charCodeAt(0),
    0
  );
  const [background, color] = TONES[sum % TONES.length];

  return { background, color, flexShrink: 0 };
}


// US 263 / Task 280 – שורה אחידה למשתמשת בכל חלקי מסך החברים:
// עיגול, שם ומייל. children הוא מה שמופיע בצד: כפתורים או סטטוס.
function PersonRow({ name, email, children }) {
  return (
    <div style={friendsStyles.row}>
      <Avatar fullName={name} size={36} style={toneOf(email)} />

      <div style={friendsStyles.details}>
        <p style={friendsStyles.name}>{name}</p>
        <p style={friendsStyles.email}>{email}</p>
      </div>

      {children}
    </div>
  );
}

export default PersonRow;
