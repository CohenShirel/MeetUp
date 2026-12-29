import React, { useState } from 'react';

import friendsStyles from '../friendsStyles';
import Avatar from './Avatar';
import FriendsPanel from './FriendsPanel';
import { searchUserByEmail } from '../api';


// סיפור משתמש 92 – חיפוש משתמשים לפי כתובת דוא"ל
// סיפור משתמש 93 – שליחת בקשת חברות מתוצאת החיפוש
function UserSearch({ token, sentRequests = [], onSendRequest }) {
  const [email, setEmail] = useState('');
  const [result, setResult] = useState(null);
  const [message, setMessage] = useState('');
  const [isError, setIsError] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [isSending, setIsSending] = useState(false);


  // קריטריון 4: אם כבר נשלחה בקשה למשתמשת הזו, לא מאפשרים לשלוח שוב
  const existingRequest = result
    ? sentRequests.find(
      (request) => String(request.receiver_id) === String(result.id)
    )
    : null;


  const handleSendRequest = async () => {
    setIsSending(true);
    setMessage('');
    setIsError(false);

    try {
      await onSendRequest(result.id);

      setMessage('בקשת החברות נשלחה');

    } catch (error) {
      // קריטריונים 4 ו-5: השרת דוחה בקשה כפולה או בקשה לחברה קיימת
      setMessage(error.message);
      setIsError(true);

    } finally {
      setIsSending(false);
    }
  };


  const handleSearch = async (event) => {
    event.preventDefault();

    setResult(null);
    setMessage('');
    setIsError(false);

    if (!email.trim()) {
      setMessage('יש להזין כתובת דוא"ל לחיפוש');
      setIsError(true);
      return;
    }

    setIsLoading(true);

    try {
      const data = await searchUserByEmail(email.trim(), token);

      setMessage(data.message);
      setIsError(!data.found);

      if (data.found) {
        setResult(data.result);
      }

    } catch (error) {
      setMessage(error.message);
      setIsError(true);

    } finally {
      setIsLoading(false);
    }
  };


  return (
    <FriendsPanel title="שליחת בקשת חברות">
      <form onSubmit={handleSearch} style={searchStyles.form}>
        <div style={searchStyles.field}>
          <label style={friendsStyles.label} htmlFor="search-email">
            כתובת מייל של החברה
          </label>

          <input
            id="search-email"
            type="email"
            value={email}
            placeholder="name@example.com"
            style={friendsStyles.input}
            onChange={(event) => setEmail(event.target.value)}
          />
        </div>

        <button
          type="submit"
          disabled={isLoading}
          style={{
            ...friendsStyles.primaryButton,
            opacity: isLoading ? 0.7 : 1
          }}
        >
          {isLoading ? 'מחפש...' : 'חיפוש'}
        </button>
      </form>

      {message && (
        <p
          aria-live="polite"
          style={isError ? friendsStyles.error : friendsStyles.success}
        >
          {message}
        </p>
      )}

      {result && (
        <div style={{ ...friendsStyles.row, marginTop: '12px' }}>
          <Avatar fullName={result.full_name} size={36} />

          <div style={friendsStyles.details}>
            <p style={friendsStyles.name}>{result.full_name}</p>
            <p style={friendsStyles.email}>{result.email}</p>
          </div>

          {onSendRequest && (
            <button
              type="button"
              disabled={Boolean(existingRequest) || isSending}
              style={
                existingRequest
                  ? searchStyles.alreadySent
                  : {
                    ...friendsStyles.primaryButton,
                    opacity: isSending ? 0.6 : 1
                  }
              }
              onClick={handleSendRequest}
            >
              {existingRequest
                ? `בקשה נשלחה · ${existingRequest.status_label}`
                : isSending ? 'שולח...' : 'שליחת בקשה'}
            </button>
          )}
        </div>
      )}
    </FriendsPanel>
  );
}


const searchStyles = {
  form: {
    display: 'flex',
    flexWrap: 'wrap',
    alignItems: 'flex-end',
    gap: '10px',
    margin: 0
  },

  field: {
    flex: '1 1 170px',
    minWidth: 0
  },

  // כבר נשלחה בקשה: הכפתור רק מציג את הסטטוס ואי אפשר ללחוץ עליו
  alreadySent: {
    ...friendsStyles.secondaryButton,
    cursor: 'default'
  }
};

export default UserSearch;
