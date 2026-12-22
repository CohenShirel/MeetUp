import React, { useState } from 'react';

import styles from '../styles';
import Avatar from './Avatar';


// US 94 / Task 229 – בקשות חברות שהתקבלו, עם אישור ודחייה
function ReceivedFriendRequests({ requests, isLoading, error, onRespond }) {
  const [busyId, setBusyId] = useState(null);
  const [message, setMessage] = useState('');
  const [isError, setIsError] = useState(false);


  const respond = async (request, action) => {
    setBusyId(request.id);
    setMessage('');
    setIsError(false);

    try {
      await onRespond(request.id, action);

      setMessage(
        action === 'accept'
          ? `${request.sender.full_name} נוספה לרשימת החברים`
          : `הבקשה של ${request.sender.full_name} נדחתה`
      );

    } catch (respondError) {
      setMessage(respondError.message);
      setIsError(true);

    } finally {
      setBusyId(null);
    }
  };


  return (
    <section style={styles.wideCard}>
      <h2 style={styles.sectionTitle}>
        בקשות חברות שהתקבלו
        {requests.length > 0 && (
          <span style={{ ...styles.badge, marginRight: '8px' }}>
            {requests.length}
          </span>
        )}
      </h2>

      <p style={styles.sectionSubtitle}>
        אפשר לאשר בקשה ולהוסיף את השולחת לרשימת החברים, או לדחות אותה
      </p>

      {isLoading && <p style={styles.muted}>טוען את הבקשות...</p>}

      {error && <p style={styles.errorText}>{error}</p>}

      {!isLoading && !error && requests.length === 0 && (
        <p style={styles.muted}>אין בקשות חברות שממתינות לך.</p>
      )}

      {requests.map((request) => {
        const isBusy = busyId === request.id;

        return (
          <div key={request.id} style={styles.resultCard}>
            <Avatar fullName={request.sender.full_name} />

            {/* קריטריון 2: פרטי המשתמשת ששלחה את הבקשה */}
            <div style={{ flex: 1 }}>
              <p style={styles.detailRow}>
                <strong>{request.sender.full_name}</strong>
                {request.sender.username && (
                  <span style={styles.muted}> · @{request.sender.username}</span>
                )}
              </p>

              <p style={{ ...styles.detailRow, ...styles.muted }}>
                {request.sender.email}
              </p>
            </div>

            <div style={receivedStyles.actions}>
              <button
                type="button"
                disabled={busyId !== null}
                style={{
                  ...receivedStyles.accept,
                  opacity: busyId !== null ? 0.6 : 1
                }}
                onClick={() => respond(request, 'accept')}
              >
                {isBusy ? '...' : 'אישור'}
              </button>

              <button
                type="button"
                disabled={busyId !== null}
                style={{
                  ...styles.ghostButton,
                  opacity: busyId !== null ? 0.6 : 1
                }}
                onClick={() => respond(request, 'reject')}
              >
                דחייה
              </button>
            </div>
          </div>
        );
      })}

      {message && (
        <p
          aria-live="polite"
          style={isError ? styles.errorText : styles.successText}
        >
          {message}
        </p>
      )}
    </section>
  );
}


const receivedStyles = {
  actions: {
    display: 'flex',
    gap: '8px',
    marginRight: 'auto'
  },

  accept: {
    padding: '9px 18px',
    border: 'none',
    borderRadius: '10px',
    background: 'linear-gradient(270deg, #9333ea 0%, #4f46e5 100%)',
    color: '#ffffff',
    fontSize: '14px',
    fontWeight: 'bold',
    cursor: 'pointer'
  }
};

export default ReceivedFriendRequests;
