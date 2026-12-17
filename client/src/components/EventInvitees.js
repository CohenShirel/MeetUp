import React, { useEffect, useState } from 'react';

import styles from '../styles';
import { fetchEventInvitees, inviteToEvent } from '../api';


const STATUS_LABELS = {
  pending: 'ממתינה לאישור',
  accepted: 'אישרה'
};


// US 121 – המוזמנות לאירוע: הזמנה לפי מייל ורשימת המוזמנות.
// מוצג רק למארגנת (השרת גם בודק, ומחזיר 403 לכל אחת אחרת).
function EventInvitees({ token, eventId, canInvite }) {
  const [invitees, setInvitees] = useState(null);
  const [email, setEmail] = useState('');
  const [loadError, setLoadError] = useState('');
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [sending, setSending] = useState(false);


  useEffect(() => {
    fetchEventInvitees(eventId, token)
      .then(setInvitees)
      .catch((requestError) => setLoadError(requestError.message));
  }, [eventId, token]);


  // קריטריונים 1 ו-3: המשתמשת שהוזמנה נוספת לרשימה
  const invite = async (formEvent) => {
    formEvent.preventDefault();
    setError('');
    setSuccess('');
    setSending(true);

    try {
      const invitee = await inviteToEvent(eventId, email.trim(), token);
      // אם טעינת הרשימה נכשלה, לא מציגים רשימה חלקית כאילו היא מלאה
      setInvitees((current) => (current === null ? null : [...current, invitee]));
      setSuccess(`${invitee.full_name} הוזמנה. היא תקבל גישה אחרי שתאשר.`);
      setEmail('');

    } catch (requestError) {
      setError(requestError.message);

    } finally {
      setSending(false);
    }
  };


  return (
    <div style={styles.groupBox}>
      <span style={styles.label}>מוזמנות</span>

      {canInvite && (
        <form style={styles.inviteRow} onSubmit={invite}>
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

      {error && <p style={styles.errorText}>{error}</p>}
      {success && <p style={styles.successText}>{success}</p>}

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
          <span
            style={
              invitee.status === 'accepted'
                ? styles.acceptedBadge
                : styles.pendingBadge
            }
          >
            {STATUS_LABELS[invitee.status]}
          </span>
        </div>
      ))}
    </div>
  );
}

export default EventInvitees;
