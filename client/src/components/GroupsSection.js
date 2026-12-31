import React, { useEffect, useState } from 'react';

import styles from '../styles';
import EditGroupForm from './EditGroupForm';
import GroupPreview from './GroupPreview';
import {
  addGroupMembers,
  createGroup,
  fetchFriends,
  fetchGroupDetails,
  fetchMyGroups,
  leaveGroup
} from '../api';


// מנהלת הקבוצה היא מי שיצרה אותה, לפי העמודה owner_id
function isGroupAdmin(group, user) {
  return group.owner_id != null && String(group.owner_id) === String(user.id);
}


// סיפורי משתמש 97, 98, 99, 100, 102, 105 – ניהול קבוצות
// US 169 – כשמגיעים מהתראה על צירוף לקבוצה, הקבוצה נפתחת מיד
function GroupsSection({ token, user, openGroupId, onOpenEvent }) {
  const [groups, setGroups] = useState([]);
  const [groupName, setGroupName] = useState('');
  const [groupDescription, setGroupDescription] = useState('');
  const [groupIcon, setGroupIcon] = useState('👥');
  const [groupColor, setGroupColor] = useState('#4f46e5');
  const [groupMessage, setGroupMessage] = useState('');
  const [selectedGroup, setSelectedGroup] = useState(null);

  // US 105 (TASK 257) – רשימת חברים לצירוף לקבוצה (בחירה מרובה)
  const [friends, setFriends] = useState([]);
  const [selectedFriendIds, setSelectedFriendIds] = useState([]);
  const [loadingFriends, setLoadingFriends] = useState(false);
  const [addingMembers, setAddingMembers] = useState(false);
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

  // US 105 (TASK 257) – טעינת רשימת החברים כשמנהלת פותחת קבוצה
  useEffect(() => {
    if (!selectedGroup || !isGroupAdmin(selectedGroup, user)) {
      return;
    }

    let isMounted = true;
    setLoadingFriends(true);

    fetchFriends(token)
      .then((data) => {
        if (isMounted) {
          setFriends(Array.isArray(data) ? data : []);
        }
      })
      .catch((error) => {
        if (isMounted) {
          setInviteMessage(error.message || 'טעינת רשימת החברים נכשלה');
        }
      })
      .finally(() => {
        if (isMounted) {
          setLoadingFriends(false);
        }
      });

    return () => {
      isMounted = false;
    };
  }, [selectedGroup?.id, token, user]);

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
    setInviteMessage('');
    setSelectedFriendIds([]);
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

  // סימון או ביטול סימון של חברה ברשימה
  const toggleFriendSelection = (friendId) => {
    const strId = String(friendId);
    setSelectedFriendIds((current) => (
      current.includes(strId)
        ? current.filter((id) => id !== strId)
        : [...current, strId]
    ));
  };

  // US 105 (TASK 257) – צירוף החברות שנבחרו לקבוצה
  const handleAddMembers = async () => {
    if (selectedFriendIds.length === 0) {
      setInviteMessage('יש לבחור לפחות חברה אחת לצירוף');
      return;
    }

    setInviteMessage('');
    setAddingMembers(true);

    try {
      const data = await addGroupMembers(
        selectedGroup.id,
        selectedFriendIds,
        token
      );

      setSelectedFriendIds([]);
      setInviteMessage(data.message || 'החברות צורפו לקבוצה בהצלחה');

      // רענון פרטי הקבוצה כדי שהחברות החדשות ומספר החברות יתעדכנו מיד
      const updatedGroup = await fetchGroupDetails(selectedGroup.id, token);
      setSelectedGroup(updatedGroup);
      setGroups((current) => current.map((group) => (
        group.id === updatedGroup.id ? { ...group, ...updatedGroup } : group
      )));
    } catch (error) {
      setInviteMessage(error.message || 'צירוף החברות לקבוצה נכשל');
    } finally {
      setAddingMembers(false);
    }
  };

  // US 104 – עזיבת קבוצה עם אישור (לחברה רגילה בלבד, לא למנהלת)
  const handleLeaveGroup = async () => {
    const confirmed = window.confirm(
      `האם את בטוחה שברצונך לעזוב את הקבוצה "${selectedGroup.name}"?`
    );

    if (!confirmed) {
      return;
    }

    setGroupMessage('');
    try {
      const data = await leaveGroup(selectedGroup.id, token);
      setGroups((current) =>
        current.filter((group) => group.id !== selectedGroup.id)
      );
      setSelectedGroup(null);
      setIsEditing(false);
      setEditMessage('');
      setSelectedFriendIds([]);
      setInviteMessage('');
      setGroupMessage(data.message || 'עזבת את הקבוצה בהצלחה');
    } catch (error) {
      setGroupMessage(error.message || 'עזיבת הקבוצה נכשלה');
    }
  };

  // סינון החברים שכבר נמצאים בקבוצה
  const existingMemberIds = new Set(
    (selectedGroup?.members || []).map((member) => String(member.id))
  );
  if (selectedGroup?.owner_id != null) {
    existingMemberIds.add(String(selectedGroup.owner_id));
  }
  const availableFriends = friends.filter(
    (friend) => !existingMemberIds.has(String(friend.id))
  );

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

          {/* US 102 (TASK 255) – רשימת חברות הקבוצה עם סימון יוצרת ומנהלת */}
          <div style={{ marginTop: '14px' }}>
            <strong>חברות הקבוצה:</strong>
            <ul style={{ listStyle: 'none', padding: 0, margin: '8px 0 0' }}>
              {(selectedGroup.members || []).map((member) => (
                <li
                  key={member.id}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '8px',
                    padding: '6px 0',
                    borderBottom: '1px solid #f0f1f8'
                  }}
                >
                  <span>{member.name}</span>
                  {member.is_owner && (
                    <small style={styles.badge}>יוצרת</small>
                  )}
                  {member.is_admin && (
                    <small style={styles.badge}>מנהלת</small>
                  )}
                </li>
              ))}
            </ul>
          </div>

          {/* US 102 (TASK 255) – רשימת אירועי הקבוצה עם קישור לעמוד האירוע */}
          <div style={{ marginTop: '14px' }}>
            <strong>אירועי הקבוצה:</strong>
            {(!selectedGroup.events || selectedGroup.events.length === 0) ? (
              <p style={{ ...styles.muted, margin: '6px 0 0' }}>
                אין עדיין אירועים משויכים לקבוצה
              </p>
            ) : (
              <ul style={{ listStyle: 'none', padding: 0, margin: '8px 0 0' }}>
                {selectedGroup.events.map((ev) => (
                  <li
                    key={ev.id}
                    style={{
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center',
                      padding: '8px 0',
                      borderBottom: '1px solid #f0f1f8'
                    }}
                  >
                    <div>
                      <div><strong>{ev.title}</strong></div>
                      {ev.organizer_name && (
                        <small style={styles.muted}>
                          מארגנת: {ev.organizer_name}
                        </small>
                      )}
                    </div>
                    <button
                      type="button"
                      style={{ ...styles.linkButton, margin: 0, padding: 0 }}
                      onClick={() => onOpenEvent && onOpenEvent(ev.id)}
                    >
                      לעמוד האירוע
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>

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

          {/* US 105 (TASK 257) – בחירת חברים לצירוף לקבוצה */}
          {isGroupAdmin(selectedGroup, user) && !isEditing && (
            <div
              style={{
                marginTop: '16px',
                paddingTop: '14px',
                borderTop: '1px solid #ecedf5'
              }}
            >
              <strong>צירוף חברים לקבוצה:</strong>

              {loadingFriends ? (
                <p style={{ ...styles.muted, margin: '8px 0 0' }}>
                  טוען רשימת חברים...
                </p>
              ) : availableFriends.length === 0 ? (
                <p style={{ ...styles.muted, margin: '8px 0 0' }}>
                  כל החברים שלך כבר נמצאים בקבוצה (או שעדיין אין חברים להוספה)
                </p>
              ) : (
                <>
                  <ul style={{ listStyle: 'none', padding: 0, margin: '8px 0 12px' }}>
                    {availableFriends.map((friend) => {
                      const friendId = String(friend.id);
                      const isChecked = selectedFriendIds.includes(friendId);

                      return (
                        <li
                          key={friendId}
                          style={{
                            padding: '6px 0',
                            borderBottom: '1px solid #f0f1f8'
                          }}
                        >
                          <label
                            style={{
                              display: 'flex',
                              alignItems: 'center',
                              gap: '8px',
                              cursor: 'pointer'
                            }}
                          >
                            <input
                              type="checkbox"
                              checked={isChecked}
                              onChange={() => toggleFriendSelection(friendId)}
                            />
                            <span>
                              {friend.full_name || friend.name || friend.email}
                            </span>
                          </label>
                        </li>
                      );
                    })}
                  </ul>

                  <button
                    type="button"
                    style={styles.primaryButton}
                    onClick={handleAddMembers}
                    disabled={selectedFriendIds.length === 0 || addingMembers}
                  >
                    {addingMembers
                      ? 'מצרף...'
                      : `צירוף לקבוצה (${selectedFriendIds.length})`}
                  </button>
                </>
              )}

              {inviteMessage && (
                <p aria-live="polite" style={styles.message}>
                  {inviteMessage}
                </p>
              )}
            </div>
          )}

          {!isGroupAdmin(selectedGroup, user) && (
            <button
              type="button"
              style={{
                ...styles.ghostButton,
                marginTop: '14px',
                marginLeft: '8px',
                color: '#b91c1c',
                borderColor: '#fca5a5'
              }}
              onClick={handleLeaveGroup}
            >
              עזיבת קבוצה
            </button>
          )}
          <button
            type="button"
            style={{ ...styles.ghostButton, marginTop: '14px' }}
            onClick={() => {
              setSelectedGroup(null);
              setIsEditing(false);
              setEditMessage('');
              setSelectedFriendIds([]);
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