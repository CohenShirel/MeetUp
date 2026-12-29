import React, { useCallback, useEffect, useRef, useState } from 'react';

import styles from './styles';
import {
  fetchNotifications,
  markAllNotificationsRead,
  markNotificationRead,
  onUnauthorized
} from './api';
import { welcome } from './texts';
import AuthScreen from './components/AuthScreen';
import EventsPage from './components/EventsPage';
import FriendsScreen from './components/FriendsScreen';
import HomeScreen from './components/HomeScreen';
import GroupsSection from './components/GroupsSection';
import NavBar from './components/NavBar';
import NotificationsScreen from './components/NotificationsScreen';
import ProfileScreen from './components/ProfileScreen';
import useIsPhone from './useIsPhone';


// US 191 קריטריון 1 – פריטי תפריט הניווט הקבוע
const SCREENS = [
  { key: 'home', label: 'ראשי' },
  { key: 'groups', label: 'קבוצות' },
  { key: 'events', label: 'אירועים' },
  { key: 'friends', label: 'חברים' },
  { key: 'notifications', label: 'התראות' }
];


const NO_NOTIFICATIONS = {
  items: [],
  unreadCount: 0,
  isLoading: true,
  error: ''
};


// US 169 קריטריון 2 – מסך היעד של כל סוג התראה.
// התראה על אירוע שבוטל אינה מובילה לשום מקום, ולכן המשתמשת
// נשארת במסך ההתראות.
function destinationOf(notification) {
  const targetId = notification.target_id;

  if (notification.type === 'friend_request') {
    return { screen: 'friends' };
  }

  if (notification.type === 'group_added' && targetId) {
    return { screen: 'groups', groupId: targetId };
  }

  const isEvent =
    notification.type === 'event_invitation' ||
    notification.type === 'event_reminder';

  if (isEvent && targetId) {
    return { screen: 'events', eventId: targetId };
  }

  return null;
}


// מסכים עם כותרת משלהם, שבהם לא מוצגת שורת הברכה
const SCREENS_WITHOUT_TAGLINE = ['notifications', 'friends'];

// US 263 – מסך החברים רחב יותר, כדי ששני הטורים ייכנסו זה לצד זה
const friendsContent = {
  ...styles.content,
  maxWidth: '1080px',
  boxSizing: 'border-box',
  padding: '28px 20px 40px'
};

const friendsPhoneContent = {
  ...friendsContent,
  padding: '20px 12px 32px'
};


function App() {
  const isPhone = useIsPhone();

  // הטוקן נשמר בזיכרון האפליקציה בלבד ואינו נכתב לאחסון הדפדפן
  const [session, setSession] = useState(null);
  const [screen, setScreen] = useState('home');
  const [notice, setNotice] = useState('');
  const [visit, setVisit] = useState(0);
  const [notifications, setNotifications] = useState(NO_NOTIFICATIONS);

  // US 169 – היעד שנפתח בעקבות לחיצה על התראה
  const [target, setTarget] = useState(null);
  const lastRequest = useRef(0);

  const token = session?.access_token;


  // US 191 – כל בקשה שמוחזרת 401 מחזירה אותנו למסך הכניסה
  useEffect(() => {
    onUnauthorized((message) => {
      setSession(null);
      setScreen('home');
      setNotice(message || 'תוקף ההתחברות פג, יש להתחבר מחדש');
    });

    return () => onUnauthorized(null);
  }, []);


  // US 168 – ההתראות נטענות כאן, כי גם המסך וגם המונה שבסרגל מציגים אותן.
  // תשובה של בקשה ישנה לא דורסת תשובה חדשה יותר.
  const loadNotifications = useCallback(async () => {
    lastRequest.current += 1;
    const requestNumber = lastRequest.current;
    let result;

    try {
      const data = await fetchNotifications(token);

      result = {
        items: data.notifications,
        unreadCount: data.unread_count,
        isLoading: false,
        error: ''
      };

    } catch (requestError) {
      result = { isLoading: false, error: requestError.message };
    }

    if (requestNumber === lastRequest.current) {
      setNotifications((current) => ({ ...current, ...result }));
    }
  }, [token]);


  // קריטריון 1 – המונה מתעדכן בכניסה למערכת ובכל מעבר בין מסכים
  useEffect(() => {
    if (token) {
      loadNotifications();

    } else {
      lastRequest.current += 1;
      setNotifications(NO_NOTIFICATIONS);
    }
  }, [token, screen, visit, loadNotifications]);


  const handleMarkAllRead = async () => {
    await markAllNotificationsRead(token);
    await loadNotifications();
  };


  // US 169 קריטריון 1 – לחיצה על התראה מסמנת אותה כנקראה,
  // והמונה מתעדכן מהשרת. קריטריון 2 – ואז נפתח מסך היעד.
  const handleOpenNotification = async (notification) => {
    if (!notification.is_read) {
      try {
        await markNotificationRead(notification.id, token);

      } catch (requestError) {
        // ההתראה נשארת כפי שהיא, והמעבר למסך היעד עדיין מתבצע
        console.error(requestError);
      }
    }

    await loadNotifications();

    const destination = destinationOf(notification);

    if (!destination) {
      return;
    }

    setTarget(destination);
    setScreen(destination.screen);
    setVisit((current) => current + 1);
  };


  const handleAuthenticated = (data) => {
    setNotice('');
    setScreen('home');
    setSession(data);
  };


  // US 91 – שינוי לשון הפנייה מתעדכן מיד בכל המסכים
  const applySalutation = (salutation) => {
    setSession((current) => {
      if (!current) {
        return current;
      }

      const user = { ...current.user, salutation };

      return {
        ...current,
        user,
        message: welcome(salutation, user.full_name)
      };
    });
  };


  // לחיצה בתפריט פותחת את המסך מההתחלה, גם אם כבר נמצאים בו
  // (למשל "אירועים" מתוך עמוד אירוע מחזירה לרשימה)
  const openScreen = (key) => {
    // US 169 – מעבר יזום בתפריט אינו ממשיך ליעד של התראה קודמת
    setTarget(null);
    setScreen(key);
    setVisit((current) => current + 1);
  };


  const logout = () => {
    setSession(null);
    setScreen('home');
    setNotice('');
  };


  // US 191 קריטריון קבלה: בלי התחברות תקפה אין גישה לאף מסך פנימי
  if (!session) {
    return (
      <div style={styles.app}>
        <AuthScreen onAuthenticated={handleAuthenticated} notice={notice} />
      </div>
    );
  }


  const renderScreen = () => {
    if (screen === 'home') {
      return <HomeScreen user={session.user} onSelect={setScreen} />;
    }

    if (screen === 'events') {
      return (
        <EventsPage
          key={visit}
          token={session.access_token}
          user={session.user}
          openEventId={target?.screen === 'events' ? target.eventId : null}
        />
      );
    }

    if (screen === 'notifications') {
      return (
        <NotificationsScreen
          key={visit}
          notifications={notifications.items}
          unreadCount={notifications.unreadCount}
          isLoading={notifications.isLoading}
          error={notifications.error}
          onMarkAllRead={handleMarkAllRead}
          onOpenNotification={handleOpenNotification}
        />
      );
    }

    if (screen === 'groups') {
      return (
        <GroupsSection
          key={visit}
          token={session.access_token}
          user={session.user}
          openGroupId={target?.screen === 'groups' ? target.groupId : null}
        />
      );
    }

    if (screen === 'friends') {
      return <FriendsScreen token={session.access_token} />;
    }

    if (screen === 'profile') {
      return (
        <ProfileScreen
          token={session.access_token}
          onSalutationChanged={applySalutation}
        />
      );
    }

    return <HomeScreen user={session.user} onSelect={setScreen} />;
  };


  const friendsStyle = isPhone ? friendsPhoneContent : friendsContent;
  const contentStyle = screen === 'friends' ? friendsStyle : styles.content;


  return (
    <div style={styles.app}>
      <NavBar
        screens={SCREENS}
        currentScreen={screen}
        onSelect={openScreen}
        unreadCount={notifications.unreadCount}
        token={session.access_token}
        user={session.user}
        onLogout={logout}
        onOpenProfile={() => setScreen('profile')}
      />

      <main style={contentStyle}>
        {!SCREENS_WITHOUT_TAGLINE.includes(screen) && (
          <p style={styles.tagline}>{session.message}</p>
        )}

        {renderScreen()}
      </main>
    </div>
  );
}

export default App;
