// LocalStorage wrapper with validation, quota check, and error handling
const STORAGE_PREFIX = 'gp_app_';

// Check if localStorage is available
const isStorageAvailable = () => {
    try {
        const test = '__storage_test__';
        localStorage.setItem(test, test);
        localStorage.removeItem(test);
        return true;
    } catch (e) {
        return false;
    }
};

// Validate data structure (basic check)
const validateData = (data) => {
    if (data === null || data === undefined) return false;
    return true;
};

// Check storage usage and limit (approximate 5MB limit)
const checkQuota = (newData) => {
    try {
        let total = 0;
        for (let x in localStorage) {
            if (localStorage.hasOwnProperty(x)) {
                total += (localStorage[x].length + x.length) * 2;
            }
        }
        const newDataSize = JSON.stringify(newData).length * 2;
        if (total + newDataSize > 5 * 1024 * 1024) { // 5MB limit
            console.warn('Storage quota nearing limit');
            return false;
        }
        return true;
    } catch (e) {
        return true; // Proceed if calculation fails
    }
};

export const storageUtils = {
    // Save data to localStorage
    save: (key, data) => {
        if (!isStorageAvailable()) {
            console.error('LocalStorage not available');
            return false;
        }
        
        if (!validateData(data)) {
            console.error('Invalid data for storage');
            return false;
        }

        try {
            if (!checkQuota(data)) {
                alert('本地存储空间不足，部分数据可能无法保存');
                return false;
            }
            const serialized = JSON.stringify(data);
            localStorage.setItem(STORAGE_PREFIX + key, serialized);
            return true;
        } catch (e) {
            console.error('Storage save failed:', e);
            return false;
        }
    },

    // Load data from localStorage
    load: (key, defaultValue = null) => {
        if (!isStorageAvailable()) return defaultValue;
        
        try {
            const item = localStorage.getItem(STORAGE_PREFIX + key);
            return item ? JSON.parse(item) : defaultValue;
        } catch (e) {
            console.error('Storage load failed:', e);
            return defaultValue;
        }
    },

    // Remove specific item
    remove: (key) => {
        if (!isStorageAvailable()) return;
        try {
            localStorage.removeItem(STORAGE_PREFIX + key);
        } catch (e) {
            console.error('Storage remove failed:', e);
        }
    },

    // Clear all app-related data
    clearAll: () => {
        if (!isStorageAvailable()) return;
        try {
            Object.keys(localStorage).forEach(key => {
                if (key.startsWith(STORAGE_PREFIX)) {
                    localStorage.removeItem(key);
                }
            });
            console.log('App storage cleared');
        } catch (e) {
            console.error('Storage clear failed:', e);
        }
    },

    // Get current usage stats
    getUsage: () => {
        if (!isStorageAvailable()) return { used: 0, total: 0 };
        let used = 0;
        for (let x in localStorage) {
            if (localStorage.hasOwnProperty(x) && x.startsWith(STORAGE_PREFIX)) {
                used += (localStorage[x].length + x.length) * 2;
            }
        }
        return {
            used: (used / 1024).toFixed(2) + ' KB',
            percent: ((used / (5 * 1024 * 1024)) * 100).toFixed(2) + '%'
        };
    }
};