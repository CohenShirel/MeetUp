import React from 'react';

import friendsStyles from '../friendsStyles';
import FriendsPanel from './FriendsPanel';
import PersonRow from './PersonRow';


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
        <PersonRow
          key={friend.friendship_id}
          name={friend.full_name}
          email={friend.email}
        />
      ))}
    </FriendsPanel>
  );
}

export default FriendsList;
