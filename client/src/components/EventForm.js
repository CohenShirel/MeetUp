import React, { useState } from 'react';

import styles from '../styles';
import GroupPicker from './GroupPicker';


// US 113 – טופס אירוע: שם ותיאור חובה.
// US 114 – כשמועבר groupsToken (ביצירה), מוצגת גם בחירת קבוצות.
// אותו טופס משמש ליצירה, ובהמשך גם לעריכה (US 115) עם ערכים התחלתיים.
function EventForm({
  title,
  submitLabel,
  initialValues,
  onSubmit,
  onBack,
  groupsToken
}) {
  const [name, setName] = useState(initialValues?.name || '');
  const [description, setDescription] = useState(
    initialValues?.description || ''
  );
  const [groupIds, setGroupIds] = useState([]);
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);


  const submit = async (event) => {
    event.preventDefault();
    setError('');

    // קריטריון קבלה 3: לא שולחים טופס בלי שם ותיאור
    if (!name.trim() || !description.trim()) {
      setError('יש להזין שם ותיאור לאירוע');
      return;
    }

    setSaving(true);

    try {
      const details = { name: name.trim(), description: description.trim() };

      if (groupsToken) {
        details.group_ids = groupIds;
      }

      await onSubmit(details);

    } catch (requestError) {
      setError(requestError.message);
      setSaving(false);
    }
  };


  return (
    <section style={styles.wideCard}>
      <h2 style={styles.sectionTitle}>{title}</h2>
      <p style={styles.sectionSubtitle}>שם ותיאור הם שדות חובה</p>

      <form onSubmit={submit}>
        <label style={styles.label} htmlFor="event-name">שם האירוע</label>
        <input
          id="event-name"
          style={styles.input}
          value={name}
          onChange={(event) => setName(event.target.value)}
          maxLength={100}
          placeholder="למשל: פיקניק בפארק"
        />

        <label style={styles.label} htmlFor="event-description">תיאור</label>
        <textarea
          id="event-description"
          style={styles.textarea}
          value={description}
          onChange={(event) => setDescription(event.target.value)}
          maxLength={2000}
          placeholder="מה מתוכנן, מה להביא..."
        />

        {groupsToken && (
          <GroupPicker
            token={groupsToken}
            selected={groupIds}
            onChange={setGroupIds}
          />
        )}

        <button style={styles.primaryButton} type="submit" disabled={saving}>
          {saving ? 'שומרת...' : submitLabel}
        </button>
      </form>

      {error && <p style={styles.errorText}>{error}</p>}

      <div style={styles.buttonRow}>
        <button style={styles.ghostButton} type="button" onClick={onBack}>
          חזרה
        </button>
      </div>
    </section>
  );
}

export default EventForm;
