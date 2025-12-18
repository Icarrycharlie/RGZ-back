// Общие функции для всего сайта

// Выход из системы
async function logout() {
    if (!confirm('Вы действительно хотите выйти?')) {
        return;
    }
    
    try {
        const response = await fetch('/api/logout', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            }
        });
        
        const data = await response.json();
        
        if (data.success) {
            window.location.href = '/';
        } else {
            alert('Ошибка при выходе из системы');
        }
    } catch (error) {
        console.error('Logout error:', error);
        alert('Ошибка соединения с сервером');
    }
}

// Проверка авторизации на каждой странице
async function checkAuth() {
    try {
        const response = await fetch('/api/check-auth');
        const data = await response.json();
        
        if (!data.authenticated && !window.location.pathname.includes('/login')) {
            window.location.href = '/login';
        }
    } catch (error) {
        console.error('Auth check error:', error);
    }
}

// Отображение уведомлений
function showNotification(message, type = 'info') {
    const notification = document.createElement('div');
    notification.className = `notification ${type}`;
    notification.textContent = message;
    notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        padding: 15px 20px;
        background: ${type === 'success' ? '#27ae60' : type === 'error' ? '#e74c3c' : '#3498db'};
        color: white;
        border-radius: 5px;
        box-shadow: 0 3px 10px rgba(0,0,0,0.2);
        z-index: 1000;
        animation: slideIn 0.3s ease;
    `;
    
    document.body.appendChild(notification);
    
    setTimeout(() => {
        notification.style.animation = 'slideOut 0.3s ease';
        setTimeout(() => notification.remove(), 300);
    }, 3000);
}

// Добавление стилей для анимаций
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
    
    @keyframes slideOut {
        from {
            transform: translateX(0);
            opacity: 1;
        }
        to {
            transform: translateX(100%);
            opacity: 0;
        }
    }
    
    .notification {
        font-family: inherit;
    }
`;
document.head.appendChild(style);

// Проверка валидности формы
function validateForm(formData) {
    const errors = [];
    
    // Проверка email/логина
    if (formData.username) {
        const usernameRegex = /^[A-Za-z0-9@.+\-_]+$/;
        if (!usernameRegex.test(formData.username)) {
            errors.push('Логин содержит недопустимые символы');
        }
    }
    
    // Проверка пароля
    if (formData.password) {
        const passwordRegex = /^[A-Za-z0-9!@#$%^&*()_+\-=\[\]{};:,.<>/?]+$/;
        if (!passwordRegex.test(formData.password)) {
            errors.push('Пароль содержит недопустимые символы');
        }
        if (formData.password.length < 6) {
            errors.push('Пароль должен быть не менее 6 символов');
        }
    }
    
    // Проверка цены
    if (formData.price !== undefined) {
        if (formData.price <= 0) {
            errors.push('Цена должна быть положительной');
        }
    }
    
    // Проверка количества
    if (formData.quantity !== undefined) {
        if (formData.quantity < 0) {
            errors.push('Количество не может быть отрицательным');
        }
    }
    
    return errors;
}

// Форматирование чисел
function formatNumber(num) {
    return new Intl.NumberFormat('ru-RU', {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    }).format(num);
}

// Форматирование даты
function formatDate(dateString) {
    return new Date(dateString).toLocaleString('ru-RU', {
        year: 'numeric',
        month: 'long',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    });
}

// Загрузка данных с обработкой ошибок
async function fetchWithErrorHandling(url, options = {}) {
    try {
        const response = await fetch(url, options);
        
        if (!response.ok) {
            if (response.status === 401) {
                // Не авторизован
                window.location.href = '/login';
                return null;
            }
            
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        return await response.json();
    } catch (error) {
        console.error('Fetch error:', error);
        showNotification('Ошибка соединения с сервером', 'error');
        return null;
    }
}

// Дебаунс для поиска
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

// Инициализация при загрузке страницы
document.addEventListener('DOMContentLoaded', function() {
    // Добавляем обработчик для всех форм с валидацией
    const forms = document.querySelectorAll('form[data-validate]');
    forms.forEach(form => {
        form.addEventListener('submit', function(e) {
            const inputs = this.querySelectorAll('input[required], select[required], textarea[required]');
            let isValid = true;
            
            inputs.forEach(input => {
                if (!input.value.trim()) {
                    input.style.borderColor = '#e74c3c';
                    isValid = false;
                } else {
                    input.style.borderColor = '';
                }
            });
            
            if (!isValid) {
                e.preventDefault();
                showNotification('Заполните все обязательные поля', 'error');
            }
        });
    });
    
    // Добавляем обработчик для динамических сообщений
    const messageElements = document.querySelectorAll('.message');
    messageElements.forEach(message => {
        if (message.textContent.trim()) {
            setTimeout(() => {
                message.style.opacity = '0';
                setTimeout(() => message.remove(), 300);
            }, 5000);
        }
    });
});