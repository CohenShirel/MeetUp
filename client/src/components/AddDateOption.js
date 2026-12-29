import React, { useState } from 'react';

import styles from '../styles';
import { addDateOption } from '../api';
import { formatDateTime } from '../dates';


// בטלפון הכפתור יורד לשורה חדשה, כי שדה התאריך לא נהיה צר יותר
const formRow = {
  ...styles.inviteRow,
  flexWrap: 'wrap',
  margin: '16px 0 0'
};


// US 182 – הוספת מועד לסקר פתוח. ההצבעות הקיימות נשמרות.
// מוצג רק למארגנת (השרת גם בודק, ומחזיר 403 לכל אחת אחרת)
function AddDateOption({ token, eventId, votingEnded, onChanged }) {
  const [newOption, setNewOption] = useState('');
  const [adding, setAdding] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');


  const addOption = async (formEvent) => {
    formEvent.preventDefault();
    setError('');
    setSuccess('');
    setAdding(true);

    try {
      // השדה מחזיר שעה מקומית, ולשרת שולחים אותה עם אזור זמן
      const option = new Date(newOption).toISOString();

      onChanged(await addDateOption(eventId, option, token));
      setSuccess(`נוסף לסקר: ${formatDateTime(option)}`);
      setNewOption('');

    } catch (requestError) {
      setError(requestError.message);

    } finally {
      setAdding(false);
    }
  };


  return (
    <>
      <form style={formRow} onSubmit={addOption}>
        <input
          style={{ ...styles.input, marginBottom: 0, flex: 1 }}
          type="datetime-local"
          max="9999-12-31T23:59"
          aria-label="מועד חדש לסקר"
          value={newOption}
          onChange={(changeEvent) => setNewOption(changeEvent.target.value)}
          required
        />
        <button
          style={styles.smallPrimaryButton}
          type="submit"
          disabled={adding}
        >
          {adding ? 'רק רגע...' : 'הוספת מועד'}
        </button>
      </form>

      {votingEnded && (
        <p style={styles.muted}>
          ההצבעה הסתיימה. אפשר להאריך את הדד-ליין בעריכת האירוע.
        </p>
      )}
      {error && <p style={styles.errorText}>{error}</p>}
      {success && <p style={styles.successText}>{success}</p>}
    </>
  );
}

export default AddDateOption;
