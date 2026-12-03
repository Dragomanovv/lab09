import os
import sqlite3
from flask import Flask, request, jsonify, render_template_string, g

app = Flask(__name__)

# Беремо шлях до БД зі змінних середовища (для Docker) або ставимо локальний
app.config['DATABASE'] = os.environ.get('DATABASE_PATH', 'data/database.db')

def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(app.config['DATABASE'])
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(exception):
    db = g.pop('db', None)
    if db is not None:
        db.close()

def init_db():
    db = get_db()
    db.executescript('''
        CREATE TABLE IF NOT EXISTS products (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, price REAL);
    ''')
    count = db.execute('SELECT COUNT(*) FROM products').fetchone()[0]
    if count == 0:
        db.execute("INSERT INTO products (title, price) VALUES ('Ноутбук Lenovo', 25000)")
        db.execute("INSERT INTO products (title, price) VALUES ('Мишка Logitech', 1200)")
        db.commit()

def validate_product(data):
    errors = []
    if not data or 'title' not in data or not str(data.get('title', '')).strip():
        errors.append("Поле title обов'язкове")
    price = (data or {}).get('price')
    if not isinstance(price, (int, float)) or price < 0:
        errors.append("Поле price має бути невід'ємним числом")
    return errors

@app.route('/api/v1/products', methods=['GET'])
def api_get_products():
    db = get_db()
    rows = db.execute('SELECT * FROM products').fetchall()
    return jsonify([dict(row) for row in rows]), 200

@app.route('/api/v1/products', methods=['POST'])
def api_create_product():
    data = request.get_json(silent=True)
    errors = validate_product(data)
    if errors:
        return jsonify({'error': errors}), 400
    
    db = get_db()
    cursor = db.execute('INSERT INTO products (title, price) VALUES (?, ?)', (data['title'], data['price']))
    db.commit()
    return jsonify({'id': cursor.lastrowid, 'title': data['title'], 'price': data['price']}), 201

# --- СТОРІНКА ---

HTML_PAGE = """
<!DOCTYPE html>
<html lang="uk">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Мій магазин</title>
<style>
body {
    font-family: Arial, sans-serif;
    background: #f1f3f6;
    margin: 0;
    color: #222;
}
header {
    background: #222;
    color: white;
    padding: 25px;
    text-align: center;
}
main {
    max-width: 850px;
    margin: 30px auto;
    padding: 20px;
}
input, button {
    padding: 12px;
    margin: 6px 0;
    border-radius: 6px;
    border: 1px solid #ccc;
}
input {
    box-sizing: border-box;
    width: 100%;
}
button {
    background: #2673d9;
    color: white;
    border: none;
    cursor: pointer;
}
button:hover {
    background: #1556aa;
}
.product {
    background: white;
    padding: 18px;
    margin: 12px 0;
    border-radius: 8px;
}
form {
    background: white;
    padding: 20px;
    border-radius: 8px;
    margin-top: 25px;
}
</style>
</head>
<body>

<header>
    <h1>Мій інтернет-магазин</h1>
    <p>Зручний каталог товарів</p>
</header>

<main>
    <h2>Наші товари</h2>

    <input id="search" type="text"
           placeholder="Пошук товарів..."
           oninput="loadProducts()">

    <div id="products">Завантаження...</div>

    <form id="productForm">
        <h2>Додати товар</h2>
        <input id="title" placeholder="Назва товару" required>
        <input id="price" type="number" min="0" step="0.01"
               placeholder="Ціна" required>
        <button type="submit">Додати товар</button>
        <p id="message"></p>
    </form>
</main>

<script>
async function loadProducts() {
    const response = await fetch('/api/v1/products');
    const products = await response.json();

    const search = document.getElementById('search').value.toLowerCase();
    const container = document.getElementById('products');

    container.innerHTML = '';

    const filtered = products.filter(p =>
        p.title.toLowerCase().includes(search)
    );

    if (filtered.length === 0) {
        container.textContent = 'Товарів не знайдено';
        return;
    }

    filtered.forEach(product => {
        const card = document.createElement('div');
        card.className = 'product';

        const name = document.createElement('h3');
        name.textContent = product.title;

        const price = document.createElement('p');
        price.textContent = 'Ціна: ' + product.price + ' грн';

        card.append(name, price);
        container.appendChild(card);
    });
}

document.getElementById('productForm').addEventListener('submit',
async function(event) {
    event.preventDefault();

    const title = document.getElementById('title').value;
    const price = Number(document.getElementById('price').value);

    const response = await fetch('/api/v1/products', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({title: title, price: price})
    });

    const message = document.getElementById('message');

    if (response.ok) {
        message.textContent = 'Товар успішно додано!';
        this.reset();
        loadProducts();
    } else {
        message.textContent = 'Помилка! Перевірте введені дані.';
    }
});

loadProducts();
</script>

</body>
</html>
"""

@app.route('/')
@app.route('/api-demo')
def api_demo():
    return render_template_string(HTML_PAGE)

# --- HEALTH CHECK ---
@app.route('/health')
def health():
    try:
        get_db().execute('SELECT 1')
        return {'status': 'healthy', 'database': 'connected'}, 200
    except sqlite3.Error as e:
        return {'status': 'unhealthy', 'error': str(e)}, 500

if __name__ == '__main__':
    os.makedirs(os.path.dirname(app.config['DATABASE']), exist_ok=True)
    with app.app_context():
        init_db()
    # host='0.0.0.0' обов'язковий для Docker
    app.run(host='0.0.0.0', port=5000, debug=False)