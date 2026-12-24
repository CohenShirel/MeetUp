import React from 'react';

import styles from '../styles';
import Avatar from './Avatar';


// US 93 / Task 227 – צבע התווית לפי סטטוס הבקשה
const STATUS_COLORS = {
  pending: { background: '#fef6e7', color: '#93370d' },
  accepted: { background: '#ecfdf3', color: '#067647' },
  rejected: { background: '#fef3f2', color: '#b42318' }
};


// US 93 / Task 227 – רשימת בקשות החברות שהמשתמשת שלחה
function SentFriendRequests({ requests, isLoading, error }) {
  return (
    <section style={styles.wideCard}>
      <h2 style={styles.sectionTitle}>בקשות חברות שנשלחו</h2>

      <p style={styles.sectionSubtitle}>
        כאן מופיעות הבקשות ששלחת, יחד עם הסטטוס של כל אחת
      </p>

      {isLoading && <p style={styles.muted}>טוען את הבקשות...</p>}

      {error && <p style={styles.errorText}>{error}</p>}

      {!isLoading && !error && requests.length === 0 && (
        <p style={styles.muted}>עדיין לא נשלחו בקשות חברות.</p>
      )}

      {requests.map((request) => (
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
          <span
            style={{
              ...sentStyles.status,
              ...(STATUS_COLORS[request.status] || STATUS_COLORS.pending)
            }}
          >
            {request.status_label}
          </span>
        </div>
      ))}
    </section>
  );
}


const sentStyles = {
  status: {
    padding: '5px 12px',
    borderRadius: '999px',
    fontSize: '13px',
    fontWeight: 'bold',
    whiteSpace: 'nowrap'
  }
};

export default SentFriendRequests;
