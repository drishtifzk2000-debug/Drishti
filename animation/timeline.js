// Builds the cue list for "Learn First Words – More, Up, Ball, Mama" (Day 3 script).
// Every animation, caption and sound in the video is driven by this list.
// Run: node timeline.js  → writes timeline.json and chapters.txt

const fs = require('fs');

// ---------- Songs (melodies are original, except "row" which is the public-domain
// "Row, Row, Row Your Boat" tune). Notes: [noteName, lengthInBeats]. ----------
const SONGS = {
  hello: {
    beat: 0.5,
    notes: [
      ['G4', 1], ['E4', 1], ['G4', 1], ['E4', 1], ['G4', 0.5], ['A4', 0.5], ['G4', 1], ['E4', 2],
      ['F4', 1], ['D4', 1], ['F4', 1], ['D4', 1], ['F4', 0.5], ['G4', 0.5], ['F4', 1], ['D4', 2],
      ['E4', 1], ['F4', 1], ['G4', 1], ['A4', 1], ['G4', 1], ['E4', 1], ['C5', 2],
      ['G4', 1], ['E4', 1], ['C4', 2],
    ],
    chords: [['C', 4], ['C', 4], ['G', 4], ['G', 4], ['C', 4], ['F', 4], ['C', 4]],
    lines: [
      [0, 'Hello, hello, how are you?', 'HELLO', 'wave'],
      [8, 'Hello, hello, I see you!', 'HELLO', 'wave'],
      [16, 'Wave your hand and say hello,', 'HELLO', 'wave'],
      [24, 'hello!', 'HELLO', 'wave'],
    ],
  },
  row: {
    beat: 0.3, // one eighth note
    notes: [
      ['C4', 3], ['C4', 3], ['C4', 2], ['D4', 1], ['E4', 3],
      ['E4', 2], ['D4', 1], ['E4', 2], ['F4', 1], ['G4', 6],
      ['C5', 1], ['C5', 1], ['C5', 1], ['G4', 1], ['G4', 1], ['G4', 1],
      ['E4', 1], ['E4', 1], ['E4', 1], ['C4', 1], ['C4', 1], ['C4', 1],
      ['G4', 2], ['F4', 1], ['E4', 2], ['D4', 1], ['C4', 6],
    ],
    chords: [['C', 12], ['C', 6], ['G', 6], ['C', 6], ['C', 6], ['G', 6], ['C', 6]],
    lines: [
      [0, 'Up, up, up we go,', 'UP', 'pointUp'],
      [12, 'up, up to the sky!', 'UP', 'pointUp'],
      [24, 'Ball, ball, bouncing ball, more, more, more!', 'MORE', 'more'],
      [36, 'Bye-bye! Bye-bye!', 'BYE-BYE', 'wave'],
    ],
    blankLines: [
      'Up, up, ___ we go,',
      '___, up to the sky!',
      'Ball, ___, bouncing ball, more, more, ___!',
      'Bye-bye! ___!',
    ],
  },
  bye: {
    beat: 0.5,
    notes: [
      ['E5', 1], ['C5', 1], ['E5', 1], ['C5', 1], ['D5', 0.5], ['C5', 0.5], ['A4', 1], ['G4', 2],
      ['E5', 1], ['C5', 1], ['E5', 1], ['C5', 1], ['D5', 1], ['G4', 1], ['C5', 2],
    ],
    chords: [['C', 4], ['F', 4], ['C', 4], ['G', 2], ['C', 2]],
    lines: [
      [0, 'Bye-bye, bye-bye, see you soon.', 'BYE-BYE', 'wave'],
      [8, 'Bye-bye, bye-bye, I love you!', 'BYE-BYE', 'wave'],
    ],
  },
};
for (const s of Object.values(SONGS)) {
  s.totalBeats = s.notes.reduce((a, n) => a + n[1], 0);
  s.duration = s.totalBeats * s.beat;
}

// ---------- Cue builder ----------
const cues = [];
const chapters = [];
let T = 0;
let state = {};
function setState(o) { state = { ...state, ...o }; }
function add(dur, o = {}) {
  const c = {
    t0: +T.toFixed(3), t1: +(T + dur).toFixed(3),
    pose: 'idle', sub: null, word: null, pause: false, blow: false,
    ball: 'hidden', wand: 'hidden', doll: false, cover: 'none', teddy: 'idle',
    sfx: [], song: null, card: null,
    ...state, ...o,
  };
  if (c.talk === undefined) c.talk = !!c.sub && !c.pause;
  cues.push(c);
  T += dur;
}
function song(name, o = {}) { add(SONGS[name].duration + 0.6, { song: name, pass: 1, talk: true, teddy: 'dance', ...o }); }
function chapter(title) { chapters.push({ t: T, title }); }
const praise = [[0.1, 'chime']];

// ---------- 1. Hello song ----------
chapter('Hello song');
setState({ ball: 'hidden', wand: 'hidden', doll: false, teddy: 'idle' });
add(5, { card: 'title', talk: false, teddy: 'wave', sfx: [[0.2, 'sparkle']] });
add(4, { pose: 'wave', sub: 'Hi friend! It\'s me!', teddy: 'wave' });
add(4, { pose: 'pointTeddy', sub: 'And here\'s Teddy!', teddy: 'wave', sfx: [[1.2, 'boing']] });
add(4, { pose: 'wave', sub: 'Can you wave hello?' });
add(5, { pose: 'wave', pause: true });
add(4, { pose: 'cheer', sub: 'You waved! Hello, hello!', word: 'HELLO', sfx: praise, teddy: 'clap' });
add(3, { pose: 'idle', sub: 'Let\'s sing our hello song!' });
song('hello');
add(4, { pose: 'idle', sub: 'Sing it with me again!', teddy: 'wave' });
song('hello');
add(5, { pose: 'idle', sub: 'Today we\'re going to play and say words together.' });
add(3, { pose: 'cheer', sub: 'Let\'s go!', sfx: [[0.1, 'sparkle']], teddy: 'clap' });

// ---------- 2. Bubbles: "more" ----------
chapter('Bubbles: more');
setState({ wand: 'hand' });
add(4, { pose: 'wandShow', sub: 'Look! Bubbles!', word: 'BUBBLES' });
add(3, { pose: 'wandShow', sub: 'Watch…' });
for (let i = 0; i < 5; i++) {
  add(7, { pose: 'blow', blow: true, sub: i === 0 ? 'Wooow! Bubbles!' : null, talk: false, teddy: 'dance' });
  add(4, { pose: 'wandShow', sub: 'Pop, pop, pop!', word: 'POP' });
  add(3, { pose: 'more', sub: 'Uh-oh. All gone.' });
  if (i === 3) add(3, { pose: 'more', sub: null, talk: false }); // sign only, no word: room for the child
  else add(4, { pose: 'more', sub: i === 4 ? 'Do you want… mmmore?' : 'Do you want… more?', word: i === 4 ? 'MORE' : null });
  add(5, { pose: 'more', pause: true });
  add(4, { pose: 'cheer', sub: 'More! You said more!', word: 'MORE', sfx: praise, teddy: 'clap' });
  if (i === 2) {
    add(6, { pose: 'more', sub: 'Let\'s practise the sign. More, more, more.', word: 'MORE' });
    add(5, { pose: 'more', pause: true });
    add(3, { pose: 'cheer', sub: 'Great trying!', sfx: praise, teddy: 'clap' });
  }
}
add(5, { pose: 'more', sub: 'You can say more when you want more.', word: 'MORE' });
add(8, { pose: 'blow', blow: true, sub: 'More!', word: 'MORE', teddy: 'dance' });

// ---------- 3. Ball: "up" and "ball" ----------
chapter('Ball: up');
setState({ wand: 'table', ball: 'hold' });
add(4, { pose: 'ballHold', sub: 'What\'s this?' });
add(3, { pose: 'ballHold', sub: 'A ball! Ball!', word: 'BALL' });
add(3, { pose: 'ballHold', sub: 'Can you say ball?' });
add(5, { pose: 'ballHold', pause: true });
add(4, { pose: 'ballHold', sub: 'Ball! Yes!', word: 'BALL', sfx: praise, teddy: 'clap' });
for (let i = 0; i < 5; i++) {
  const wait = i >= 2;
  add(3, { pose: 'ballHold', sub: wait ? 'Ready? Ball goes…' : 'Ball goes…' });
  if (wait) add(5, { pose: 'ballHold', pause: true });
  add(4, { pose: 'ballUp', ball: 'up', sub: wait ? 'UP! You said up!' : 'Uuuuup! Up!', word: 'UP', sfx: wait ? [[0.1, 'slide'], [0.9, 'chime']] : [[0.1, 'slide']], teddy: wait ? 'clap' : 'idle' });
  add(3, { pose: 'pointUp', ball: 'table', sub: 'Up, up, up!', word: 'UP', sfx: [[0.2, 'boing']] });
  add(2, { pose: 'ballHold' });
}
for (let i = 0; i < 3; i++) {
  add(4, { pose: 'ballRoll', ball: 'roll', sub: 'Ball! Here\'s the ball for you!', word: 'BALL', sfx: [[0.3, 'roll']] });
  add(3, { pose: 'reach', ball: 'away', sub: 'Roll the ball back to me!' });
  add(5, { pose: 'reach', ball: 'away', pause: true });
  add(3, { pose: 'ballHold', ball: 'return', sub: 'Thank you!', sfx: [[0.1, 'roll'], [1.4, 'chime']] });
}

// ---------- 4. Song break ----------
chapter('Song: up, ball, more');
setState({ ball: 'table', wand: 'table' });
add(5, { pose: 'cheer', sub: 'Song time! Sing with me!', teddy: 'dance', sfx: [[0.1, 'sparkle']] });
song('row');
add(3, { pose: 'idle', sub: 'One more time!' });
song('row');
add(5, { pose: 'idle', sub: 'Again! This time, you sing the words.' });
song('row', { pass: 2 });
add(4, { pose: 'cheer', sub: 'You sang with me!', sfx: praise, teddy: 'clap' });

// ---------- 5. Peekaboo: "mama" ----------
chapter('Peekaboo: mama');
setState({ ball: 'hidden', wand: 'hidden', doll: true });
add(4, { pose: 'pointDoll', sub: 'Look, who\'s this?' });
add(4, { pose: 'pointDoll', sub: 'It\'s mama! Mama!', word: 'MAMA' });
add(4, { pose: 'pointDoll', sub: 'Mmm-ama.', word: 'MAMA' });
for (let i = 0; i < 5; i++) {
  add(3, { pose: 'cover', cover: 'down', sub: 'Where\'s mama?', sfx: [[0.2, 'whoosh']] });
  add(3, { pose: 'coverHold', cover: 'covered', sub: 'Where did mama go?' });
  add(3, { pose: 'coverHold', cover: 'covered', pause: true });
  if (i < 3) {
    add(4, { pose: 'uncover', cover: 'up', sub: 'Peekaboo! Mama!', word: 'MAMA', sfx: [[0.1, 'whoosh'], [0.4, 'peekaboo']], teddy: 'clap' });
  } else {
    add(2, { pose: 'uncover', cover: 'up', sub: 'Peekaboo! It\'s…', sfx: [[0.1, 'whoosh'], [0.4, 'peekaboo']] });
    add(5, { pose: 'pointDoll', pause: true });
    add(3, { pose: 'cheer', sub: 'Mama!', word: 'MAMA', sfx: praise, teddy: 'clap' });
  }
}
add(8, { pose: 'idle', sub: 'Grown-ups, play peekaboo with your face too. Wait, and let your little one say your name.' });

// ---------- 6. Review game ----------
chapter('Review game');
setState({ ball: 'table', wand: 'table', doll: true });
add(5, { pose: 'idle', sub: 'Let\'s play a game! Do you remember our words?' });
for (let r = 0; r < 2; r++) {
  add(3, { pose: 'pointBall', sub: 'What\'s this?' });
  add(5, { pose: 'pointBall', pause: true });
  add(3, { pose: 'cheer', sub: 'Ball!', word: 'BALL', sfx: praise, teddy: 'clap' });
  add(3, { pose: 'pointDoll', sub: 'Who\'s this?' });
  add(5, { pose: 'pointDoll', pause: true });
  add(3, { pose: 'cheer', sub: 'Mama!', word: 'MAMA', sfx: praise, teddy: 'clap' });
  add(3, { pose: 'more', sub: 'Bubbles all gone. Do you want…' });
  add(5, { pose: 'more', pause: true });
  add(3, { pose: 'more', sub: 'More!', word: 'MORE', sfx: praise, teddy: 'clap' });
  add(3, { pose: 'ballHold', ball: 'hold', sub: 'Ball goes…' });
  add(5, { pose: 'ballHold', ball: 'hold', pause: true });
  add(3, { pose: 'ballUp', ball: 'up', sub: 'Up!', word: 'UP', sfx: [[0.1, 'slide'], [0.8, 'chime']], teddy: 'clap' });
  add(2, { pose: 'idle', ball: 'table' });
}
add(6, { pose: 'clap', sub: 'You know so many words! More, up, ball, mama! Wow!', sfx: [[0.2, 'clapping'], [0.3, 'sparkle']], teddy: 'clap' });

// ---------- 7. Goodbye song ----------
chapter('Goodbye song');
setState({ ball: 'table', wand: 'table', doll: true });
add(4, { pose: 'idle', sub: 'We played so much today!' });
add(4, { pose: 'allDone', sub: 'Now it\'s… all done.', word: 'ALL DONE' });
add(3, { pose: 'allDone', sub: 'All done!', word: 'ALL DONE' });
song('bye', { pose: 'wave' });
song('bye', { pose: 'wave' });
add(4, { pose: 'wave', sub: 'Bye-bye, friend! See you next time!', teddy: 'wave' });
add(4, { pose: 'wave', pause: true, teddy: 'wave' });
add(7, { card: 'end', pose: 'wave', teddy: 'wave', talk: false, sfx: [[0.2, 'sparkle']] });

const total = +T.toFixed(3);
fs.writeFileSync(__dirname + '/timeline.json', JSON.stringify({ total, songs: SONGS, cues, chapters }));
const fmt = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
fs.writeFileSync(__dirname + '/chapters.txt', chapters.map(c => `${fmt(c.t)} ${c.title}`).join('\n') + '\n');
console.log('total', fmt(total), `(${total}s)`, cues.length, 'cues');
console.log(chapters.map(c => `${fmt(c.t)} ${c.title}`).join('\n'));
