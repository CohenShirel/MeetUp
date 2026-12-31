// פניות לשרת MeetUp

const SERVER_URL =
  process.env.REACT_APP_SERVER_URL || 'http://localhost:8000';


// US 191 – מי שמטפל בפקיעת ההתחברות. האפליקציה רושמת כאן פונקציה
// שמחזירה את המשתמשת למסך הכניסה, והיא נקראת מכל בקשה שמוחזרת 401.
let unauthorizedHandler = null;


export function onUnauthorized(handler) {
  unauthorizedHandler = handler;
}


// שליחת בקשה לשרת והחזרת התשובה, או זריקת שגיאה עם הודעה בעברית
async function request(path, { method = 'GET', body, token } = {}) {
  const headers = {};

  if (body) {
    headers['Content-Type'] = 'application/json';
  }

  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  let response;

  try {
    response = await fetch(`${SERVER_URL}${path}`, {
      method,
      headers,
      body: body ? JSON.stringify(body) : undefined
    });

  } catch (error) {
    console.error('Server request failed:', error);

    throw new Error('לא ניתן להתחבר לשרת');
  }

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    const error = new Error(errorMessage(data));

    // US 191 – קוד הסטטוס נשמר כדי שאפשר יהיה לזהות פקיעת התחברות
    error.status = response.status;

    // US 191 – בקשה ללא הזדהות תקפה מחזירה את המשתמשת למסך הכניסה
    if (response.status === 401 && unauthorizedHandler) {
      unauthorizedHandler(error.message);
    }

    throw error;
  }

  return data;
}


// המרת שגיאת השרת להודעה אחת שניתן להציג למשתמשת
function errorMessage(data) {
  if (typeof data.detail === 'string') {
    return data.detail;
  }

  if (Array.isArray(data.detail) && data.detail.length > 0) {
    return 'יש לבדוק את הפרטים שהוזנו';
  }

  return 'אירעה שגיאה';
}


// US 89 – יצירת חשבון משתמש חדש
export function register(details) {
  return request('/api/register', { method: 'POST', body: details });
}


// US 88 – התחברות למערכת באמצעות חשבון קיים
export function login(credentials) {
  return request('/api/login', { method: 'POST', body: credentials });
}


// US 90 – צפייה בפרופיל המשתמש
export function fetchMyProfile(token) {
  return request('/api/users/me', { token });
}


// US 91 – שמירת לשון הפנייה שנבחרה
export function updateMySalutation(salutation, token) {
  return request('/api/users/me/salutation', {
    method: 'PATCH',
    body: { salutation },
    token
  });
}


// US 92 – חיפוש משתמשים לפי כתובת דוא"ל
export function searchUserByEmail(email, token) {
  return request(
    `/api/users/search?email=${encodeURIComponent(email)}`,
    { token }
  );
}


// US 93 – שליחת בקשת חברות למשתמשת שנמצאה בחיפוש
export function sendFriendRequest(receiverId, token) {
  return request('/api/friends/requests', {
    method: 'POST',
    body: { receiver_id: Number(receiverId) },
    token
  });
}


// US 93 – בקשות החברות שהמשתמשת המחוברת שלחה
export function fetchSentFriendRequests(token) {
  return request('/api/friends/requests/sent', { token });
}


// US 94 – בקשות החברות שהתקבלו וממתינות לתשובה
export function fetchReceivedFriendRequests(token) {
  return request('/api/friends/requests/received', { token });
}


// US 94 – אישור בקשת חברות
export function acceptFriendRequest(requestId, token) {
  return request(
    `/api/friends/requests/${encodeURIComponent(requestId)}/accept`,
    { method: 'POST', token }
  );
}


// US 94 – דחיית בקשת חברות
export function rejectFriendRequest(requestId, token) {
  return request(
    `/api/friends/requests/${encodeURIComponent(requestId)}/reject`,
    { method: 'POST', token }
  );
}


// US 94 – רשימת החברים
export function fetchFriends(token) {
  return request('/api/friends', { token });
}


// US 97 – יצירת קבוצה חדשה
export function createGroup(group, token) {
  return request('/api/groups', { method: 'POST', body: group, token });
}


// US 100 – צפייה ברשימת הקבוצות שלי
export function fetchMyGroups(userId, token) {
  return request(`/api/users/${encodeURIComponent(userId)}/groups`, { token });
}


// US 102 – צפייה בפרטי קבוצה
export function fetchGroupDetails(groupId, token) {
  return request(`/api/groups/${encodeURIComponent(groupId)}`, { token });
}


// US 98 – עדכון פרטי קבוצה (רק למנהלת). נשלחים רק השדות שהשתנו
export function updateGroup(groupId, changes, token) {
  return request(`/api/groups/${encodeURIComponent(groupId)}`, {
    method: 'PATCH',
    body: changes,
    token
  });
}


// US 105 – הזמנת חברה לקבוצה
export function inviteToGroup(groupId, payload, token) {
  return request(`/api/groups/${encodeURIComponent(groupId)}/invite`, {
    method: 'POST',
    body: payload,
    token
  });
}

// US 105 – צירוף כמה חברים מרשימת החברים שלי לקבוצה (רק למנהלת)
export function addGroupMembers(groupId, userIds, token) {
  return request(`/api/groups/${encodeURIComponent(groupId)}/members`, {
    method: 'POST',
    body: { user_ids: userIds },
    token
  });
}

// US 104 – עזיבת קבוצה (חברה רגילה, לא היוצרת)
export function leaveGroup(groupId, token) {
  return request(`/api/groups/${encodeURIComponent(groupId)}/leave`, {
    method: 'DELETE',
    token
  });
}

// US 132 – האירועים שלי: מארגנת או משתתפת שאישרה הזמנה
export function fetchMyEvents(token) {
  return request('/api/me/events', { token });
}


// US 113 – יצירת אירוע עצמאי
export function createEvent(details, token) {
  return request('/api/events', { method: 'POST', body: details, token });
}


// US 113 – צפייה בפרטי אירוע
export function fetchEvent(eventId, token) {
  return request(`/api/events/${encodeURIComponent(eventId)}`, { token });
}

// US 179 (268) – שמירת ההצבעות שלי בסקר תאריכים
export function savePollVotes(eventId, optionIds, token) {
  return request(`/api/events/${encodeURIComponent(eventId)}/votes`, {
    method: 'PUT',
    body: { option_ids: optionIds },
    token
  });
}

// US 114 – הקבוצות שאני חברה בהן (לשיוך אירוע לקבוצות)
export function fetchGroupsIBelongTo(token) {
  return request('/api/me/groups', { token });
}


// US 115 – עריכת פרטי אירוע
export function updateEvent(eventId, changes, token) {
  return request(`/api/events/${encodeURIComponent(eventId)}`, {
    method: 'PATCH',
    body: changes,
    token
  });
}


// US 116 – ביטול סופי של אירוע, עם התראה לכל המוזמנות (למארגנת בלבד)
export function cancelEvent(eventId, token) {
  return request(`/api/events/${encodeURIComponent(eventId)}/cancel`, {
    method: 'POST',
    token
  });
}


// US 117 – מחיקת אירוע לצמיתות (למארגנת בלבד)
export function deleteEvent(eventId, token) {
  return request(`/api/events/${encodeURIComponent(eventId)}`, {
    method: 'DELETE',
    token
  });
}


// US 182 – הוספת מועד לסקר פתוח (למארגנת בלבד)
export function addDateOption(eventId, optionDatetime, token) {
  return request(`/api/events/${encodeURIComponent(eventId)}/date-options`, {
    method: 'POST',
    body: { option_datetime: optionDatetime },
    token
  });
}


// US 182 – קביעת המועד הסופי מתוך הסקר, וסגירת הסקר (למארגנת בלבד)
export function setFinalDate(eventId, optionId, token) {
  return request(`/api/events/${encodeURIComponent(eventId)}/final-date`, {
    method: 'POST',
    body: { option_id: optionId },
    token
  });
}


// US 121 – הזמנת משתמשת רשומה לאירוע לפי המייל שלה (למארגנת בלבד)
export function inviteToEvent(eventId, email, token) {
  return request(`/api/events/${encodeURIComponent(eventId)}/invitations`, {
    method: 'POST',
    body: { email },
    token
  });
}


// US 121 – רשימת המוזמנות לאירוע ומצב ההזמנה של כל אחת (למארגנת בלבד)
export function fetchEventInvitees(eventId, token) {
  return request(
    `/api/events/${encodeURIComponent(eventId)}/invitations`,
    { token }
  );
}


// US 127 – הסרת מוזמנת מהאירוע (למארגנת בלבד). הגישה שלה נשללת מיד
export function removeInvitee(eventId, userId, token) {
  return request(
    `/api/events/${encodeURIComponent(eventId)}/invitations/${encodeURIComponent(userId)}`,
    { method: 'DELETE', token }
  );
}


// US 125 – ההזמנות שלי שממתינות לאישור
export function fetchMyInvitations(token) {
  return request('/api/invitations/mine', { token });
}


// US 125 – אישור ההזמנה שלי לאירוע
export function acceptInvitation(eventId, token) {
  return request(`/api/events/${encodeURIComponent(eventId)}/accept`, {
    method: 'POST',
    token
  });
}


// US 168 – ההתראות שלי, מהחדשה לישנה, ומספר אלה שלא נקראו
export function fetchNotifications(token) {
  return request('/api/notifications', { token });
}


// US 168 – סימון כל ההתראות שלי כנקראו
export function markAllNotificationsRead(token) {
  return request('/api/notifications/read-all', { method: 'POST', token });
}


// US 169 – סימון התראה אחת כנקראה, בלחיצה עליה
export function markNotificationRead(notificationId, token) {
  return request(`/api/notifications/${notificationId}/read`, {
    method: 'POST',
    token
  });
}
