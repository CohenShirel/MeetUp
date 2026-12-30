import React, { useState } from 'react';

import ConfirmDialog from './ConfirmDialog';
import styles from '../styles';
import { deleteEvent } from '../api';


// US 117 – פעולות המארגנת על האירוע כולו, עם אישור לפני כל אחת.
// מוצג רק למארגנת (השרת גם בודק, ומחזיר 403 לכל אחת אחרת).
function EventActions({ token, event, onDeleted }) {
  const [confirmingDelete, setConfirmingDelete] = useState(false);


  // קריטריון 4: האירוע כבר לא קיים, ולכן יוצאים מהעמוד שלו
  const remove = async () => {
    try {
      await deleteEvent(event.id, token);

    } catch (requestError) {
      // 404: האירוע כבר נמחק, למשל בטאב אחר
      if (requestError.status !== 404) {
        throw requestError;
      }
    }

    onDeleted();
  };


  return (
    <>
      <button
        style={styles.dangerButton}
        type="button"
        onClick={() => setConfirmingDelete(true)}
      >
        מחיקת האירוע
      </button>

      {confirmingDelete && (
        <ConfirmDialog
          title={`למחוק את "${event.name}"?`}
          message={
            'האירוע יימחק לצמיתות, עם ההזמנות וההצבעות שלו, ' +
            'ואי אפשר לשחזר אותו. המוזמנות לא יקבלו על זה הודעה.'
          }
          confirmLabel="מחיקה לצמיתות"
          onConfirm={remove}
          onClose={() => setConfirmingDelete(false)}
        />
      )}
    </>
  );
}

export default EventActions;
