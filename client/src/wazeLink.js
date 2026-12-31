// US 120 – הכנה ובדיקה של קישור Waze לפני השליחה.
// השרת בודק שוב (models.py). כאן זה רק כדי להציג הודעה ברורה מיד.

// תווים נסתרים (כיווניות ורוחב אפס), שנוספים לפעמים בהעתקה מטקסט בעברית
const HIDDEN_MARKS = /[\u200b-\u200f\u202a-\u202e\u2066-\u2069]/g;

const WAZE_LINK = /^https:\/\/([a-z0-9-]+\.)*waze\.com([/?#][^\\\s]*)?$/i;


export function cleanWazeLink(value) {
  return value.replace(HIDDEN_MARKS, '').trim().replace(/\s/g, '%20');
}


export function isWazeLink(link) {
  return WAZE_LINK.test(link);
}
