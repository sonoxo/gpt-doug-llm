const assert=require('node:assert/strict'),T=require('./dist/training.js');
let s=T.initial();assert(T.valid(s));assert.equal(T.next(s),s);assert.equal(T.answer(s,9),s);
for(let i=0;i<T.tasks.length;i++){const c=T.task(s).correct;s=T.answer(s,c);assert(s.pending);assert.equal(T.answer(s,c),s);s=T.next(s);}
assert.equal(s.round,2);assert.equal(s.correct,4);assert.equal(s.answered,4);
s=T.answer(s,(T.task(s).correct+1)%3);assert.equal(s.correct,4);assert.equal(s.answered,5);assert(s.feedback.startsWith('REVIEW'));assert(T.valid(s));
console.log('PASS: cycle, scoring, invalid inputs, duplicate prevention, incorrect feedback, next-cycle ordering, state validation');
