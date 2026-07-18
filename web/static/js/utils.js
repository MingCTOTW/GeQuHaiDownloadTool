/**
 * Utility Functions
 * 工具函数库
 */

// ==================== File Size Formatting ====================
/**
 * Format file size to human readable string
 * 格式化文件大小
 *
 * @param {number} bytes - File size in bytes
 * @returns {string} Formatted file size string
 */
function formatFileSize(bytes) {
    if (bytes === 0) return '0 B';
    if (bytes === null || bytes === undefined) return '-';

    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB', 'TB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));

    return (bytes / Math.pow(k, i)).toFixed(2) + ' ' + sizes[i];
}

// ==================== Time Formatting ====================
/**
 * Format duration to human readable string
 * 格式化时间
 *
 * @param {number} seconds - Duration in seconds
 * @returns {string} Formatted duration string
 */
function formatDuration(seconds) {
    if (seconds === null || seconds === undefined) return '-';

    const hours = Math.floor(seconds / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    const secs = Math.floor(seconds % 60);

    if (hours > 0) {
        return `${hours}:${String(minutes).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
    }
    return `${minutes}:${String(secs).padStart(2, '0')}`;
}

// ==================== Date/Time Formatting ====================
/**
 * Format datetime to human readable string
 * 格式化日期时间
 *
 * @param {Date|string} date - Date object or date string
 * @returns {string} Formatted datetime string
 */
function formatDateTime(date) {
    if (!date) return '-';

    const d = new Date(date);
    const now = new Date();
    const diff = now - d;

    // If within 24 hours, show relative time
    if (diff < 24 * 60 * 60 * 1000) {
        if (diff < 60 * 1000) {
            return '刚刚';
        } else if (diff < 60 * 60 * 1000) {
            return `${Math.floor(diff / (60 * 1000))} 分钟前`;
        } else if (diff < 24 * 60 * 60 * 1000) {
            return `${Math.floor(diff / (60 * 60 * 1000))} 小时前`;
        }
    }

    // Otherwise, show formatted date
    const year = d.getFullYear();
    const month = String(d.getMonth() + 1).padStart(2, '0');
    const day = String(d.getDate()).padStart(2, '0');
    const hours = String(d.getHours()).padStart(2, '0');
    const minutes = String(d.getMinutes()).padStart(2, '0');
    const seconds = String(d.getSeconds()).padStart(2, '0');

    return `${year}-${month}-${day} ${hours}:${minutes}:${seconds}`;
}

// ==================== Status Helpers ====================
/**
 * Get status CSS class
 * 获取状态CSS类
 *
 * @param {string} status - Status string
 * @returns {string} CSS class name
 */
function getStatusClass(status) {
    const statusMap = {
        'pending': 'status-pending',
        'downloading': 'status-downloading',
        'uploading': 'status-uploading',
        'completed': 'status-completed',
        'failed': 'status-failed',
        'cancelled': 'status-cancelled',
        'paused': 'status-paused'
    };
    return statusMap[status] || 'status-unknown';
}

/**
 * Get status text in Chinese
 * 获取状态中文文本
 *
 * @param {string} status - Status string
 * @returns {string} Status text
 */
function getStatusText(status) {
    const statusMap = {
        'pending': '等待中',
        'downloading': '下载中',
        'uploading': '上传中',
        'completed': '已完成',
        'failed': '失败',
        'cancelled': '已取消',
        'paused': '已暂停'
    };
    return statusMap[status] || status;
}

// ==================== Toast Notifications ====================
/**
 * Show toast notification
 * 显示通知
 *
 * @param {string} type - Notification type (success, error, warning, info)
 * @param {string} title - Notification title
 * @param {string} message - Notification message
 */
function showToast(type, title, message) {
    const toast = $('#toast');
    const toastIcon = $('#toast-icon');
    const toastTitle = $('#toast-title');
    const toastBody = $('#toast-body');
    const toastTime = $('#toast-time');

    // Set icon based on type
    const iconMap = {
        'success': 'bi-check-circle text-success',
        'error': 'bi-x-circle text-danger',
        'warning': 'bi-exclamation-triangle text-warning',
        'info': 'bi-info-circle text-info'
    };

    toastIcon.attr('class', `bi ${iconMap[type] || 'bi-info-circle text-info'}`);
    toastTitle.text(title);
    toastBody.text(message);
    toastTime.text(new Date().toLocaleTimeString());

    // Show toast
    toast.toast('show');
}

// ==================== Debounce Function ====================
/**
 * Debounce function execution
 * 防抖函数
 *
 * @param {Function} func - Function to debounce
 * @param {number} wait - Wait time in milliseconds
 * @returns {Function} Debounced function
 */
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

// ==================== Throttle Function ====================
/**
 * Throttle function execution
 * 节流函数
 *
 * @param {Function} func - Function to throttle
 * @param {number} limit - Time limit in milliseconds
 * @returns {Function} Throttled function
 */
function throttle(func, limit) {
    let inThrottle;
    return function executedFunction(...args) {
        if (!inThrottle) {
            func(...args);
            inThrottle = true;
            setTimeout(() => inThrottle = false, limit);
        }
    };
}

// ==================== Local Storage Helpers ====================
/**
 * Save data to local storage
 * 保存数据到本地存储
 *
 * @param {string} key - Storage key
 * @param {any} value - Value to store
 */
function saveToLocalStorage(key, value) {
    try {
        localStorage.setItem(key, JSON.stringify(value));
    } catch (e) {
        console.error('Failed to save to local storage:', e);
    }
}

/**
 * Load data from local storage
 * 从本地存储加载数据
 *
 * @param {string} key - Storage key
 * @returns {any} Stored value or null
 */
function loadFromLocalStorage(key) {
    try {
        const item = localStorage.getItem(key);
        return item ? JSON.parse(item) : null;
    } catch (e) {
        console.error('Failed to load from local storage:', e);
        return null;
    }
}

/**
 * Remove data from local storage
 * 从本地存储删除数据
 *
 * @param {string} key - Storage key
 */
function removeFromLocalStorage(key) {
    try {
        localStorage.removeItem(key);
    } catch (e) {
        console.error('Failed to remove from local storage:', e);
    }
}

// ==================== URL Helpers ====================
/**
 * Get query parameter from URL
 * 获取URL查询参数
 *
 * @param {string} name - Parameter name
 * @returns {string|null} Parameter value or null
 */
function getQueryParam(name) {
    const urlParams = new URLSearchParams(window.location.search);
    return urlParams.get(name);
}

/**
 * Update URL without reloading page
 * 更新URL而不重新加载页面
 *
 * @param {string} url - New URL
 */
function updateURL(url) {
    window.history.pushState({}, '', url);
}

// ==================== Array Helpers ====================
/**
 * Remove item from array by index
 * 从数组中删除元素
 *
 * @param {Array} array - Source array
 * @param {number} index - Index to remove
 * @returns {Array} New array
 */
function removeAtIndex(array, index) {
    return [...array.slice(0, index), ...array.slice(index + 1)];
}

/**
 * Remove item from array by value
 * 从数组中删除指定值
 *
 * @param {Array} array - Source array
 * @param {any} value - Value to remove
 * @returns {Array} New array
 */
function removeByValue(array, value) {
    return array.filter(item => item !== value);
}

// ==================== String Helpers ====================
/**
 * Truncate string to max length
 * 截断字符串到最大长度
 *
 * @param {string} str - Source string
 * @param {number} maxLength - Maximum length
 * @param {string} suffix - Suffix to add (default: '...')
 * @returns {string} Truncated string
 */
function truncateString(str, maxLength, suffix = '...') {
    if (!str || str.length <= maxLength) return str;
    return str.substring(0, maxLength - suffix.length) + suffix;
}

// ==================== Validation Helpers ====================
/**
 * Validate email address
 * 验证邮箱地址
 *
 * @param {string} email - Email address
 * @returns {boolean} Is valid email
 */
function isValidEmail(email) {
    const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return re.test(email);
}

/**
 * Validate URL
 * 验证URL
 *
 * @param {string} url - URL string
 * @returns {boolean} Is valid URL
 */
function isValidURL(url) {
    try {
        new URL(url);
        return true;
    } catch (_) {
        return false;
    }
}

// ==================== Color Helpers ====================
/**
 * Convert hex to RGB
 * 十六进制转RGB
 *
 * @param {string} hex - Hex color code
 * @returns {Object} RGB values
 */
function hexToRgb(hex) {
    const result = /^#?([a-f\d]{2})([a-f\d]{2})([a-f\d]{2})$/i.exec(hex);
    return result ? {
        r: parseInt(result[1], 16),
        g: parseInt(result[2], 16),
        b: parseInt(result[3], 16)
    } : null;
}

// ==================== Copy to Clipboard ====================
/**
 * Copy text to clipboard
 * 复制文本到剪贴板
 *
 * @param {string} text - Text to copy
 * @returns {Promise<boolean>} Success status
 */
async function copyToClipboard(text) {
    try {
        if (navigator.clipboard && navigator.clipboard.writeText) {
            await navigator.clipboard.writeText(text);
            return true;
        } else {
            // Fallback for older browsers
            const textArea = document.createElement('textarea');
            textArea.value = text;
            textArea.style.position = 'fixed';
            textArea.style.left = '-999999px';
            document.body.appendChild(textArea);
            textArea.select();
            try {
                document.execCommand('copy');
                document.body.removeChild(textArea);
                return true;
            } catch (err) {
                document.body.removeChild(textArea);
                return false;
            }
        }
    } catch (err) {
        console.error('Failed to copy to clipboard:', err);
        return false;
    }
}

// ==================== Download File ====================
/**
 * Download file from URL
 * 从URL下载文件
 *
 * @param {string} url - File URL
 * @param {string} filename - Filename
 */
function downloadFile(url, filename) {
    const link = document.createElement('a');
    link.href = url;
    link.download = filename || 'download';
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
}

// ==================== Generate UUID ====================
/**
 * Generate UUID v4
 * 生成UUID
 *
 * @returns {string} UUID string
 */
function generateUUID() {
    return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function(c) {
        const r = Math.random() * 16 | 0;
        const v = c === 'x' ? r : (r & 0x3 | 0x8);
        return v.toString(16);
    });
}

// ==================== Get CSRF Token ====================
/**
 * Get CSRF token from meta tag
 * 获取CSRF令牌
 *
 * @returns {string|null} CSRF token or null
 */
function getCSRFToken() {
    const metaTag = document.querySelector('meta[name="csrf-token"]');
    return metaTag ? metaTag.getAttribute('content') : null;
}

// ==================== Make all functions available globally ====================
window.formatFileSize = formatFileSize;
window.formatDuration = formatDuration;
window.formatDateTime = formatDateTime;
window.getStatusClass = getStatusClass;
window.getStatusText = getStatusText;
window.showToast = showToast;
window.debounce = debounce;
window.throttle = throttle;
window.saveToLocalStorage = saveToLocalStorage;
window.loadFromLocalStorage = loadFromLocalStorage;
window.removeFromLocalStorage = removeFromLocalStorage;
window.getQueryParam = getQueryParam;
window.updateURL = updateURL;
window.removeAtIndex = removeAtIndex;
window.removeByValue = removeByValue;
window.truncateString = truncateString;
window.isValidEmail = isValidEmail;
window.isValidURL = isValidURL;
window.hexToRgb = hexToRgb;
window.copyToClipboard = copyToClipboard;
window.downloadFile = downloadFile;
window.generateUUID = generateUUID;
window.getCSRFToken = getCSRFToken;