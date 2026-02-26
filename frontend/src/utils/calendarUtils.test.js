
import { generateDailyGainData } from './calendarUtils.js';

console.log('Running Calendar Unit Tests...');

let passed = 0;
let failed = 0;

function assert(condition, message) {
  if (condition) {
    passed++;
    // console.log(`✅ PASS: ${message}`);
  } else {
    failed++;
    console.error(`❌ FAIL: ${message}`);
  }
}

// Test 1: Should generate exactly 30 days of data
const data = generateDailyGainData();
assert(data.length === 30, `Expected 30 days of data, got ${data.length}`);

// Test 2: Holiday (Weekend) marking accuracy
console.log('Verifying holiday marking accuracy...');
let weekendCheckPassed = true;
data.forEach(day => {
  const dateObj = new Date(day.date);
  const dayOfWeek = dateObj.getDay(); // 0 is Sunday, 6 is Saturday
  const isWeekend = dayOfWeek === 0 || dayOfWeek === 6;
  
  if (day.isWeekend !== isWeekend) {
    weekendCheckPassed = false;
    console.error(`Date ${day.date} (Day ${dayOfWeek}) marked incorrectly. isWeekend: ${day.isWeekend}`);
  }
  
  if (isWeekend) {
    if (day.gain !== 0 || day.percent !== 0) {
      weekendCheckPassed = false;
      console.error(`Weekend ${day.date} has non-zero gain/percent: ${day.gain}/${day.percent}`);
    }
  }
});
assert(weekendCheckPassed, 'Holiday (Weekend) marking accuracy should be 100%');

// Test 3: Data structure and types
console.log('Verifying data structure and types...');
const sample = data[0];
assert(typeof sample.date === 'string', 'Date should be string');
assert(typeof sample.gain === 'number', 'Gain should be number');
assert(typeof sample.percent === 'number', 'Percent should be number');
assert(typeof sample.isWeekend === 'boolean', 'isWeekend should be boolean');

// Test 4: Verify Today flag
const lastDay = data[data.length - 1];
assert(lastDay.isToday === true, 'Last entry should be marked as Today');

// Summary
console.log('\n--- Test Summary ---');
console.log(`Total: ${passed + failed}`);
console.log(`Passed: ${passed}`);
console.log(`Failed: ${failed}`);

if (failed === 0) {
  console.log('✅ All tests passed!');
  process.exit(0);
} else {
  console.error('❌ Some tests failed.');
  process.exit(1);
}
