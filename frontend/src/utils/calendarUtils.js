
/**
 * Generates mock daily gain data for the last 30 days.
 * 
 * Rules:
 * - Generates 30 days of data ending today.
 * - Weekends (Saturday/Sunday) are marked as 'isWeekend' and have 0 gain/percent.
 * - Weekdays have random gain (-900 to +1100) and percent (-2.25% to +2.75%).
 * - Precision: gain and percent are numbers (floats), formatting happens in UI.
 * 
 * @param {Date} [baseDate] - The reference date (default is today).
 * @returns {Array} Array of daily data objects.
 */
export const generateDailyGainData = (baseDate = new Date()) => {
  const data = [];
  const today = new Date(baseDate);
  
  // Generate last 30 days
  for (let i = 29; i >= 0; i--) {
    const date = new Date(today);
    date.setDate(today.getDate() - i);
    
    const dayOfWeek = date.getDay();
    const isWeekend = dayOfWeek === 0 || dayOfWeek === 6; // 0 is Sunday, 6 is Saturday
    let gain = 0;
    let percent = 0;

    if (!isWeekend) {
      // Mock random gain/loss
      // Math.random() is 0 to 1
      // (Math.random() - 0.45) * 2000 => -900 to +1100
      gain = (Math.random() - 0.45) * 2000;
      
      // (Math.random() - 0.45) * 5 => -2.25% to +2.75%
      percent = (Math.random() - 0.45) * 5;
    }

    data.push({
      date: date.toISOString().split('T')[0], // YYYY-MM-DD
      dayOfWeek,
      isWeekend,
      gain,
      percent,
      isToday: i === 0
    });
  }
  
  return data;
};
