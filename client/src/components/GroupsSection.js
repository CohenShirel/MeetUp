import React, { useEffect, useState } from 'react';

import styles from '../styles';
import EditGroupForm from './EditGroupForm';
import GroupPreview from './GroupPreview';
import {
  createGroup,
  fetchGroupDetails,
  fetchMyGroups,
  inviteToGroup
} from '../api';


// מנהלת הקבוצה היא מי שיצרה אותה, לפי העמודה owner_id
function isGroupAdmin(group, user) {
  return group.owner_id != null && String(group.owner_id) === String(user.id);
}


// סיפורי משתמש 97, 98, 99, 100, 102, 105 – ניהול קבוצות
// US 169 – כשמגיעים מהתראה על צירוף לקבוצה, הקבוצה נפתחת מיד
function GroupsSection({ token, user, openGroupId }) {
  const [groups, setGroups] = useState([]);
  const [groupName, setGroupName] = useState('');
  const [groupDescription, setGroupDescription] = useState('');
  const [groupIcon, setGroupIcon] = useState('👥');
  const [groupColor, setGroupColor] = useState('#4f46e5');
  const [groupMessage, setGroupMessage] = useState('');
  const [selectedGroup, setSelectedGroup] = useState(null);
  const [inviteEmail, setInviteEmail] = useState('');
  const [inviteMessage, setInviteMessage] = useState('');
  const [isEditing, setIsEditing] = useState(false);
  const [editMessage, setEditMessage] = useState('');

  // US 100 – טעינת הקבוצות של המשתמשת בכניסה
  useEffect(() => {
    let isMounted = true;

    fetchMyGroups(user.id, token)
      .then((data) => {
        if (isMounted) {
          setGroups(data);

          // US 169 קריטריון 2 – פתיחת הקבוצה שההתראה מצביעה עליה
          const target = (data || []).find(
            (group) => String(group.id) === String(openGroupId)
          );

          if (target) {
            setSelectedGroup(target);
          }
        }
      })
      .catch((error) => {
        if (isMounted) {
          setGroupMessage(error.message || 'טעינת הקבוצות נכשלה');
        }
      });

    return () => {
      isMounted = false;
    };
  }, [user.id, token, openGroupId]);

  // US 97 – יצירת קבוצה חדשה
  const handleCreateGroup = async (event) => {
    event.preventDefault();
    setGroupMessage('');

    const cleanName = groupName.trim();
    if (!cleanName) {
      setGroupMessage('צריך להזין שם לקבוצה');
      return;
    }

    try {
      const data = await createGroup(
        {
          name: cleanName,
          description: groupDescription.trim(),
          icon: groupIcon,
          color: groupColor,
          owner_id: String(user.id)
        },
        token
      );

      setGroups((current) => [data, ...current]);
      setGroupName('');
      setGroupDescription('');
      setGroupIcon('👥');
      setGroupColor('#4f46e5');
      setGroupMessage('הקבוצה נוצרה בהצלחה');
    } catch (error) {
      setGroupMessage(error.message || 'יצירת הקבוצה נכשלה');
    }
  };

  // US 102 – פתיחת פרטי קבוצה
  const handleSelectGroup = async (groupId) => {
    setGroupMessage('');
    try {
      const data = await fetchGroupDetails(groupId, token);
      setSelectedGroup(data);
      setIsEditing(false);
      setEditMessage('');
    } catch (error) {
      setGroupMessage(error.message || 'טעינת פרטי הקבוצה נכשלה');
    }
  };

  // US 98 – אחרי השמירה, הפרטים החדשים מוצגים בפרטי הקבוצה וברשימה
  const handleGroupSaved = (updated) => {
    setSelectedGroup((current) => ({ ...current, ...updated }));
    setGroups((current) => current.map((group) => (
      group.id === updated.id ? { ...group, ...updated } : group
    )));
    setIsEditing(false);
    setEditMessage('פרטי הקבוצה עודכנו');
  };

  // US 105 – הזמנת חברה לקבוצה
  const handleInviteMember = async (event) => {
    event.preventDefault();
    setInviteMessage('');

    const cleanEmail = inviteEmail.trim().toLowerCase();
    if (!cleanEmail) {
      setInviteMessage('יש להזין כתובת מייל');
      return;
    }

    try {
      const data = await inviteToGroup(
        selectedGroup.id,
        {
          requester_id: String(user.id),
          email: cleanEmail
        },
        token
      );

      setInviteEmail('');
      setInviteMessage(data.message || 'המשתמשת הוזמנה לקבוצה בהצלחה');
    } catch (error) {
      setInviteMessage(error.message || 'הזמנת המשתמשת נכשלה');
    }
  };

  return (
    <section style={{ ...styles.wideCard, marginTop: '24px' }}>
      <h2 style={styles.sectionTitle}>הקבוצות שלי</h2>
      <p style={styles.sectionSubtitle}>
        יצירת קבוצה חדשה, צפייה בפרטי קבוצה והזמנת חברות
      </p>

      {selectedGroup ? (
        <div
          style={{
            borderRight: `6px solid ${selectedGroup.color}`,
            padding: '16px',
            background: '#fbfbfe',
            borderRadius: '14px',
            border: '1px solid #e3e5f0'
          }}
        >
          <h3 style={{ margin: '0 0 10px' }}>
            {selectedGroup.icon} {selectedGroup.name}
          </h3>

          <p style={styles.detailRow}>
            {selectedGroup.description || 'אין תיאור לקבוצה'}
          </p>

          <p style={styles.detailRow}>
            <strong>מנהלת / יוצרת:</strong>{' '}
            {selectedGroup.owner_name}
          </p>

          <p style={styles.detailRow}>
            <strong>חברות בקבוצה:</strong>{' '}
            {selectedGroup.members_count ?? 1}
          </p>

          <p style={styles.detailRow}>
            <strong>אירועים בקבוצה:</strong>{' '}
            {selectedGroup.events_count ?? 0}
          </p>

          {editMessage && !isEditing && (
            <p aria-live="polite" style={styles.message}>{editMessage}</p>
          )}

          {isGroupAdmin(selectedGroup, user) && !isEditing && (
            <button
              type="button"
              style={{ ...styles.ghostButton, marginTop: '10px' }}
              onClick={() => {
                setEditMessage('');
                setIsEditing(true);
              }}
            >
              עריכת פרטי הקבוצה
            </button>
          )}

          {isGroupAdmin(selectedGroup, user) && isEditing && (
            <EditGroupForm
              group={selectedGroup}
              token={token}
              onSaved={handleGroupSaved}
              onCancel={() => setIsEditing(false)}
            />
          )}

          {isGroupAdmin(selectedGroup, user) && !isEditing && (
            <form
              onSubmit={handleInviteMember}
              style={{
                marginTop: '16px',
                paddingTop: '14px',
                borderTop: '1px solid #ecedf5'
              }}
            >
              <label style={styles.label} htmlFor="inviteEmail">
                הזמנת חברה לפי מייל
              </label>
              <input
                id="inviteEmail"
                type="email"
                style={styles.input}
                placeholder="friend@example.com"
                value={inviteEmail}
                onChange={(event) => setInviteEmail(event.target.value)}
                required
              />
              <button type="submit" style={styles.primaryButton}>
                הזמנה לקבוצה
              </button>
              {inviteMessage && (
                <p aria-live="polite" style={styles.message}>
                  {inviteMessage}
                </p>
              )}
            </form>
          )}

          <button
            type="button"
            style={{ ...styles.ghostButton, marginTop: '14px' }}
            onClick={() => {
              setSelectedGroup(null);
              setIsEditing(false);
              setEditMessage('');
              setInviteEmail('');
              setInviteMessage('');
            }}
          >
            חזרה לרשימת הקבוצות
          </button>
        </div>
      ) : (
        <>
          <form onSubmit={handleCreateGroup}>
            <label style={styles.label} htmlFor="groupName">
              שם הקבוצה
            </label>
            <input
              id="groupName"
              style={styles.input}
              placeholder="לדוגמה: חברות מהלימודים"
              value={groupName}
              onChange={(event) => setGroupName(event.target.value)}
              required
              maxLength={80}
            />

            <label style={styles.label} htmlFor="groupDescription">
              תיאור הקבוצה
            </label>
            <textarea
              id="groupDescription"
              style={{ ...styles.input, minHeight: '76px', resize: 'vertical' }}
              placeholder="כמה מילים על הקבוצה..."
              value={groupDescription}
              onChange={(event) => setGroupDescription(event.target.value)}
              maxLength={500}
            />

            <div style={styles.choiceRow}>
              <div style={{ flex: 1 }}>
                <label style={styles.label} htmlFor="groupIcon">
                  סמל
                </label>
                <select
                  id="groupIcon"
                  style={styles.input}
                  value={groupIcon}
                  onChange={(event) => setGroupIcon(event.target.value)}
                >
                  <option value="👥">👥 אנשים</option>
                  <option value="🎨">🎨 יצירה</option>
                  <option value="⚽">⚽ ספורט</option>
                  <option value="📚">📚 לימוד</option>
                </select>
              </div>

              <div style={{ flex: 1 }}>
                <label style={styles.label} htmlFor="groupColor">
                  צבע הקבוצה
                </label>
                <input
                  id="groupColor"
                  type="color"
                  style={{ ...styles.input, height: '48px', padding: '4px' }}
                  value={groupColor}
                  onChange={(event) => setGroupColor(event.target.value)}
                />
              </div>
            </div>

            {/* US 99 – תצוגה מקדימה לפני היצירה */}
            <GroupPreview
              name={groupName}
              description={groupDescription}
              icon={groupIcon}
              color={groupColor}
            />

            <button
              type="submit"
              style={{ ...styles.primaryButton, marginTop: '18px' }}
            >
              יצירת קבוצה
            </button>
          </form>

          {groupMessage && (
            <p aria-live="polite" style={styles.message}>
              {groupMessage}
            </p>
          )}

          {groups.length === 0 ? (
            <p style={{ ...styles.muted, textAlign: 'center', marginTop: '18px' }}>
              עדיין אין לך קבוצות. צרו קבוצה ראשונה למעלה!
            </p>
          ) : (
            <ul style={{ listStyle: 'none', padding: 0, marginTop: '18px' }}>
              {groups.map((group) => {
                const isOwner = isGroupAdmin(group, user);

                return (
                  <li
                    key={group.id}
                    style={{
                      borderRight: `6px solid ${group.color}`,
                      padding: '14px',
                      marginBottom: '10px',
                      background: '#fbfbfe',
                      borderRadius: '12px',
                      border: '1px solid #e3e5f0'
                    }}
                  >
                    <div
                      style={{
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center'
                      }}
                    >
                      <span>
                        <span>{group.icon}</span> <strong>{group.name}</strong>
                      </span>
                      {isOwner && (
                        <small style={styles.badge}>מנהלת</small>
                      )}
                    </div>

                    {group.description && (
                      <p style={{ margin: '6px 0 0', fontSize: '14px' }}>
                        {group.description}
                      </p>
                    )}

                    <small
                      style={{
                        ...styles.muted,
                        display: 'block',
                        marginTop: '6px'
                      }}
                    >
                      חברות: {group.members_count ?? 1} · אירועים:{' '}
                      {group.events_count ?? 0}
                    </small>

                    <button
                      type="button"
                      style={{
                        ...styles.linkButton,
                        marginRight: 0,
                        marginTop: '8px',
                        padding: 0
                      }}
                      onClick={() => handleSelectGroup(group.id)}
                    >
                      צפייה בפרטים
                    </button>
                  </li>
                );
              })}
            </ul>
          )}
        </>
      )}
    </section>
  );
}

export default GroupsSection;