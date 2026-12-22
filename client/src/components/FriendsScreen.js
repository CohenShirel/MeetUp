import React, { useCallback, useEffect, useState } from 'react';

import { fetchSentFriendRequests, sendFriendRequest } from '../api';
import SentFriendRequests from './SentFriendRequests';
import UserSearch from './UserSearch';


// US 93 / Task 227 – מסך החברים: חיפוש, שליחת בקשה ורשימת הבקשות שנשלחו
function FriendsScreen({ token }) {
  const [sentRequests, setSentRequests] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState('');


  const loadSentRequests = useCallback(async () => {
    try {
      setSentRequests(await fetchSentFriendRequests(token));
      setError('');

    } catch (loadError) {
      setError(loadError.message);

    } finally {
      setIsLoading(false);
    }
  }, [token]);


  useEffect(() => {
    loadSentRequests();
  }, [loadSentRequests]);


  // קריטריונים 1 ו-2: שליחה, ואחריה רענון הרשימה כדי שהבקשה תופיע בה
  const handleSendRequest = async (receiverId) => {
    await sendFriendRequest(receiverId, token);
    await loadSentRequests();
  };


  return (
    <>
      <UserSearch
        token={token}
        sentRequests={sentRequests}
        onSendRequest={handleSendRequest}
      />

      <div style={{ height: '20px' }} />

      <SentFriendRequests
        requests={sentRequests}
        isLoading={isLoading}
        error={error}
      />
    </>
  );
}

export default FriendsScreen;
