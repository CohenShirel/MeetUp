import React, { useState } from 'react';

import styles from '../styles';


// US 168 קריטריון 2 – שם, צבע וסמל לכל סוג התראה
const KINDS = {
  friend_request: {
    label: 'בקשת חברות',
    background: '#f3eaff',
    color: '#7c3aed',
    icon: 'M15 20v-1.5a4 4 0 0 0-4-4H7a4 4 0 0 0-4 4V20M9 4.5a3.3 3.3 0 1 0 0 6.6a3.3 3.3 0 0 0 0-6.6M18.5 8v6M15.5 11h6'
  },

  group_added: {
    label: 'קבוצה',
    background: '#e6ecff',
    color: '#4338ca',
    icon: 'M16 19v-1.5a3.5 3.5 0 0 0-3.5-3.5h-5A3.5 3.5 0 0 0 4 17.5V19M10 4.8a3.2 3.2 0 1 0 0 6.4a3.2 3.2 0 0 0 0-6.4M20 19v-1.5a3.5 3.5 0 0 0-2.6-3.4M15.5 5.2a3.2 3.2 0 0 1 0 5.6'
  },

  event_invitation: {
    label: 'הזמנה לאירוע',
    background: '#fde8f3',
    color: '#b0196b',
    icon: 'M4 6h16v13H4zM4 7l8 6l8-6'
  },

  event_reminder: {
    label: 'תזכורת',
    background: '#fef3d6',
    color: '#93500a',
    icon: 'M12 4a8 8 0 1 0 0 16a8 8 0 0 0 0-16M12 8v4.5l3 1.8'
  },

  event_cancelled: {
    label: 'אירוע בוטל',
    background: '#fee9e7',
    color: '#b42318',
    icon: 'M5 6h14v14H5zM5 10h14M9 3.5V7M15 3.5V7M10 13l4 4M14 13l-4 4'
  }
};

const BELL_ICON = 'M6 16V11a6 6 0 0 1 12 0v5l1.5 2h-15zM10 21h4';

const TODAY = 'היום';
const YESTERDAY = 'אתמול';
const EARLIER = 'מוקדם יותר';


// לאיזו קבוצת ימים ההתראה שייכת, לפי השעון של המשתמשת
function dayOf(date, now) {
  const yesterday = new Date(now);
  yesterday.setDate(now.getDate() - 1);

  if (date.toDateString() === now.toDateString()) {
    return TODAY;
  }

  return date.toDateString() === yesterday.toDateString()
    ? YESTERDAY
    : EARLIER;
}


// "לפני 5 דקות", "אתמול, 18:20" או "23 בדצמבר"
function formatTime(date, now) {
  const day = dayOf(date, now);

  if (day === YESTERDAY) {
    const time = date.toLocaleTimeString('he-IL', {
      hour: '2-digit',
      minute: '2-digit'
    });

    return `${YESTERDAY}, ${time}`;
  }

  if (day === EARLIER) {
    return date.toLocaleDateString('he-IL', {
      day: 'numeric',
      month: 'long',
      year: date.getFullYear() === now.getFullYear() ? undefined : 'numeric'
    });
  }

  const minutes = Math.floor((now - date) / 60000);
  const hours = Math.floor(minutes / 60);

  if (minutes < 1) {
    return 'עכשיו';
  }

  if (hours < 1) {
    return minutes === 1 ? 'לפני דקה' : `לפני ${minutes} דקות`;
  }

  if (hours === 1) {
    return 'לפני שעה';
  }

  return hours === 2 ? 'לפני שעתיים' : `לפני ${hours} שעות`;
}


function summaryOf(unreadCount) {
  if (unreadCount === 0) {
    return 'אין התראות חדשות';
  }

  return unreadCount === 1
    ? 'התראה אחת שעוד לא נקראה'
    : `${unreadCount} התראות שעוד לא נקראו`;
}


function Icon({ path, size }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d={path} />
    </svg>
  );
}


function NotificationCard({ notification, now, onOpen }) {
  const kind = KINDS[notification.type] || {
    label: 'התראה',
    background: '#f3eaff',
    color: '#7c3aed',
    icon: BELL_ICON
  };
  const isNew = !notification.is_read;

  // US 169 – לחיצה על ההתראה מסמנת אותה כנקראה ומעבירה למסך היעד
  const open = () => onOpen && onOpen(notification);

  const openWithKeyboard = (keyEvent) => {
    if (keyEvent.key === 'Enter' || keyEvent.key === ' ') {
      keyEvent.preventDefault();
      open();
    }
  };

  return (
    <article
      role="button"
      tabIndex={0}
      onClick={open}
      onKeyDown={openWithKeyboard}
      style={{
        ...screenStyles.card,
        ...(isNew ? screenStyles.newCard : {}),
        cursor: 'pointer'
      }}
    >
      <span
        style={{
          ...screenStyles.icon,
          background: kind.background,
          color: kind.color
        }}
      >
        <Icon path={kind.icon} size={21} />
      </span>

      <div style={screenStyles.cardText}>
        <p
          style={{
            ...screenStyles.message,
            fontWeight: isNew ? 'bold' : 'normal'
          }}
        >
          {notification.message}
        </p>

        <p style={screenStyles.details}>
          {kind.label} · {formatTime(new Date(notification.created_at), now)}
        </p>
      </div>

      {isNew && (
        <span role="img" aria-label="לא נקראה" style={screenStyles.dot} />
      )}
    </article>
  );
}


// US 168 – מסך ההתראות. הרשימה והמונה נטענים ב-App, כי גם הסרגל מציג אותם.
function NotificationsScreen({
  notifications,
  unreadCount,
  isLoading,
  error,
  onMarkAllRead,
  onOpenNotification
}) {
  const [onlyUnread, setOnlyUnread] = useState(false);
  const [isMarking, setIsMarking] = useState(false);
  const [markError, setMarkError] = useState('');


  // קריטריון 3 – סימון הכול כנקרא
  const markAll = async () => {
    setIsMarking(true);
    setMarkError('');

    try {
      await onMarkAllRead();

    } catch (requestError) {
      setMarkError(requestError.message);

    } finally {
      setIsMarking(false);
    }
  };


  const now = new Date();
  const hasAny = notifications.length > 0;

  // קריטריון 3 – הצגת ההתראות שלא נקראו בלבד
  const shown = onlyUnread
    ? notifications.filter((notification) => !notification.is_read)
    : notifications;

  const days = [TODAY, YESTERDAY, EARLIER]
    .map((title) => ({
      title,
      items: shown.filter(
        (notification) =>
          dayOf(new Date(notification.created_at), now) === title
      )
    }))
    .filter((day) => day.items.length > 0);

  const filters = [
    { label: 'כל ההתראות', value: false },
    { label: 'רק שלא נקראו', value: true }
  ];


  return (
    <section style={screenStyles.screen}>
      <div style={screenStyles.header}>
        <div>
          <h2 style={styles.sectionTitle}>התראות</h2>

          <p style={screenStyles.summary}>
            {isLoading ? 'ההתראות בטעינה...' : summaryOf(unreadCount)}
          </p>
        </div>

        {unreadCount > 0 && (
          <button
            type="button"
            disabled={isMarking}
            style={{
              ...styles.ghostButton,
              minHeight: '44px',
              opacity: isMarking ? 0.6 : 1
            }}
            onClick={markAll}
          >
            סימון הכול כנקרא
          </button>
        )}
      </div>

      {(error || markError) && (
        <p role="alert" style={styles.errorText}>{error || markError}</p>
      )}

      {hasAny && (
        <div role="group" aria-label="סינון התראות" style={screenStyles.filter}>
          {filters.map((filter) => {
            const isActive = filter.value === onlyUnread;

            return (
              <button
                key={filter.label}
                type="button"
                aria-pressed={isActive}
                style={{
                  ...screenStyles.filterButton,
                  ...(isActive ? screenStyles.activeFilterButton : {})
                }}
                onClick={() => setOnlyUnread(filter.value)}
              >
                {filter.label}
              </button>
            );
          })}
        </div>
      )}

      {days.map((day) => (
        <div key={day.title}>
          <h3 style={screenStyles.dayTitle}>{day.title}</h3>

          {day.items.map((notification) => (
            <NotificationCard
              key={notification.id}
              notification={notification}
              now={now}
              onOpen={onOpenNotification}
            />
          ))}
        </div>
      ))}

      {!isLoading && !error && shown.length === 0 && (
        <div style={screenStyles.empty}>
          <span style={{ color: '#7c3aed' }}>
            <Icon path={BELL_ICON} size={40} />
          </span>

          <p style={screenStyles.emptyTitle}>
            {hasAny ? 'הכול נקרא' : 'עדיין אין התראות'}
          </p>

          <p style={screenStyles.summary}>
            {hasAny
              ? 'התראות חדשות יופיעו כאן.'
              : 'כאן יופיעו בקשות חברות, הזמנות לאירועים, צירוף לקבוצות ותזכורות.'}
          </p>
        </div>
      )}
    </section>
  );
}


const screenStyles = {
  // בטלפון הריווח קטן יותר, כדי שיישאר מקום להתראות
  screen: {
    ...styles.wideCard,
    padding: 'clamp(18px, 4vw, 28px)'
  },

  header: {
    display: 'flex',
    alignItems: 'flex-start',
    justifyContent: 'space-between',
    gap: '12px 6px',
    flexWrap: 'wrap'
  },

  summary: {
    margin: 0,
    color: '#666b8e',
    fontSize: '14px'
  },

  filter: {
    display: 'flex',
    maxWidth: '340px',
    marginTop: '20px',
    padding: '5px',
    borderRadius: '14px',
    background: '#f1f2f9'
  },

  filterButton: {
    flex: 1,
    minHeight: '40px',
    border: 'none',
    borderRadius: '10px',
    background: 'transparent',
    color: '#5f6488',
    fontSize: '15px',
    fontFamily: 'inherit',
    cursor: 'pointer'
  },

  activeFilterButton: {
    background: '#ffffff',
    color: '#7c3aed',
    fontWeight: 'bold'
  },

  dayTitle: {
    margin: '26px 0 0',
    color: '#666b8e',
    fontSize: '14px',
    fontWeight: 'bold'
  },

  card: {
    display: 'flex',
    alignItems: 'center',
    gap: '14px',
    marginTop: '12px',
    padding: '14px 16px',
    borderRadius: '14px',
    border: '1px solid #e3e5f0',
    background: '#ffffff'
  },

  newCard: {
    border: '1px solid #e4ccfb',
    background: '#fbf5ff'
  },

  icon: {
    flex: 'none',
    width: '42px',
    height: '42px',
    borderRadius: '50%',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center'
  },

  cardText: {
    flex: 1,
    minWidth: 0
  },

  message: {
    margin: '0 0 4px',
    fontSize: '15px',
    lineHeight: 1.45,
    overflowWrap: 'anywhere'
  },

  details: {
    margin: 0,
    color: '#666b8e',
    fontSize: '13px'
  },

  dot: {
    flex: 'none',
    width: '10px',
    height: '10px',
    borderRadius: '50%',
    background: '#9333ea'
  },

  empty: {
    marginTop: '22px',
    padding: '40px 20px',
    borderRadius: '14px',
    border: '1px dashed #d5d8ea',
    background: '#fbfbfe',
    textAlign: 'center'
  },

  emptyTitle: {
    margin: '10px 0 6px',
    color: '#4a4f73',
    fontSize: '16px',
    fontWeight: 'bold'
  }
};

export default NotificationsScreen;
