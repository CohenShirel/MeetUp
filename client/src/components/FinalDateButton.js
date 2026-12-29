import React, { useState } from 'react';

import ConfirmDialog from './ConfirmDialog';
import styles from '../styles';
import { setFinalDate } from '../api';
import { formatDateTime } from '../dates';


// US 182 – קביעת מועד מתוך הסקר כמועד הסופי, אחרי אישור בחלון.
// מוצג רק למארגנת (השרת גם בודק, ומחזיר 403 לכל אחת אחרת)
function FinalDateButton({ token, eventId, option, onChanged }) {
  const [confirming, setConfirming] = useState(false);

  const date = formatDateTime(option.option_datetime);


  // קריטריון 2: האירוע חוזר עם מועד סופי וסקר סגור, ו-onChanged מציג אותו
  const chooseFinalDate = async () => {
    const updatedEvent = await setFinalDate(eventId, option.id, token);
    setConfirming(false);
    onChanged(updatedEvent);
  };


  return (
    <>
      <button
        style={styles.ghostButton}
        type="button"
        aria-label={`קביעה כמועד סופי: ${date}`}
        onClick={() => setConfirming(true)}
      >
        קביעה כמועד סופי
      </button>

      {confirming && (
        <ConfirmDialog
          title="לקבוע את המועד הסופי?"
          message={
            `${date}. הסקר ייסגר, ` +
            'ואחרי זה אי אפשר להצביע או לשנות את המועד.'
          }
          confirmLabel="קביעת המועד הסופי"
          onConfirm={chooseFinalDate}
          onClose={() => setConfirming(false)}
        />
      )}
    </>
  );
}

export default FinalDateButton;
