import React, { useState } from 'react';

import EventDetails from './EventDetails';
import EventForm from './EventForm';
import MyEvents from './MyEvents';
import MyInvitations from './MyInvitations';
import { createEvent, fetchEvent, updateEvent } from '../api';


// US 113–117, 125 – מסך האירועים: מעבר בין הרשימה, טופס היצירה ועמוד האירוע.
// המסך הנוכחי נשמר ב-state אחד, בלי ספריית ניתוב.
// US 169 – כשמגיעים מהתראה על אירוע, עמוד האירוע נפתח מיד.
// US 91 – לשון הפנייה מגיעה מ-App ומשמשת את כל המסכים שמתחת
function EventsPage({ token, user, openEventId }) {
  const salutation = user?.salutation;

  const [view, setView] = useState(
    openEventId ? { name: 'event', eventId: openEventId } : { name: 'list' }
  );


  const showList = () => setView({ name: 'list' });
  const showEvent = (eventId) => setView({ name: 'event', eventId });


  // US 113 – לאחר היצירה עוברים לעמוד האירוע החדש
  const create = async (details) => {
    const event = await createEvent(details, token);
    showEvent(event.id);
  };


  if (view.name === 'create') {
    return (
      <EventForm
        title="אירוע חדש"
        submitLabel="יצירת האירוע"
        onSubmit={create}
        onBack={showList}
        groupsToken={token}
      />
    );
  }

  // US 115 – עריכה: הטופס נפתח עם הפרטים הנוכחיים, ואחרי השמירה חוזרים לעמוד האירוע
  const openEdit = async (eventId) => {
    const event = await fetchEvent(eventId, token);
    setView({ name: 'edit', event });
  };

  const saveEdit = async (changes) => {
    await updateEvent(view.event.id, changes, token);
    showEvent(view.event.id);
  };


  if (view.name === 'edit') {
    return (
      <EventForm
        title="עריכת אירוע"
        submitLabel="שמירת השינויים"
        initialValues={view.event}
        onSubmit={saveEdit}
        onBack={() => showEvent(view.event.id)}
      />
    );
  }

  if (view.name === 'event') {
    return (
      <EventDetails
        token={token}
        salutation={salutation}
        eventId={view.eventId}
        onBack={showList}
        onEdit={openEdit}
      />
    );
  }

  return (
    <>
      {/* US 125 – הזמנות שממתינות לאישור. אחרי האישור עוברים לעמוד האירוע */}
      <MyInvitations
        token={token}
        salutation={salutation}
        onAccepted={showEvent}
      />

      <MyEvents
        token={token}
        salutation={salutation}
        onCreate={() => setView({ name: 'create' })}
        onOpenEvent={showEvent}
      />
    </>
  );
}

export default EventsPage;
