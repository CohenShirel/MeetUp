// תאריך ושעה מלאים, באזור הזמן של הדפדפן.
// למשל: יום רביעי, 2 בינואר 2030 בשעה 12:00
export function formatDateTime(value) {
  return new Date(value).toLocaleString('he-IL', {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit'
  });
}
