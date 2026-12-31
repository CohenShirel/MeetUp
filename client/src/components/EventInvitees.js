import React, { useEffect, useState } from 'react';

import ConfirmDialog from './ConfirmDialog';
import FriendPicker from './FriendPicker';
import styles from '../styles';
import { fetchEventInvitees, inviteToEvent, removeInvitee } from '../api';


const STATUS_LABELS = {
  pending: 'ממתינה לאישור',
  accepted: 'אישרה'
};


// US 121 – המוזמנות לאירוע: הזמנה מתוך החברים או לפי מייל, ורשימת המוזמנות.
// US 127 – הסרה מהרשימה. canInvite הוא false באירוע מבוטל, ואז אין גם הסרה.
// מוצג רק למארגנת (השרת גם בודק, ומחזיר 403 לכל אחת אחרת).
function EventInvitees({ token, eventId, canInvite, onRemoved }) {
  const [invitees, setInvitees] = useState(null);
  const [email, setEmail] = useState('');
  const [loadError, setLoadError] = useState('');
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [sending, setSending] = useState(false);
  // המוזמנת שהמארגנת ביקשה להסיר, עד לאישור בחלון
  const [removing, setRemoving] = useState(null);


  useEffect(() => {
    fetchEventInvitees(eventId, token)
      .then(setInvitees)
      .catch((requestError) => setLoadError(requestError.message));
  }, [eventId, token]);


  // קריטריונים 1 ו-3: המשתמשת שהוזמנה נוספת לרשימה
  // מחזירה true אם ההזמנה נשלחה
  const invite = async (address) => {
    setError('');
    setSuccess('');
    setSending(true);

    try {
      const invitee = await inviteToEvent(eventId, address, token);
      // אם טעינת הרשימה נכשלה, לא מציגים רשימה חלקית כאילו היא מלאה
      setInvitees((current) => (current === null ? null : [...current, invitee]));
      setSuccess(`${invitee.full_name} הוזמנה. היא תקבל גישה אחרי שתאשר.`);
      return true;

    } catch (requestError) {
      setError(requestError.message);
      return false;

    } finally {
      setSending(false);
    }
  };


  const inviteByEmail = async (formEvent) => {
    formEvent.preventDefault();

    if (await invite(email.trim())) {
      setEmail('');
    }
  };


  // US 127 קריטריון 3: הרשימה מתעדכנת מיד, ומי שהוסרה מוצעת שוב להזמנה
  const remove = async () => {
    try {
      await removeInvitee(eventId, removing.user_id, token);

    } catch (requestError) {
      // 404: היא כבר לא ברשימה, למשל אחרי הסרה בטאב אחר
      if (requestError.status !== 404) {
        throw requestError;
      }
    }

    setInvitees((current) =>
      current.filter((invitee) => invitee.user_id !== removing.user_id)
    );
    setError('');
    setSuccess(`${removing.full_name} הוסרה מהאירוע.`);
    setRemoving(null);
    onRemoved();
  };


  return (
    <div style={styles.groupBox}>
      <span style={styles.label}>מוזמנות</span>

      {/* מחכים לרשימת המוזמנות, כדי לא להציע חברה שכבר הוזמנה */}
      {canInvite && (invitees || loadError) && (
        <FriendPicker
          token={token}
          invitedIds={(invitees || []).map((invitee) => invitee.user_id)}
          onInvite={invite}
          disabled={sending}
        />
      )}

      {canInvite && (
        <form style={styles.inviteRow} onSubmit={inviteByEmail}>
          <input
            style={{ ...styles.input, marginBottom: 0, flex: 1 }}
            type="email"
            placeholder="המייל של משתמשת רשומה"
            value={email}
            onChange={(changeEvent) => setEmail(changeEvent.target.value)}
            required
          />
          <button
            style={styles.smallPrimaryButton}
            type="submit"
            disabled={sending}
          >
            {sending ? 'שולחת...' : 'הזמנה'}
          </button>
        </form>
      )}

      {!canInvite && (
        <p style={styles.muted}>האירוע בוטל, לא ניתן להזמין משתתפות.</p>
      )}

      {/* אחרי ביטול האירוע ההודעות על הזמנות כבר לא רלוונטיות */}
      {canInvite && error && <p style={styles.errorText}>{error}</p>}
      {canInvite && success && (
        <p style={styles.successText}>{success}</p>
      )}

      {loadError && <p style={styles.errorText}>{loadError}</p>}
      {!loadError && invitees === null && <p style={styles.muted}>טוענת...</p>}

      {invitees && invitees.length === 0 && (
        <p style={{ ...styles.muted, margin: 0 }}>עדיין לא הוזמנו משתתפות.</p>
      )}

      {invitees && invitees.map((invitee) => (
        <div key={invitee.user_id} style={styles.inviteeRow}>
          <span>
            {invitee.full_name}{' '}
            <span style={styles.muted}>{invitee.email}</span>
          </span>
          <span style={styles.inviteeActions}>
            <span
              style={
                invitee.status === 'accepted'
                  ? styles.acceptedBadge
                  : styles.pendingBadge
              }
            >
              {STATUS_LABELS[invitee.status]}
            </span>

            {/* US 127 קריטריון 9: אין הסרה באירוע שבוטל */}
            {canInvite && (
              <button
                style={styles.ghostButton}
                type="button"
                aria-label={`הסרת ${invitee.full_name}`}
                onClick={() => setRemoving(invitee)}
              >
                הסרה
              </button>
            )}
          </span>
        </div>
      ))}

      {removing && (
        <ConfirmDialog
          title={`להסיר את ${removing.full_name} מהאירוע?`}
          message={
            'האירוע ייעלם אצלה מיד. אם היא הצביעה בסקר המועדים, ' +
            'ההצבעה שלה תימחק. אפשר להזמין אותה שוב.'
          }
          confirmLabel="הסרה מהאירוע"
          onConfirm={remove}
          onClose={() => setRemoving(null)}
        />
      )}
    </div>
  );
}

export default EventInvitees;
