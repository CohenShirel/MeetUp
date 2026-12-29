import React, { useState } from 'react';

import friendsStyles from '../friendsStyles';
import Avatar from './Avatar';
import FriendsPanel from './FriendsPanel';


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
    <FriendsPanel title="בקשות שהתקבלו" count={requests.length} highlight>
      {isLoading && (
        <p style={friendsStyles.placeholder}>טוען את הבקשות...</p>
      )}

      {error && <p style={friendsStyles.error}>{error}</p>}

      {!isLoading && !error && requests.length === 0 && (
        <p style={friendsStyles.placeholder}>אין בקשות שמחכות לך.</p>
      )}

      {requests.map((request) => {
        const isBusy = busyId === request.id;
        const opacity = busyId !== null ? 0.6 : 1;

        return (
          <div key={request.id} style={friendsStyles.row}>
            <Avatar fullName={request.sender.full_name} size={36} />

            {/* קריטריון 2: פרטי המשתמשת ששלחה את הבקשה */}
            <div style={friendsStyles.details}>
              <p style={friendsStyles.name}>{request.sender.full_name}</p>
              <p style={friendsStyles.email}>{request.sender.email}</p>
            </div>

            <div style={{ display: 'flex', gap: '8px' }}>
              <button
                type="button"
                disabled={busyId !== null}
                style={{ ...friendsStyles.primaryButton, opacity }}
                onClick={() => respond(request, 'accept')}
              >
                {isBusy ? '...' : 'אישור'}
              </button>

              <button
                type="button"
                disabled={busyId !== null}
                style={{ ...friendsStyles.secondaryButton, opacity }}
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
          style={isError ? friendsStyles.error : friendsStyles.success}
        >
          {message}
        </p>
      )}
    </FriendsPanel>
  );
}

export default ReceivedFriendRequests;
