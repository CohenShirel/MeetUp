import React, { useEffect, useState } from 'react';

import AddDateOption from './AddDateOption';
import EventActions from './EventActions';
import EventDate from './EventDate';
import EventInvitees from './EventInvitees';
import FinalDateButton from './FinalDateButton';
import styles from '../styles';
import { pick } from '../texts';
import { fetchEvent, savePollVotes } from '../api';
import { formatDateTime } from '../dates';


// 404: האירוע לא קיים, או שאין אליו גישה (event_access.event_not_found)
const isNotFound = (error) => Boolean(error) && error.status === 404;


// US 113 – עמוד פרטי אירוע
// US 126 – רק המארגנת ומי שאישרה הזמנה רואות אותו. לכל השאר השרת מחזיר 404
// US 179 (268) – הצבעה בסקר מועדים
// US 180 (269) – הצגת תוצאות הסקר והדגשת המועד המוביל (או תיקו)
function EventDetails({ token, salutation, eventId, onBack, onEdit }) {
  const [event, setEvent] = useState(null);
  const [error, setError] = useState(null);

  const [selectedOptionIds, setSelectedOptionIds] = useState([]);
  const [voteSaving, setVoteSaving] = useState(false);
  const [voteError, setVoteError] = useState('');
  const [voteMessage, setVoteMessage] = useState('');


  useEffect(() => {
    fetchEvent(eventId, token)
      .then((data) => {
        setEvent(data);
        const initialVotes = (data.poll_options || [])
          .filter((option) => option.selected_by_me)
          .map((option) => option.id);
        setSelectedOptionIds(initialVotes);
      })
      .catch(setError);
  }, [eventId, token]);


  // 404 גם אחרי שהאירוע נטען (למשל עריכה של אירוע שנמחק): מסתירים את הפרטים
  const showError = (requestError) => {
    if (isNotFound(requestError)) {
      setEvent(null);
    }
    setError(requestError);
  };

  const toggleOption = (optionId) => {
    setVoteMessage('');
    setVoteError('');
    setSelectedOptionIds((prev) =>
      prev.includes(optionId)
        ? prev.filter((id) => id !== optionId)
        : [...prev, optionId]
    );
  };

  const handleSaveVotes = async () => {
    if (!event) return;

    const hadVotes = (event.poll_options || []).some(
      (option) => option.selected_by_me
    );

    if (selectedOptionIds.length === 0 && !hadVotes) {
      setVoteMessage('');
      setVoteError('יש לבחור לפחות מועד אחד להצבעה');
      return;
    }

    setVoteSaving(true);
    setVoteError('');
    setVoteMessage('');

    try {
      const result = await savePollVotes(event.id, selectedOptionIds, token);
      const updatedOptions = result.poll_options || [];

      setEvent((prev) => ({
        ...prev,
        poll_options: updatedOptions,
        poll_closed_at: result.poll_closed_at ?? prev.poll_closed_at
      }));
      setSelectedOptionIds(
        updatedOptions
          .filter((option) => option.selected_by_me)
          .map((option) => option.id)
      );
      setVoteMessage(
        selectedOptionIds.length === 0
          ? 'ההצבעות שלך הוסרו'
          : 'ההצבעה נשמרה בהצלחה'
      );
    } catch (requestError) {
      // US 126 – 404: הגישה נשללה או שהאירוע נמחק, ולכן מסתירים את הפרטים
      if (isNotFound(requestError)) {
        showError(requestError);
      } else {
        setVoteError(requestError.message || 'לא הצלחנו לשמור את ההצבעה');
      }
    } finally {
      setVoteSaving(false);
    }
  };

  const isPoll = event?.date_mode === 'poll';
  const pollOptions = event?.poll_options || [];
  const isPollClosed = Boolean(
    event && (
      event.status === 'cancelled' ||
      event.poll_closed_at ||
      (event.poll_deadline && new Date(event.poll_deadline) <= new Date())
    )
  );
  const maxVotes = pollOptions.reduce(
    (max, option) => Math.max(max, option.vote_count || 0),
    0
  );

  // US 182 קריטריון 1: רק למארגנת, וכל עוד לא נקבע מועד סופי
  const canManagePoll = Boolean(
    event &&
    event.is_organizer &&
    event.status === 'active' &&
    !event.poll_closed_at
  );


  // אחרי פעולה שהצליחה: האירוע המעודכן, בלי הודעות מפעולה קודמת.
  // מועד שכבר לא בסקר לא נשאר מסומן, אחרת השרת דוחה כל הצבעה (422)
  const showEvent = (updatedEvent) => {
    const optionIds = (updatedEvent.poll_options || []).map(({ id }) => id);

    setEvent(updatedEvent);
    setError(null);
    setVoteError('');
    setVoteMessage('');
    setSelectedOptionIds((current) =>
      current.filter((id) => optionIds.includes(id))
    );
  };


  // ההצבעות של מי שהוסרה נמחקו, ולכן מספר ההצבעות בעמוד השתנה
  const reloadEvent = () =>
    fetchEvent(eventId, token).then(showEvent).catch(showError);


  return (
    <section style={styles.wideCard}>
      {/* US 126 קריטריונים 3 ו-6: בלי גישה רואים רק שהאירוע לא נמצא, בלי שום פרט */}
      {isNotFound(error) && (
        <>
          <h2 style={styles.sectionTitle}>האירוע לא נמצא</h2>
          <p style={styles.muted}>
            ייתכן שהאירוע נמחק או בוטל, או שאין לך גישה אליו.
            אם הוזמנת, צריך קודם לאשר את ההזמנה.
          </p>
        </>
      )}

      {error && !isNotFound(error) && (
        <p style={styles.errorText}>{error.message}</p>
      )}

      {!error && !event && (
        <p style={styles.muted}>פרטי האירוע נטענים...</p>
      )}

      {event && (
        <>
          <p style={styles.eyebrow}>
            {event.is_organizer
              ? pick(
                  salutation,
                  'את המארגנת של האירוע',
                  'אתה המארגן של האירוע'
                )
              : pick(salutation, 'את משתתפת באירוע', 'אתה משתתף באירוע')}
          </p>

          <h2 style={styles.sectionTitle}>
            {event.name}{' '}
            {event.status === 'cancelled' && (
              <span style={styles.cancelledBadge}>מבוטל</span>
            )}
          </h2>

          {/* US 114 קריטריון קבלה 4: הקבוצות שהאירוע משויך אליהן */}
          <div>
            {event.groups.length === 0 ? (
              <span style={styles.muted}>אירוע עצמאי</span>
            ) : (
              event.groups.map((group) => (
                <span key={group.id} style={styles.groupChip}>{group.name}</span>
              ))
            )}
          </div>

          <div style={styles.pageSpacer} />

          <EventDate event={event} />

          <p style={styles.eventDescription}>{event.description}</p>

          {/* US 179 (268) – הצבעה בסקר מועדים. US 182 – ולמארגנת גם ניהול הסקר */}
          {isPoll && pollOptions.length > 0 && (
            <div style={{ marginTop: '20px', marginBottom: '20px' }}>
              <h3 style={styles.label}>סקר תאריכים</h3>
              {event.poll_deadline && (
                <p style={styles.muted}>
                  דד-ליין להצבעה: {formatDateTime(event.poll_deadline)}
                  {isPollClosed ? ' (הסקר סגור)' : ''}
                </p>
              )}

              <div style={{ marginTop: '12px', display: 'grid', gap: '8px' }}>
                {pollOptions.map((option) => {
                  const isLeading =
                    maxVotes > 0 && (option.vote_count || 0) === maxVotes;
                  const voterNames = option.voter_names || [];

                  return (
                    <div key={option.id} style={styles.pollRow}>
                      <label
                        style={{
                          display: 'flex',
                          flex: '1 1 260px',
                          flexDirection: 'column',
                          gap: '6px',
                          padding: '10px 12px',
                          border: isLeading
                            ? '2px solid #5b3df5'
                            : '1px solid #d9d9e3',
                          backgroundColor: isLeading ? '#f5f2ff' : 'transparent',
                          borderRadius: '10px',
                          cursor: isPollClosed ? 'default' : 'pointer'
                        }}
                      >
                        <div
                          style={{
                            display: 'flex',
                            justifyContent: 'space-between',
                            alignItems: 'center',
                            gap: '8px'
                          }}
                        >
                          <span
                            style={{
                              display: 'flex',
                              alignItems: 'center',
                              gap: '8px',
                              flexWrap: 'wrap'
                            }}
                          >
                            <input
                              type="checkbox"
                              checked={
                                isPollClosed
                                  ? option.selected_by_me
                                  : selectedOptionIds.includes(option.id)
                              }
                              disabled={isPollClosed || voteSaving}
                              onChange={() => toggleOption(option.id)}
                            />
                            <span>{formatDateTime(option.option_datetime)}</span>
                            {isLeading && (
                              <span
                                style={{
                                  fontSize: '12px',
                                  fontWeight: 600,
                                  color: '#5b3df5',
                                  backgroundColor: '#e6e0ff',
                                  padding: '2px 8px',
                                  borderRadius: '999px'
                                }}
                              >
                                מוביל
                              </span>
                            )}
                            {option.selected_by_me && (
                              <span
                                style={{
                                  fontSize: '12px',
                                  color: '#1b6e3c',
                                  backgroundColor: '#e6f5ec',
                                  padding: '2px 8px',
                                  borderRadius: '999px'
                                }}
                              >
                                הבחירה שלי
                              </span>
                            )}
                          </span>
                          <span style={{ ...styles.muted, whiteSpace: 'nowrap' }}>
                            {option.vote_count}{' '}
                            {option.vote_count === 1 ? 'קול' : 'קולות'}
                          </span>
                        </div>

                        {voterNames.length > 0 && (
                          <div
                            style={{
                              ...styles.muted,
                              fontSize: '13px',
                              paddingInlineStart: '24px'
                            }}
                          >
                            מצביעות: {voterNames.join(', ')}
                          </div>
                        )}
                      </label>

                      {canManagePoll && (
                        <FinalDateButton
                          token={token}
                          eventId={event.id}
                          option={option}
                          onChanged={showEvent}
                        />
                      )}
                    </div>
                  );
                })}
              </div>

              {!isPollClosed && (
                <button
                  style={{ ...styles.primaryButton, marginTop: '12px' }}
                  type="button"
                  disabled={voteSaving}
                  onClick={handleSaveVotes}
                >
                  {voteSaving ? 'שומרת הצבעה...' : 'שמירת הצבעה'}
                </button>
              )}

              {voteMessage && (
                <p style={{ color: '#1b6e3c', marginTop: '8px' }}>{voteMessage}</p>
              )}
              {voteError && <p style={styles.errorText}>{voteError}</p>}

              {canManagePoll && (
                <AddDateOption
                  token={token}
                  eventId={event.id}
                  votingEnded={isPollClosed}
                  onChanged={showEvent}
                />
              )}
            </div>
          )}

          {/* US 121 – המארגנת מזמינה ורואה את המוזמנות. אין הזמנות לאירוע מבוטל */}
          {event.is_organizer && (
            <EventInvitees
              token={token}
              eventId={event.id}
              canInvite={event.status === 'active'}
              onRemoved={reloadEvent}
            />
          )}
        </>
      )}

      <div style={styles.buttonRow}>
        {/* US 115 – רק המארגנת, ורק כשהאירוע לא בוטל (קריטריונים 1, 2, 8).
            US 126 קריטריון 9: משתתפת לא רואה כפתורי ניהול (וגם השרת חוסם ב-403) */}
        {event && event.is_organizer && event.status === 'active' && (
          <button
            style={styles.smallPrimaryButton}
            type="button"
            onClick={() => onEdit(event.id).catch(showError)}
          >
            עריכה
          </button>
        )}

        {/* US 116, 117 – ביטול ומחיקה: רק למארגנת. אחרי מחיקה חוזרים לרשימה */}
        {event && event.is_organizer && (
          <EventActions
            token={token}
            event={event}
            onCancelled={showEvent}
            onDeleted={onBack}
          />
        )}

        <button style={styles.ghostButton} type="button" onClick={onBack}>
          חזרה לאירועים שלי
        </button>
      </div>
    </section>
  );
}

export default EventDetails;
