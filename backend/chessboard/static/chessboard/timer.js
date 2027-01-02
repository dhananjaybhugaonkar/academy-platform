// The time of two players, without anything on the screen. All times are in milliseconds.

export class Timer {
  constructor(minutes, extraSeconds) {
    this.left = [minutes * 60000, minutes * 60000];
    this.extra = extraSeconds * 1000;
    this.moves = [0, 0];
    this.running = null; // The side whose time runs: 0 or 1.
    this.paused = false;
    this.since = 0; // When the time of that side began to run.
  }

  /** The time that a side still has. */
  leftOf(side, now) {
    const gone = side === this.running && !this.paused ? now - this.since : 0;
    return Math.max(this.left[side] - gone, 0);
  }

  /** The side that has no time left, or null. */
  lost(now) {
    return this.running !== null && this.leftOf(this.running, now) === 0 ? this.running : null;
  }

  /** A player presses the clock after a move. False when it is not that player's turn. */
  press(side, now) {
    if (this.paused || this.lost(now) !== null || (this.running !== null && this.running !== side)) return false;
    if (this.running === side) {
      this.left[side] = this.leftOf(side, now) + this.extra;
      this.moves[side] += 1;
    }
    this.running = 1 - side;
    this.since = now;
    return true;
  }

  pause(now) {
    if (this.running === null || this.paused) return;
    this.left[this.running] = this.leftOf(this.running, now);
    this.paused = true;
  }

  goOn(now) {
    if (!this.paused) return;
    this.paused = false;
    this.since = now;
  }
}

/** "1:05:09", "9:59", and with tenths of a second when there is little time: "9.4". */
export function timeText(milliseconds) {
  if (milliseconds < 10000) return (Math.floor(milliseconds / 100) / 10).toFixed(1);
  const seconds = Math.ceil(milliseconds / 1000);
  const two = (number) => String(number).padStart(2, '0');
  const [hours, minutes] = [Math.floor(seconds / 3600), Math.floor(seconds / 60) % 60];
  return hours ? `${hours}:${two(minutes)}:${two(seconds % 60)}` : `${minutes}:${two(seconds % 60)}`;
}
