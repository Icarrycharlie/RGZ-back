from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from flask_cors import CORS
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
import re
from datetime import datetime
import os

app = Flask(__name__)
app.secret_key = 'your_secret_key_here_change_in_production'
app.config['DATABASE'] = 'warehouse.db'
CORS(app)

# --- Вспомогательные функции ---
def get_db():
    conn = sqlite3.connect(app.config['DATABASE'])
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with app.app_context():
        db = get_db()
        cursor = db.cursor()
        
        # Таблица пользователей (кладовщиков)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                full_name TEXT NOT NULL,
                group_name TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Таблица товаров
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                article TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                quantity INTEGER NOT NULL CHECK(quantity >= 0),
                price DECIMAL(10, 2) NOT NULL CHECK(price > 0),
                description TEXT,
                category TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Таблица заказов
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_number TEXT UNIQUE NOT NULL,
                user_id INTEGER,
                status TEXT DEFAULT 'неоплачен',
                total_amount DECIMAL(10, 2) DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        # Таблица товаров в заказах
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS order_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER,
                product_id INTEGER,
                quantity INTEGER NOT NULL CHECK(quantity > 0),
                price DECIMAL(10, 2) NOT NULL,
                FOREIGN KEY (order_id) REFERENCES orders (id),
                FOREIGN KEY (product_id) REFERENCES products (id)
            )
        ''')
        
        # Таблица корзины
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS cart (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                product_id INTEGER,
                quantity INTEGER NOT NULL CHECK(quantity > 0),
                added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id),
                FOREIGN KEY (product_id) REFERENCES products (id)
            )
        ''')
        
        # Создаем администратора если его нет
        cursor.execute("SELECT COUNT(*) as count FROM users WHERE username = 'admin'")
        if cursor.fetchone()['count'] == 0:
            hashed_password = generate_password_hash('Admin123!')
            cursor.execute(
                "INSERT INTO users (username, password, full_name, group_name) VALUES (?, ?, ?, ?)",
                ('admin', hashed_password, 'Гришти Максим Деринович', 'ФБИ-33')
            )
            
        # Добавляем тестовые товары если их меньше 30
        cursor.execute("SELECT COUNT(*) as count FROM products")
        if cursor.fetchone()['count'] < 30:
            sample_products = [
                ('ART-001', 'Холодильник Samsung', 15, 45000.00, 'Двухкамерный холодильник', 'Холодильники'),
                ('ART-002', 'Стиральная машина LG', 20, 32000.00, 'Загрузка 7 кг', 'Стиральные машины'),
                ('ART-003', 'Посудомоечная машина Bosch', 8, 38000.00, 'Встраиваемая', 'Посудомойки'),
                ('ART-004', 'Микроволновая печь', 25, 8000.00, 'Объем 25 л', 'Микроволновки'),
                ('ART-005', 'Электрическая плита', 12, 25000.00, '4 конфорки', 'Плиты'),
                ('ART-006', 'Вытяжка Kuppersberg', 10, 15000.00, 'Купольная', 'Вытяжки'),
                ('ART-007', 'Кофемашина DeLonghi', 5, 35000.00, 'Автоматическая', 'Кофемашины'),
                ('ART-008', 'Блендер Philips', 30, 5000.00, 'Мощность 800Вт', 'Блендеры'),
                ('ART-009', 'Чайник электрический', 40, 3000.00, 'Объем 1.7л', 'Чайники'),
                ('ART-010', 'Мультиварка Redmond', 18, 12000.00, 'Объем 5л', 'Мультиварки'),
                ('ART-011', 'Пылесос Dyson', 7, 40000.00, 'Без мешка', 'Пылесосы'),
                ('ART-012', 'Кондиционер Ballu', 6, 35000.00, 'Инверторный', 'Кондиционеры'),
                ('ART-013', 'Обогреватель Electrolux', 15, 7000.00, 'Масляный', 'Обогреватели'),
                ('ART-014', 'Утюг Philips', 35, 4000.00, 'Паровой', 'Утюги'),
                ('ART-015', 'Фен Braun', 25, 3500.00, 'Мощность 2000Вт', 'Фены'),
                ('ART-016', 'Вентилятор Vitek', 20, 2500.00, 'Напольный', 'Вентиляторы'),
                ('ART-017', 'Электрогриль Tefal', 9, 9000.00, 'Контактный', 'Грили'),
                ('ART-018', 'Соковыжималка Moulinex', 11, 11000.00, 'Центробежная', 'Соковыжималки'),
                ('ART-019', 'Хлебопечка Panasonic', 4, 13000.00, 'Автоматическая', 'Хлебопечки'),
                ('ART-020', 'Йогуртница Scarlett', 14, 3500.00, '7 стаканов', 'Йогуртницы'),
                ('ART-021', 'Миксер Bosch', 22, 6000.00, 'Погружной', 'Миксеры'),
                ('ART-022', 'Кухонные весы', 45, 1500.00, 'Электронные', 'Весы'),
                ('ART-023', 'Тостер', 28, 4000.00, '2 слота', 'Тостеры'),
                ('ART-024', 'Вафельница', 16, 3500.00, 'Тефлоновое покрытие', 'Вафельницы'),
                ('ART-025', 'Сэндвичница', 19, 3000.00, 'Закрытого типа', 'Сэндвичницы'),
                ('ART-026', 'Электромясорубка', 8, 12000.00, 'Мощность 1600Вт', 'Мясорубки'),
                ('ART-027', 'Аэрогриль', 6, 14000.00, 'Объем 12л', 'Аэрогрили'),
                ('ART-028', 'Сушилка для овощей', 12, 8000.00, '5 поддонов', 'Сушилки'),
                ('ART-029', 'Массажер для ног', 10, 9000.00, 'С подогревом', 'Массажеры'),
                ('ART-030', 'Увлажнитель воздуха', 17, 7500.00, 'Ультразвуковой', 'Увлажнители')
            ]
            for product in sample_products:
                cursor.execute(
                    "INSERT OR IGNORE INTO products (article, name, quantity, price, description, category) VALUES (?, ?, ?, ?, ?, ?)",
                    product
                )
        
        db.commit()

# --- Валидация ---
def validate_credentials(username, password):
    """Валидация логина и пароля"""
    if not username or not password:
        return False, "Логин и пароль не могут быть пустыми"
    
    # Проверка на латинские буквы, цифры и разрешенные символы
    username_pattern = r'^[A-Za-z0-9@\.\+\-_]+$'
    password_pattern = r'^[A-Za-z0-9!@#\$%\^&\*\(\)_\+\-=\[\]\{\};:,\.<>/?]+$'
    
    if not re.match(username_pattern, username):
        return False, "Логин содержит недопустимые символы"
    
    if not re.match(password_pattern, password):
        return False, "Пароль содержит недопустимые символы"
    
    if len(username) < 3:
        return False, "Логин должен быть не менее 3 символов"
    
    if len(password) < 6:
        return False, "Пароль должен быть не менее 6 символов"
    
    return True, "OK"

def validate_product_data(article, name, quantity, price):
    """Валидация данных товара"""
    errors = []
    
    if not article or not name:
        errors.append("Артикул и название не могут быть пустыми")
    
    if not isinstance(quantity, int) or quantity < 0:
        errors.append("Количество должно быть неотрицательным целым числом")
    
    if not isinstance(price, (int, float)) or price <= 0:
        errors.append("Цена должна быть положительным числом")
    
    return errors

# --- API endpoints ---
@app.route('/api/login', methods=['POST'])
def api_login():
    """Авторизация пользователя"""
    data = request.json
    username = data.get('username')
    password = data.get('password')
    
    # Валидация
    is_valid, message = validate_credentials(username, password)
    if not is_valid:
        return jsonify({'success': False, 'message': message}), 400
    
    db = get_db()
    user = db.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
    
    if user and check_password_hash(user['password'], password):
        session['user_id'] = user['id']
        session['username'] = user['username']
        session['full_name'] = user['full_name']
        session['group_name'] = user['group_name']
        return jsonify({
            'success': True,
            'user': {
                'id': user['id'],
                'username': user['username'],
                'full_name': user['full_name'],
                'group_name': user['group_name']
            }
        })
    
    return jsonify({'success': False, 'message': 'Неверный логин или пароль'}), 401

@app.route('/api/logout', methods=['POST'])
def api_logout():
    """Выход из системы"""
    session.clear()
    return jsonify({'success': True})

@app.route('/api/products', methods=['GET'])
def get_products():
    """Получение списка товаров с пагинацией"""
    page = request.args.get('page', 1, type=int)
    per_page = 50
    offset = (page - 1) * per_page
    
    db = get_db()
    products = db.execute('''
        SELECT * FROM products 
        ORDER BY name 
        LIMIT ? OFFSET ?
    ''', (per_page, offset)).fetchall()
    
    total = db.execute('SELECT COUNT(*) as count FROM products').fetchone()['count']
    
    products_list = []
    for product in products:
        products_list.append({
            'id': product['id'],
            'article': product['article'],
            'name': product['name'],
            'quantity': product['quantity'],
            'price': float(product['price']),
            'description': product['description'],
            'category': product['category']
        })
    
    return jsonify({
        'products': products_list,
        'page': page,
        'per_page': per_page,
        'total': total,
        'has_next': offset + len(products_list) < total
    })

@app.route('/api/products', methods=['POST'])
def add_product():
    """Добавление или обновление товара"""
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Не авторизован'}), 401
    
    data = request.json
    article = data.get('article')
    name = data.get('name')
    quantity = data.get('quantity', 0)
    price = data.get('price', 0)
    
    errors = validate_product_data(article, name, quantity, price)
    if errors:
        return jsonify({'success': False, 'errors': errors}), 400
    
    db = get_db()
    
    # Проверяем, существует ли товар
    existing = db.execute('SELECT * FROM products WHERE article = ?', (article,)).fetchone()
    
    if existing:
        # Увеличиваем количество
        new_quantity = existing['quantity'] + quantity
        db.execute('''
            UPDATE products 
            SET quantity = ?, updated_at = CURRENT_TIMESTAMP 
            WHERE article = ?
        ''', (new_quantity, article))
    else:
        # Создаем новый товар
        db.execute('''
            INSERT INTO products (article, name, quantity, price, description, category)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            article,
            name,
            quantity,
            price,
            data.get('description', ''),
            data.get('category', '')
        ))
    
    db.commit()
    return jsonify({'success': True})

@app.route('/api/products/<int:product_id>', methods=['PUT'])
def update_product(product_id):
    """Редактирование товара"""
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Не авторизован'}), 401
    
    data = request.json
    article = data.get('article')
    name = data.get('name')
    quantity = data.get('quantity')
    price = data.get('price')
    description = data.get('description')
    category = data.get('category')
    
    # Проверяем, что товар существует
    db = get_db()
    existing = db.execute('SELECT * FROM products WHERE id = ?', (product_id,)).fetchone()
    if not existing:
        return jsonify({'success': False, 'message': 'Товар не найден'}), 404
    
    # Валидация
    errors = []
    if not article or not name:
        errors.append("Артикул и название не могут быть пустыми")
    if quantity is not None and (not isinstance(quantity, int) or quantity < 0):
        errors.append("Количество должно быть неотрицательным целым числом")
    if price is not None and (not isinstance(price, (int, float)) or price <= 0):
        errors.append("Цена должна быть положительным числом")
    
    if errors:
        return jsonify({'success': False, 'errors': errors}), 400
    
    # Обновляем товар
    db.execute('''
        UPDATE products 
        SET article = ?, name = ?, quantity = ?, price = ?, 
            description = ?, category = ?, updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
    ''', (
        article or existing['article'],
        name or existing['name'],
        quantity if quantity is not None else existing['quantity'],
        price if price is not None else existing['price'],
        description if description is not None else existing['description'],
        category if category is not None else existing['category'],
        product_id
    ))
    
    db.commit()
    return jsonify({'success': True})

@app.route('/api/products/<int:product_id>', methods=['DELETE'])
def delete_product(product_id):
    """Удаление товара"""
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Не авторизован'}), 401
    
    db = get_db()
    
    # Проверяем, существует ли товар
    product = db.execute('SELECT * FROM products WHERE id = ?', (product_id,)).fetchone()
    if not product:
        return jsonify({'success': False, 'message': 'Товар не найден'}), 404
    
    try:
        # Удаляем товар из корзины пользователей
        db.execute('DELETE FROM cart WHERE product_id = ?', (product_id,))
        
        # Удаляем товар
        db.execute('DELETE FROM products WHERE id = ?', (product_id,))
        
        db.commit()
        return jsonify({'success': True})
        
    except Exception as e:
        db.rollback()
        return jsonify({'success': False, 'message': f'Ошибка удаления товара: {str(e)}'}), 500

@app.route('/api/cart', methods=['GET'])
def get_cart():
    """Получение корзины пользователя"""
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Не авторизован'}), 401
    
    user_id = session['user_id']
    db = get_db()
    
    cart_items = db.execute('''
        SELECT c.id, c.quantity, p.id as product_id, p.article, p.name, p.price, p.quantity as available
        FROM cart c
        JOIN products p ON c.product_id = p.id
        WHERE c.user_id = ?
        ORDER BY c.added_at DESC
    ''', (user_id,)).fetchall()
    
    items_list = []
    total = 0
    for item in cart_items:
        item_total = item['quantity'] * float(item['price'])
        total += item_total
        items_list.append({
            'id': item['id'],
            'product_id': item['product_id'],
            'article': item['article'],
            'name': item['name'],
            'price': float(item['price']),
            'quantity': item['quantity'],
            'available': item['available'],
            'total': item_total
        })
    
    return jsonify({
        'items': items_list,
        'total': total
    })

@app.route('/api/cart', methods=['POST'])
def add_to_cart():
    """Добавление товара в корзину"""
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Не авторизован'}), 401
    
    data = request.json
    product_id = data.get('product_id')
    quantity = data.get('quantity', 1)
    
    if not product_id or quantity <= 0:
        return jsonify({'success': False, 'message': 'Неверные данные'}), 400
    
    db = get_db()
    
    # Проверяем доступное количество
    product = db.execute('SELECT * FROM products WHERE id = ?', (product_id,)).fetchone()
    if not product:
        return jsonify({'success': False, 'message': 'Товар не найден'}), 404
    
    if product['quantity'] < quantity:
        return jsonify({
            'success': False, 
            'message': f'Недостаточно товара. Доступно: {product["quantity"]}'
        }), 400
    
    # Проверяем, есть ли уже в корзине
    existing = db.execute(
        'SELECT * FROM cart WHERE user_id = ? AND product_id = ?',
        (session['user_id'], product_id)
    ).fetchone()
    
    if existing:
        new_quantity = existing['quantity'] + quantity
        if product['quantity'] < new_quantity:
            return jsonify({
                'success': False,
                'message': f'Недостаточно товара. Доступно: {product["quantity"]}'
            }), 400
        
        db.execute(
            'UPDATE cart SET quantity = ? WHERE id = ?',
            (new_quantity, existing['id'])
        )
    else:
        db.execute(
            'INSERT INTO cart (user_id, product_id, quantity) VALUES (?, ?, ?)',
            (session['user_id'], product_id, quantity)
        )
    
    db.commit()
    return jsonify({'success': True})

@app.route('/api/cart/<int:item_id>', methods=['DELETE'])
def remove_from_cart(item_id):
    """Удаление товара из корзины"""
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Не авторизован'}), 401
    
    db = get_db()
    db.execute('DELETE FROM cart WHERE id = ? AND user_id = ?', (item_id, session['user_id']))
    db.commit()
    return jsonify({'success': True})

@app.route('/api/orders', methods=['POST'])
def create_order():
    """Создание заказа из корзины"""
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Не авторизован'}), 401
    
    user_id = session['user_id']
    db = get_db()
    
    # Получаем товары из корзины
    cart_items = db.execute('''
        SELECT c.product_id, c.quantity, p.price, p.quantity as available, p.article, p.name
        FROM cart c
        JOIN products p ON c.product_id = p.id
        WHERE c.user_id = ?
    ''', (user_id,)).fetchall()
    
    if not cart_items:
        return jsonify({'success': False, 'message': 'Корзина пуста'}), 400
    
    # Проверяем доступность товаров
    for item in cart_items:
        if item['available'] < item['quantity']:
            return jsonify({
                'success': False,
                'message': f'Недостаточно товара: {item["name"]}. Доступно: {item["available"]}'
            }), 400
    
    # Генерируем номер заказа
    order_number = f'ORD-{datetime.now().strftime("%Y%m%d-%H%M%S")}'
    
    # Рассчитываем общую сумму
    total_amount = sum(item['quantity'] * float(item['price']) for item in cart_items)
    
    try:
        # Создаем заказ
        cursor = db.execute('''
            INSERT INTO orders (order_number, user_id, total_amount)
            VALUES (?, ?, ?)
        ''', (order_number, user_id, total_amount))
        
        order_id = cursor.lastrowid
        
        # Добавляем товары в заказ
        for item in cart_items:
            db.execute('''
                INSERT INTO order_items (order_id, product_id, quantity, price)
                VALUES (?, ?, ?, ?)
            ''', (order_id, item['product_id'], item['quantity'], item['price']))
            
            # Уменьшаем количество товара на складе
            db.execute('''
                UPDATE products 
                SET quantity = quantity - ? 
                WHERE id = ?
            ''', (item['quantity'], item['product_id']))
        
        # Очищаем корзину
        db.execute('DELETE FROM cart WHERE user_id = ?', (user_id,))
        
        db.commit()
        
        return jsonify({
            'success': True,
            'order_id': order_id,
            'order_number': order_number,
            'total_amount': total_amount
        })
        
    except Exception as e:
        db.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/orders', methods=['GET'])
def get_orders():
    """Получение списка заказов"""
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Не авторизован'}), 401
    
    page = request.args.get('page', 1, type=int)
    per_page = 20
    offset = (page - 1) * per_page
    
    db = get_db()
    orders = db.execute('''
        SELECT o.*, u.username 
        FROM orders o
        LEFT JOIN users u ON o.user_id = u.id
        ORDER BY o.created_at DESC
        LIMIT ? OFFSET ?
    ''', (per_page, offset)).fetchall()
    
    total = db.execute('SELECT COUNT(*) as count FROM orders').fetchone()['count']
    
    orders_list = []
    for order in orders:
        # Получаем товары заказа
        items = db.execute('''
            SELECT oi.quantity, oi.price, p.article, p.name
            FROM order_items oi
            JOIN products p ON oi.product_id = p.id
            WHERE oi.order_id = ?
        ''', (order['id'],)).fetchall()
        
        orders_list.append({
            'id': order['id'],
            'order_number': order['order_number'],
            'status': order['status'],
            'total_amount': float(order['total_amount']),
            'created_at': order['created_at'],
            'username': order['username'],
            'items': [
                {
                    'article': item['article'],
                    'name': item['name'],
                    'quantity': item['quantity'],
                    'price': float(item['price'])
                } for item in items
            ]
        })
    
    return jsonify({
        'orders': orders_list,
        'page': page,
        'per_page': per_page,
        'total': total,
        'has_next': offset + len(orders_list) < total
    })

@app.route('/api/orders/<int:order_id>/pay', methods=['PUT'])
def mark_order_paid(order_id):
    """Отметка заказа как оплаченного"""
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Не авторизован'}), 401
    
    db = get_db()
    
    # Проверяем, что заказ существует и неоплачен
    order = db.execute('SELECT * FROM orders WHERE id = ? AND status = "неоплачен"', (order_id,)).fetchone()
    if not order:
        return jsonify({'success': False, 'message': 'Заказ не найден или уже оплачен'}), 404
    
    # Обновляем статус заказа
    db.execute('UPDATE orders SET status = "оплачен" WHERE id = ?', (order_id,))
    
    # Для оплаченного заказа ничего не списываем (товары уже списаны при создании)
    
    db.commit()
    return jsonify({'success': True})

# --- HTML endpoints ---
@app.route('/')
def index():
    """Главная страница"""
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return render_template('login.html')

@app.route('/login')
def login_page():
    """Страница логина"""
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return render_template('login.html')

@app.route('/dashboard')
def dashboard():
    """Панель управления"""
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    return render_template('dashboard.html')

@app.route('/products')
def products_page():
    """Страница товаров"""
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    return render_template('products.html')

@app.route('/orders')
def orders_page():
    """Страница заказов"""
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    return render_template('orders.html')

@app.route('/cart')
def cart_page():
    """Страница корзины"""
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    return render_template('cart.html')

# --- Инициализация базы данных ---
init_db()

if __name__ == '__main__':
    app.run(debug=True)