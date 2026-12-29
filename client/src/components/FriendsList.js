import React from 'react';

import friendsStyles from '../friendsStyles';
import Avatar from './Avatar';
import FriendsPanel from './FriendsPanel';


// US 96 / Task 231 – רשימת החברים במסך קשרי החברות
function FriendsList({ friends, isLoading, error }) {
  const isEmpty = !isLoading && !error && friends.length === 0;

  return (
    <FriendsPanel title="החברים שלי" count={friends.length}>
      {isLoading && (
        <p style={friendsStyles.placeholder}>טוען את רשימת החברים...</p>
      )}

      {error && <p style={friendsStyles.error}>{error}</p>}

      {/* הודעה כאשר הרשימה ריקה */}
      {isEmpty && (
        <p style={friendsStyles.placeholder}>
          עדיין אין חברים ברשימה. אפשר לחפש לפי מייל ולשלוח בקשה.
        </p>
      )}

      {friends.map((friend) => (
        <div key={friend.friendship_id} style={friendsStyles.row}>
          <Avatar fullName={friend.full_name} size={36} />

          <div style={friendsStyles.details}>
            <p style={friendsStyles.name}>{friend.full_name}</p>
            <p style={friendsStyles.email}>{friend.email}</p>
          </div>
        </div>
      ))}
    </FriendsPanel>
  );
}

export default FriendsList;
