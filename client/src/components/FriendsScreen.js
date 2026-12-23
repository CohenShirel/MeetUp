import React, { useCallback, useEffect, useState } from 'react';

import {
  acceptFriendRequest,
  fetchFriends,
  fetchReceivedFriendRequests,
  fetchSentFriendRequests,
  rejectFriendRequest,
  sendFriendRequest
} from '../api';
import FriendsList from './FriendsList';
import ReceivedFriendRequests from './ReceivedFriendRequests';
import SentFriendRequests from './SentFriendRequests';
import UserSearch from './UserSearch';


// טעינת רשימה מהשרת, עם מצב טעינה ושגיאה
function useServerList(load) {
  const [items, setItems] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState('');

  const reload = useCallback(async () => {
    try {
      setItems(await load());
      setError('');

    } catch (loadError) {
      setError(loadError.message);

    } finally {
      setIsLoading(false);
    }
  }, [load]);

  useEffect(() => {
    reload();
  }, [reload]);

  return { items, isLoading, error, reload };
}


// US 93, US 94 ו-US 96 – מסך קשרי החברות: בקשות שהתקבלו, החברים, חיפוש ובקשות שנשלחו
function FriendsScreen({ token }) {
  const received = useServerList(
    useCallback(() => fetchReceivedFriendRequests(token), [token])
  );
  const sent = useServerList(
    useCallback(() => fetchSentFriendRequests(token), [token])
  );
  const friends = useServerList(
    useCallback(() => fetchFriends(token), [token])
  );


  // US 93: שליחה, ואחריה רענון הרשימה כדי שהבקשה תופיע בה
  const handleSendRequest = async (receiverId) => {
    await sendFriendRequest(receiverId, token);
    await sent.reload();
  };


  // US 94: אישור או דחייה, ואחריהם רענון הבקשות ורשימת החברים
  const handleRespond = async (requestId, action) => {
    if (action === 'accept') {
      await acceptFriendRequest(requestId, token);
    } else {
      await rejectFriendRequest(requestId, token);
    }

    await Promise.all([received.reload(), friends.reload()]);
  };


  return (
    <>
      <ReceivedFriendRequests
        requests={received.items}
        isLoading={received.isLoading}
        error={received.error}
        onRespond={handleRespond}
      />

      <div style={{ height: '20px' }} />

      <FriendsList
        friends={friends.items}
        isLoading={friends.isLoading}
        error={friends.error}
      />

      <div style={{ height: '20px' }} />

      <UserSearch
        token={token}
        sentRequests={sent.items}
        onSendRequest={handleSendRequest}
      />

      <div style={{ height: '20px' }} />

      <SentFriendRequests
        requests={sent.items}
        isLoading={sent.isLoading}
        error={sent.error}
      />
    </>
  );
}

export default FriendsScreen;
