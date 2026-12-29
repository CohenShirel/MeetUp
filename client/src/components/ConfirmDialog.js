import React, { useEffect, useId, useRef, useState } from 'react';

import styles from '../styles';


// חלון אישור לפני פעולה שמשפיעה על אחרות או שאי אפשר לבטל.
// onConfirm מבצע את הפעולה ומחזיר Promise. אם היא נכשלת, השגיאה מוצגת
// בתוך החלון והוא נשאר פתוח. אחרי הצלחה, מי שפתחה את החלון סוגרת אותו.
//
// <dialog> של הדפדפן שומר את המיקוד בתוך החלון, חוסם את הדף שמאחור
// ונסגר ב-Escape, ולכן אין כאן קוד לזה.
function ConfirmDialog({ title, message, confirmLabel, onConfirm, onClose }) {
  const dialog = useRef(null);
  const closeButton = useRef(null);
  const messageId = useId();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');


  useEffect(() => {
    if (!dialog.current.open) {
      dialog.current.showModal();
    }

    // המיקוד מתחיל בכפתור הבטוח, כדי ש-Enter בטעות לא יבצע את הפעולה
    closeButton.current.focus();
  }, []);


  const confirm = async () => {
    setBusy(true);
    setError('');

    try {
      await onConfirm();

    } catch (requestError) {
      setError(requestError.message);
      setBusy(false);
    }
  };


  return (
    <dialog
      ref={dialog}
      role="alertdialog"
      aria-label={title}
      aria-describedby={messageId}
      style={dialogStyles.box}
      onCancel={(event) => busy && event.preventDefault()}
      onClose={onClose}
    >
      <h2 style={styles.sectionTitle}>{title}</h2>
      <p id={messageId} style={{ margin: 0, lineHeight: 1.6 }}>{message}</p>

      {error && <p role="alert" style={styles.errorText}>{error}</p>}

      <div style={styles.buttonRow}>
        <button
          style={styles.dangerButton}
          type="button"
          disabled={busy}
          onClick={confirm}
        >
          {busy ? 'רק רגע...' : confirmLabel}
        </button>

        <button
          ref={closeButton}
          style={styles.ghostButton}
          type="button"
          disabled={busy}
          onClick={() => dialog.current.close()}
        >
          חזרה בלי לשנות
        </button>
      </div>
    </dialog>
  );
}


const dialogStyles = {
  box: {
    width: 'min(420px, calc(100vw - 32px))',
    padding: '26px',
    boxSizing: 'border-box',
    border: 'none',
    borderRadius: '18px',
    background: '#ffffff',
    color: 'inherit',
    // צל בגודל המסך מחשיך את הדף שמאחור (אי אפשר לעצב ‎::backdrop‎ מכאן)
    boxShadow: '0 0 0 100vmax rgba(31, 35, 71, 0.45)'
  }
};

export default ConfirmDialog;
