import React from 'react';

import styles from '../styles';
import Avatar from './Avatar';


// US 95 / Task 260 – בקשות החברות ששלחתי ועדיין ממתינות לתשובה.
// הסינון נעשה כאן ולא בשרת, כי החיפוש צריך גם בקשות שכבר נענו
// כדי לחסום שליחה חוזרת.
function SentFriendRequests({ requests, isLoading, error }) {
  const pendingRequests = requests.filter(
    (request) => request.status === 'pending'
  );

  return (
    <section style={styles.wideCard}>
      <h2 style={styles.sectionTitle}>בקשות חברות שנשלחו</h2>

      <p style={styles.sectionSubtitle}>
        כאן מופיעות הבקשות ששלחת ועדיין ממתינות לתשובה
      </p>

      {isLoading && <p style={styles.muted}>טוען את הבקשות...</p>}

      {error && <p style={styles.errorText}>{error}</p>}

      {!isLoading && !error && pendingRequests.length === 0 && (
        <p style={styles.muted}>אין בקשות שממתינות לתשובה.</p>
      )}

      {pendingRequests.map((request) => (
        <div key={request.id} style={styles.resultCard}>
          <Avatar fullName={request.receiver_full_name} />

          <div style={{ flex: 1 }}>
            <p style={styles.detailRow}>
              <strong>{request.receiver_full_name}</strong>
            </p>

            <p style={{ ...styles.detailRow, ...styles.muted }}>
              {request.receiver_email}
            </p>
          </div>

          {/* קריטריון 3: הצגת סטטוס הבקשה */}
          <span style={sentStyles.status}>{request.status_label}</span>
        </div>
      ))}
    </section>
  );
}


const sentStyles = {
  status: {
    background: '#fef6e7',
    color: '#93370d',
    padding: '5px 12px',
    borderRadius: '999px',
    fontSize: '13px',
    fontWeight: 'bold',
    whiteSpace: 'nowrap'
  }
};

export default SentFriendRequests;
