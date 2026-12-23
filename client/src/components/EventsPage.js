import React, { useState } from 'react';

import EventDetails from './EventDetails';
import EventForm from './EventForm';
import MyEvents from './MyEvents';
import { createEvent } from '../api';


// US 113–117 – מסך האירועים: מעבר בין הרשימה, טופס היצירה ועמוד האירוע.
// המסך הנוכחי נשמר ב-state אחד, בלי ספריית ניתוב.
function EventsPage({ token }) {
  const [view, setView] = useState({ name: 'list' });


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

  if (view.name === 'event') {
    return (
      <EventDetails
        token={token}
        eventId={view.eventId}
        onBack={showList}
      />
    );
  }

  return (
    <MyEvents
      token={token}
      onCreate={() => setView({ name: 'create' })}
      onOpenEvent={showEvent}
    />
  );
}

export default EventsPage;
