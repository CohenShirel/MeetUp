import React, { useState } from 'react';

import styles from '../styles';
import GroupPicker from './GroupPicker';


const toLocalInput = (value) => {
  if (!value) return '';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return '';
  const pad = (num) => String(num).padStart(2, '0');
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`;
};

const toIsoWithTimezone = (value) => {
  if (!value) return '';
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? '' : date.toISOString();
};

const isValidHttpUrl = (value) => {
  try {
    const url = new URL(value);
    return url.protocol === 'http:' || url.protocol === 'https:';
  } catch {
    return false;
  }
};

// US 113 – טופס אירוע: שם ותיאור חובה.
// US 114 – כשמועבר groupsToken (ביצירה), מוצגת גם בחירת קבוצות.
// US 119 (247) – שדה מיקום ואפשרות "מיקום טרם נקבע".
// US 120 (270) – קישור Waze ידני אופציונלי.
// US 178 (251) – בחירה בין תאריך קבוע לסקר בלי לאבד נתונים במעבר ביניהם.
// US 181 (249) – כפתור הסרת מועד והודעות שגיאה ברורות לסקר.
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

  // US 119 & US 120
  const [location, setLocation] = useState(initialValues?.location || '');
  const [locationTbd, setLocationTbd] = useState(
    Boolean(initialValues?.location_tbd)
  );
  const [wazeUrl, setWazeUrl] = useState(initialValues?.waze_url || '');

  // שומרים את הנתונים של שני המצבים בנפרד כדי שמעבר ביניהם לא ימחק כלום
  const [dateMode, setDateMode] = useState(
    initialValues?.date_mode === 'poll' ? 'poll' : 'fixed'
  );
  const [fixedDatetime, setFixedDatetime] = useState(
    toLocalInput(initialValues?.fixed_datetime)
  );
  const [pollDeadline, setPollDeadline] = useState(
    toLocalInput(initialValues?.poll_deadline)
  );
  const [pollOptions, setPollOptions] = useState(
    initialValues?.date_options?.length
      ? initialValues.date_options.map(toLocalInput)
      : ['', '']
  );

  // US 182 – אחרי שנקבע מועד סופי המועדים נעולים, ונשארים לעריכה שם ותיאור
  const datesLocked = Boolean(initialValues?.poll_closed_at);

  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);

  const updatePollOption = (index, value) => {
    setPollOptions((prev) =>
      prev.map((item, idx) => (idx === index ? value : item))
    );
  };

  const addPollOption = () => {
    setPollOptions((prev) => [...prev, '']);
  };

  const removePollOption = (index) => {
    setPollOptions((prev) =>
      prev.length > 2 ? prev.filter((_, idx) => idx !== index) : prev
    );
  };

  const submit = async (event) => {
    event.preventDefault();
    setError('');

    if (!name.trim() || !description.trim()) {
      setError('יש להזין שם ותיאור לאירוע');
      return;
    }

    const trimmedWaze = wazeUrl.trim();
    if (trimmedWaze && !isValidHttpUrl(trimmedWaze)) {
      setError('קישור Waze חייב להתחיל ב-https:// או http://');
      return;
    }

    const details = {
      name: name.trim(),
      description: description.trim(),
      location_tbd: locationTbd,
      location: locationTbd ? null : (location.trim() || null),
      waze_url: trimmedWaze || null
    };

    if (groupsToken) {
      details.group_ids = groupIds;
    }

    // US 182 – מועדים נעולים לא נשלחים: השרת דוחה אותם (409), גם בלי שינוי
    if (!datesLocked) {
      details.date_mode = dateMode;

      if (dateMode === 'fixed') {
        if (fixedDatetime) {
          details.fixed_datetime = toIsoWithTimezone(fixedDatetime);
        }
      } else {
        const deadlineIso = toIsoWithTimezone(pollDeadline);
        const cleanedOptions = pollOptions
          .map((opt) => toIsoWithTimezone(opt.trim()))
          .filter(Boolean);

        if (!deadlineIso) {
          setError('בסקר תאריכים יש להזין דד-ליין להצבעה');
          return;
        }

        if (cleanedOptions.length < 2) {
          setError('בסקר תאריכים יש להזין לפחות 2 מועדים מוצעים');
          return;
        }

        if (new Set(cleanedOptions).size !== cleanedOptions.length) {
          setError('אי אפשר להזין את אותו מועד פעמיים');
          return;
        }

        details.poll_deadline = deadlineIso;
        details.date_options = cleanedOptions;
      }
    }

    setSaving(true);

    try {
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

        {/* US 119 – מיקום האירוע */}
        <label style={styles.label} htmlFor="event-location">מיקום (אופציונלי)</label>
        <input
          id="event-location"
          style={styles.input}
          value={location}
          onChange={(event) => setLocation(event.target.value)}
          maxLength={200}
          disabled={locationTbd}
          placeholder="למשל: פארק הירקון, תל אביב"
        />
        <label style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '12px' }}>
          <input
            type="checkbox"
            checked={locationTbd}
            onChange={(event) => setLocationTbd(event.target.checked)}
          />
          <span>מיקום טרם נקבע</span>
        </label>

        {/* US 120 – קישור Waze ידני */}
        <label style={styles.label} htmlFor="event-waze-url">
          קישור ל-Waze (אופציונלי)
        </label>
        <input
          id="event-waze-url"
          type="url"
          style={styles.input}
          value={wazeUrl}
          onChange={(event) => setWazeUrl(event.target.value)}
          maxLength={500}
          placeholder="https://waze.com/ul?..."
        />

        <fieldset
          hidden={datesLocked}
          style={{ border: 'none', padding: 0, margin: '12px 0' }}
        >
          <legend style={styles.label}>סוג תיאום מועד</legend>
          <label style={{ marginLeft: '16px' }}>
            <input
              type="radio"
              name="dateMode"
              value="fixed"
              checked={dateMode === 'fixed'}
              onChange={() => setDateMode('fixed')}
            />{' '}
            תאריך קבוע
          </label>
          <label>
            <input
              type="radio"
              name="dateMode"
              value="poll"
              checked={dateMode === 'poll'}
              onChange={() => setDateMode('poll')}
            />{' '}
            סקר תאריכים
          </label>
        </fieldset>

        {datesLocked ? (
          <p style={styles.muted}>
            כבר נקבע מועד סופי, ולכן אי אפשר לשנות את המועד.
          </p>
        ) : dateMode === 'fixed' ? (
          <div>
            <label style={styles.label} htmlFor="fixed-datetime">
              תאריך ושעה קבועים
            </label>
            <input
              id="fixed-datetime"
              type="datetime-local"
              style={styles.input}
              value={fixedDatetime}
              onChange={(event) => setFixedDatetime(event.target.value)}
            />
          </div>
        ) : (
          <div>
            <label style={styles.label} htmlFor="poll-deadline">
              דד-ליין להצבעה
            </label>
            <input
              id="poll-deadline"
              type="datetime-local"
              style={styles.input}
              value={pollDeadline}
              onChange={(event) => setPollDeadline(event.target.value)}
            />

            <label style={styles.label}>מועדים מוצעים</label>
            {pollOptions.map((option, index) => (
              <div
                key={index}
                style={{
                  display: 'flex',
                  gap: '8px',
                  alignItems: 'center',
                  marginBottom: '8px'
                }}
              >
                <input
                  type="datetime-local"
                  style={{ ...styles.input, marginBottom: 0, flex: 1 }}
                  value={option}
                  onChange={(event) => updatePollOption(index, event.target.value)}
                />
                {pollOptions.length > 2 && (
                  <button
                    type="button"
                    style={styles.ghostButton}
                    onClick={() => removePollOption(index)}
                  >
                    הסרה
                  </button>
                )}
              </div>
            ))}
            <button
              type="button"
              style={styles.ghostButton}
              onClick={addPollOption}
            >
              + הוספת מועד
            </button>
          </div>
        )}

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
