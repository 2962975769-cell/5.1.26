// 全局JavaScript工具函数

// 格式化数字为千分位
function formatNumber(num) {
    return num.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ',');
}

// 格式化日期
function formatDate(date) {
    let d = date;
    if (!(d instanceof Date)) {
        d = new Date(date);
    }
    if (isNaN(d.getTime())) {
        console.warn('formatDate: 无效的日期参数:', date);
        return '';
    }
    const year = d.getFullYear();
    const month = String(d.getMonth() + 1).padStart(2, '0');
    const day = String(d.getDate()).padStart(2, '0');
    return `${year}-${month}-${day}`;
}

// 通知管理器：处理多个通知的层叠布局
const notificationManager = {
    notifications: [],
    baseTop: 20,
    spacing: 15,
    
    add(notification) {
        this.notifications.push(notification);
        this.updatePositions();
    },
    
    remove(notification) {
        const index = this.notifications.indexOf(notification);
        if (index > -1) {
            this.notifications.splice(index, 1);
            this.updatePositions();
        }
    },
    
    updatePositions() {
        this.notifications.forEach((notification, index) => {
            const top = this.baseTop + index * (notification.offsetHeight + this.spacing);
            notification.style.top = `${top}px`;
        });
    }
};

// 显示通知
function showNotification(message, type = 'info') {
    const notification = document.createElement('div');
    notification.className = `alert alert-${type} alert-dismissible fade show position-fixed`;
    notification.style.cssText = `
        right: 20px;
        z-index: 9999;
        min-width: 300px;
        animation: slideIn 0.3s ease-out;
    `;
    
    notification.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    document.body.appendChild(notification);
    
    notificationManager.add(notification);
    
    // 移除通知时更新布局
    const originalRemove = notification.remove.bind(notification);
    notification.remove = function() {
        notificationManager.remove(notification);
        originalRemove();
    };
    
    // 3秒后自动关闭
    setTimeout(() => {
        if (notification.parentNode) {
            notification.classList.remove('show');
            setTimeout(() => notification.remove(), 300);
        }
    }, 3000);
}

// 确认对话框
function confirmDialog(message) {
    return new Promise((resolve) => {
        const originalOverflow = document.body.style.overflow;
        
        const overlay = document.createElement('div');
        overlay.className = 'modal-backdrop fade show';
        overlay.style.zIndex = '1050';
        
        const dialog = document.createElement('div');
        dialog.className = 'modal fade show';
        dialog.style.display = 'block';
        dialog.style.zIndex = '1055';
        
        dialog.innerHTML = `
            <div class="modal-dialog modal-dialog-centered">
                <div class="modal-content">
                    <div class="modal-body text-center py-4">
                        <i class="bi bi-question-circle display-4 text-warning mb-3"></i>
                        <p class="mb-0">${message}</p>
                    </div>
                    <div class="modal-footer justify-content-center">
                        <button type="button" class="btn btn-secondary" id="confirm-cancel">取消</button>
                        <button type="button" class="btn btn-primary" id="confirm-ok">确定</button>
                    </div>
                </div>
            </div>
        `;
        
        document.body.appendChild(overlay);
        document.body.appendChild(dialog);
        document.body.style.overflow = 'hidden';
        
        const cancelBtn = dialog.querySelector('#confirm-cancel');
        const okBtn = dialog.querySelector('#confirm-ok');
        
        function cleanUp() {
            if (overlay.parentNode) document.body.removeChild(overlay);
            if (dialog.parentNode) document.body.removeChild(dialog);
            document.body.style.overflow = originalOverflow;
        }
        
        cancelBtn.addEventListener('click', () => {
            cleanUp();
            resolve(false);
        });
        
        okBtn.addEventListener('click', () => {
            cleanUp();
            resolve(true);
        });
        
        overlay.addEventListener('click', () => {
            cleanUp();
            resolve(false);
        });
        
        document.addEventListener('keydown', function onEscape(e) {
            if (e.key === 'Escape') {
                document.removeEventListener('keydown', onEscape);
                cleanUp();
                resolve(false);
            }
        });
    });
}

// 深拷贝对象（支持循环引用、Map、Set、RegExp等类型）
function deepClone(obj, visited = new WeakMap()) {
    if (obj === null || typeof obj !== 'object') return obj;
    
    if (visited.has(obj)) {
        return visited.get(obj);
    }
    
    if (obj instanceof Date) {
        return new Date(obj.getTime());
    }
    
    if (obj instanceof RegExp) {
        return new RegExp(obj.source, obj.flags);
    }
    
    if (obj instanceof Map) {
        const clonedMap = new Map();
        visited.set(obj, clonedMap);
        obj.forEach((value, key) => {
            clonedMap.set(deepClone(key, visited), deepClone(value, visited));
        });
        return clonedMap;
    }
    
    if (obj instanceof Set) {
        const clonedSet = new Set();
        visited.set(obj, clonedSet);
        obj.forEach(value => {
            clonedSet.add(deepClone(value, visited));
        });
        return clonedSet;
    }
    
    if (obj instanceof Array) {
        const clonedArr = [];
        visited.set(obj, clonedArr);
        obj.forEach((item, index) => {
            clonedArr[index] = deepClone(item, visited);
        });
        return clonedArr;
    }
    
    if (obj instanceof Object) {
        const clonedObj = {};
        visited.set(obj, clonedObj);
        Object.keys(obj).forEach(key => {
            clonedObj[key] = deepClone(obj[key], visited);
        });
        return clonedObj;
    }
    
    return obj;
}

// 获取URL参数
function getUrlParam(param) {
    const urlParams = new URLSearchParams(window.location.search);
    return urlParams.get(param);
}

// 设置本地存储
function setStorage(key, value) {
    try {
        localStorage.setItem(key, JSON.stringify(value));
        return true;
    } catch (e) {
        console.error('存储失败:', e);
        return false;
    }
}

// 获取本地存储
function getStorage(key, defaultValue = null) {
    try {
        const value = localStorage.getItem(key);
        if (value === null) {
            return defaultValue;
        }
        const parsed = JSON.parse(value);
        if (parsed === undefined || parsed === null) {
            return defaultValue;
        }
        return parsed;
    } catch (e) {
        console.error('读取失败:', e);
        return defaultValue;
    }
}

// 删除本地存储
function removeStorage(key) {
    try {
        localStorage.removeItem(key);
        return true;
    } catch (e) {
        console.error('删除失败:', e);
        return false;
    }
}

// 检查是否为移动端（包含 iPadOS、Android 平板等设备）
function isMobile() {
    const userAgent = navigator.userAgent || navigator.vendor || window.opera;
    
    if (/Android|webOS|iPhone|iPad|iPod|BlackBerry|IEMobile|Opera Mini/i.test(userAgent)) {
        return true;
    }
    
    if (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1) {
        return true;
    }
    
    if (/tablet|ipad|playbook|silk/i.test(userAgent.toLowerCase())) {
        return true;
    }
    
    return false;
}

// 检查是否为暗色模式
function isDarkMode() {
    return window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;
}

// 复制到剪贴板
async function copyToClipboard(text) {
    try {
        if (navigator.clipboard) {
            await navigator.clipboard.writeText(text);
            showNotification('已复制到剪贴板', 'success');
            return true;
        } else {
            // 降级方案
            const textarea = document.createElement('textarea');
            textarea.value = text;
            document.body.appendChild(textarea);
            textarea.select();
            document.execCommand('copy');
            document.body.removeChild(textarea);
            showNotification('已复制到剪贴板', 'success');
            return true;
        }
    } catch (e) {
        console.error('复制失败:', e);
        showNotification('复制失败，请手动复制', 'danger');
        return false;
    }
}

// 延迟执行
function delay(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}

// 页面加载完成后执行
document.addEventListener('DOMContentLoaded', function() {
    // 初始化工具提示
    const tooltipTriggerList = document.querySelectorAll('[data-bs-toggle="tooltip"]');
    if (typeof bootstrap !== 'undefined' && tooltipTriggerList.length > 0) {
        [...tooltipTriggerList].map(tooltipTriggerEl => new bootstrap.Tooltip(tooltipTriggerEl));
    }
    
    // 初始化弹出框
    const popoverTriggerList = document.querySelectorAll('[data-bs-toggle="popover"]');
    if (typeof bootstrap !== 'undefined' && popoverTriggerList.length > 0) {
        [...popoverTriggerList].map(popoverTriggerEl => new bootstrap.Popover(popoverTriggerEl));
    }
    
    // 自动关闭警告框
    const autoAlerts = document.querySelectorAll('.alert[data-auto-close]');
    autoAlerts.forEach(alert => {
        const delay = parseInt(alert.dataset.autoClose) || 3000;
        setTimeout(() => {
            if (alert.classList.contains('show')) {
                const bsAlert = new bootstrap.Alert(alert);
                bsAlert.close();
            }
        }, delay);
    });
    
    // 表单验证
    const forms = document.querySelectorAll('form');
    forms.forEach(form => {
        form.addEventListener('submit', function(e) {
            // 可以在这里添加表单验证逻辑
        });
    });
    
    // 为所有带确认的按钮添加确认对话框
    const confirmButtons = document.querySelectorAll('[data-confirm]');
    confirmButtons.forEach(button => {
        button.addEventListener('click', async function(e) {
            e.preventDefault();
            const message = this.dataset.confirm || '确定要执行此操作吗？';
            const confirmed = await confirmDialog(message);
            if (confirmed) {
                if (this.tagName === 'A') {
                    window.location.href = this.href;
                } else if (this.tagName === 'BUTTON' && this.form) {
                    this.form.submit();
                }
            }
        });
    });
    
    console.log('平衡生活驾驶舱 - JavaScript已加载');
});

// 添加CSS动画
const style = document.createElement('style');
style.textContent = `
    @keyframes slideIn {
        from {
            transform: translateX(100%);
            opacity: 0;
        }
        to {
            transform: translateX(0);
            opacity: 1;
        }
    }
    
    @keyframes fadeIn {
        from { opacity: 0; }
        to { opacity: 1; }
    }
    
    @keyframes pulse {
        0%, 100% { transform: scale(1); }
        50% { transform: scale(1.05); }
    }
    
    .animate-pulse {
        animation: pulse 2s infinite;
    }
`;
document.head.appendChild(style);
