import React, { useEffect, useState } from 'react';

import FriendPicker from './FriendPicker';
import styles from '../styles';
import { fetchEventInvitees, inviteToEvent } from '../api';


const STATUS_LABELS = {
  pending: 'ממתינה לאישור',
  accepted: 'אישרה'
};


// US 121 – המוזמנות לאירוע: הזמנה מתוך החברים או לפי מייל, ורשימת המוזמנות.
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
