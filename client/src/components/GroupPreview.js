import React from 'react';

import styles from '../styles';


// US 99 / Task 262 – תצוגה מקדימה של הקבוצה, בטופס היצירה ובטופס העריכה.
// מתעדכנת מיד עם כל שינוי בשם, בתיאור, בסמל או בצבע, עוד לפני השמירה.
function GroupPreview({ name, description, icon, color }) {
  return (
    <>
      <p style={{ ...styles.label, marginTop: '6px' }}>תצוגה מקדימה</p>

      <div
        role="group"
        aria-label="תצוגה מקדימה של הקבוצה"
        style={{ ...previewStyles.card, borderRight: `6px solid ${color}` }}
      >
        <div style={{ ...previewStyles.icon, background: color }}>
          {icon}
        </div>

        <div style={previewStyles.text}>
          <strong>{name.trim() || 'שם הקבוצה'}</strong>
          <p style={{ ...styles.muted, margin: '4px 0 0' }}>
            {description.trim() || 'אין תיאור לקבוצה'}
          </p>
        </div>
      </div>
    </>
  );
}


const previewStyles = {
  card: {
    display: 'flex',
    alignItems: 'center',
    gap: '12px',
    padding: '14px',
    background: '#ffffff',
    borderRadius: '12px',
    border: '1px solid #e3e5f0'
  },

  icon: {
    width: '44px',
    height: '44px',
    borderRadius: '12px',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    fontSize: '22px',
    flexShrink: 0
  },

  // שם או תיאור ארוך בלי רווחים נשבר לשורה הבאה ולא יוצא מהכרטיס
  text: {
    minWidth: 0,
    overflowWrap: 'anywhere'
  }
};

export default GroupPreview;
