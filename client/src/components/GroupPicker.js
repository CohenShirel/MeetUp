import React, { useEffect, useState } from 'react';

import styles from '../styles';
import { fetchGroupsIBelongTo } from '../api';


// US 114 – בחירת קבוצות (אחת או יותר) שהאירוע ישויך אליהן.
// מוצגות רק קבוצות שאני חברה בהן. בלי בחירה, האירוע עצמאי (US 113).
function GroupPicker({ token, selected, onChange }) {
  const [groups, setGroups] = useState(null);
  const [failed, setFailed] = useState(false);


  useEffect(() => {
    fetchGroupsIBelongTo(token)
      .then(setGroups)
      .catch(() => setFailed(true));
  }, [token]);


  // קריטריון קבלה 2: אפשר לסמן כמה קבוצות במקביל
  const toggle = (groupId) => {
    onChange(
      selected.includes(groupId)
        ? selected.filter((id) => id !== groupId)
        : [...selected, groupId]
    );
  };


  return (
    <div style={styles.groupBox}>
      <span style={styles.label}>שיוך לקבוצות (לא חובה)</span>

      {/* תקלה בקבוצות לא חוסמת את יצירת האירוע */}
      {failed && (
        <p style={styles.errorText}>
          לא הצלחנו לטעון את הקבוצות שלך. אפשר ליצור את האירוע גם בלי קבוצה.
        </p>
      )}

      {!failed && groups === null && <p style={styles.muted}>טוענת...</p>}

      {groups && groups.length === 0 && (
        <p style={{ ...styles.muted, margin: 0 }}>
          אין לך עדיין קבוצות. האירוע יישמר כאירוע עצמאי.
        </p>
      )}

      {groups && groups.map((group) => (
        <label key={group.id} style={styles.checkboxRow}>
          <input
            type="checkbox"
            checked={selected.includes(group.id)}
            onChange={() => toggle(group.id)}
          />
          {group.name}
        </label>
      ))}
    </div>
  );
}

export default GroupPicker;
