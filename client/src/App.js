import React, { useEffect, useState } from 'react';

import styles from './styles';
import { onUnauthorized } from './api';
import { welcome } from './texts';
import AuthScreen from './components/AuthScreen';
import ComingSoon from './components/ComingSoon';
import EventsPage from './components/EventsPage';
import FriendsScreen from './components/FriendsScreen';
import HomeScreen from './components/HomeScreen';
import GroupsSection from './components/GroupsSection';
import NavBar from './components/NavBar';
import ProfileScreen from './components/ProfileScreen';


// US 191 קריטריון 1 – פריטי תפריט הניווט הקבוע
const SCREENS = [
  { key: 'home', label: 'ראשי' },
  { key: 'groups', label: 'קבוצות' },
  { key: 'events', label: 'אירועים' },
  { key: 'friends', label: 'חברים' },
  { key: 'notifications', label: 'התראות', comingSoon: true }
];


function App() {
  // הטוקן נשמר בזיכרון האפליקציה בלבד ואינו נכתב לאחסון הדפדפן
  const [session, setSession] = useState(null);
  const [screen, setScreen] = useState('home');
  const [notice, setNotice] = useState('');
  const [visit, setVisit] = useState(0);


  // US 191 – כל בקשה שמוחזרת 401 מחזירה אותנו למסך הכניסה
  useEffect(() => {
    onUnauthorized((message) => {
      setSession(null);
      setScreen('home');
      setNotice(message || 'תוקף ההתחברות פג, יש להתחבר מחדש');
    });

    return () => onUnauthorized(null);
  }, []);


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
      return <EventsPage key={visit} token={session.access_token} />;
    }

    // קריטריון 4: פריט שעדיין אין לו מסך מציג "בקרוב"
    if (screen === 'notifications') {
      return (
        <ComingSoon
          title="התראות"
          description="מרכז ההתראות, כולל הודעות על ביטול אירוע"
        />
      );
    }

    if (screen === 'groups') {
      return <GroupsSection token={session.access_token} user={session.user} />;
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


  return (
    <div style={styles.app}>
      <NavBar
        screens={SCREENS}
        currentScreen={screen}
        onSelect={openScreen}
        token={session.access_token}
        user={session.user}
        onLogout={logout}
        onOpenProfile={() => setScreen('profile')}
      />

      <main style={styles.content}>
        <p style={styles.tagline}>{session.message}</p>

        {renderScreen()}
      </main>
    </div>
  );
}

export default App;
