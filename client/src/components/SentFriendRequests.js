import React from 'react';

import friendsStyles from '../friendsStyles';
import Avatar from './Avatar';
import FriendsPanel from './FriendsPanel';


// US 95 / Task 260 – בקשות החברות ששלחתי ועדיין ממתינות לתשובה.
// הסינון נעשה כאן ולא בשרת, כי החיפוש צריך גם בקשות שכבר נענו
// כדי לחסום שליחה חוזרת.
function SentFriendRequests({ requests, isLoading, error }) {
  const pendingRequests = requests.filter(
    (request) => request.status === 'pending'
  );

  return (
    <FriendsPanel title="בקשות ששלחתי" count={pendingRequests.length}>
      {isLoading && (
        <p style={friendsStyles.placeholder}>טוען את הבקשות...</p>
      )}

      {error && <p style={friendsStyles.error}>{error}</p>}

      {!isLoading && !error && pendingRequests.length === 0 && (
        <p style={friendsStyles.placeholder}>אין בקשות שממתינות לתשובה.</p>
      )}

      {pendingRequests.map((request) => (
        <div key={request.id} style={friendsStyles.row}>
          <Avatar fullName={request.receiver_full_name} size={36} />

          <div style={friendsStyles.details}>
            <p style={friendsStyles.name}>{request.receiver_full_name}</p>
            <p style={friendsStyles.email}>{request.receiver_email}</p>
          </div>

          {/* קריטריון 3: הצגת סטטוס הבקשה */}
          <span style={sentStyles.status}>{request.status_label}</span>
        </div>
      ))}
    </FriendsPanel>
  );
}


const sentStyles = {
  status: {
    background: '#fef6e7',
    color: '#93370d',
    padding: '5px 11px',
    borderRadius: '999px',
    fontSize: '13px',
    fontWeight: 'bold',
    whiteSpace: 'nowrap'
  }
};

export default SentFriendRequests;
