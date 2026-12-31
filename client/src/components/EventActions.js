import React, { useState } from 'react';

import ConfirmDialog from './ConfirmDialog';
import styles from '../styles';
import { cancelEvent, deleteEvent } from '../api';


// US 116, 117 – פעולות המארגנת על האירוע כולו: ביטול ומחיקה, עם אישור לפני
// כל אחת. מוצג רק למארגנת (השרת גם בודק, ומחזיר 403 לכל אחת אחרת).
function EventActions({ token, event, onCancelled, onDeleted }) {
  // הפעולה שמחכה לאישור בחלון: 'cancel', 'delete' או null
  const [confirming, setConfirming] = useState(null);

  const isActive = event.status === 'active';
  const close = () => setConfirming(null);


  // US 116 קריטריון 3: העמוד נשאר פתוח ומציג את האירוע כמבוטל
  const cancel = async () => {
    const cancelledEvent = await cancelEvent(event.id, token);
    close();
    onCancelled(cancelledEvent);
  };


  // US 117 קריטריון 4: האירוע כבר לא קיים, ולכן יוצאים מהעמוד שלו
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
      {/* US 116 קריטריון 8: הביטול סופי, ולכן אין כפתור לאירוע שכבר בוטל */}
      {isActive && (
        <button
          style={styles.dangerButton}
          type="button"
          onClick={() => setConfirming('cancel')}
        >
          ביטול האירוע
        </button>
      )}

      {/* US 117 קריטריון 3: מוחקים גם אירוע פעיל וגם אירוע שבוטל */}
      <button
        style={styles.dangerButton}
        type="button"
        onClick={() => setConfirming('delete')}
      >
        מחיקת האירוע
      </button>

      {confirming === 'cancel' && (
        <ConfirmDialog
          title={`לבטל את "${event.name}"?`}
          message={
            'הביטול סופי, ואי אפשר להחזיר את האירוע. כל המוזמנות יקבלו ' +
            'הודעה והאירוע ייעלם אצלן. אצלך הוא יישאר, מסומן כמבוטל.'
          }
          confirmLabel="ביטול האירוע"
          onConfirm={cancel}
          onClose={close}
        />
      )}

      {confirming === 'delete' && (
        <ConfirmDialog
          title={`למחוק את "${event.name}"?`}
          message={
            'האירוע יימחק לצמיתות, עם ההזמנות וההצבעות שלו, ' +
            'ואי אפשר לשחזר אותו.' +
            (isActive
              ? ' המוזמנות לא יקבלו הודעה. כדי שהן יידעו, עדיף לבטל את האירוע.'
              : '')
          }
          confirmLabel="מחיקה לצמיתות"
          onConfirm={remove}
          onClose={close}
        />
      )}
    </>
  );
}

export default EventActions;
