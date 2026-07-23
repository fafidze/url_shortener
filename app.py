import sqlite3
import string
import random
from flask import Flask, render_template, request, redirect, url_for, flash

app = Flask(__name__)
app.secret_key = 'super-secret-key-for-url-shortener'

def get_db_connection():
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS urls (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            original_url TEXT NOT NULL,
            short_code TEXT NOT NULL UNIQUE,
            clicks INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

def generate_short_code(length=6):
    characters = string.ascii_letters + string.digits
    return ''.join(random.choice(characters) for _ in range(length))

@app.route('/', methods=['GET', 'POST'])
def index():
    conn = get_db_connection()
    if request.method == 'POST':
        url = request.form['url'].strip()
        
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url

        existing = conn.execute('SELECT short_code FROM urls WHERE original_url = ?', (url,)).fetchone()
        
        if existing:
            short_code = existing['short_code']
        else:
            short_code = generate_short_code()
            conn.execute('INSERT INTO urls (original_url, short_code) VALUES (?, ?)', (url, short_code))
            conn.commit()
        
        conn.close()
        return render_template('index.html', short_url=request.host_url + short_code, short_code=short_code)

    urls = conn.execute('SELECT * FROM urls ORDER BY created_at DESC LIMIT 10').fetchall()
    conn.close()
    return render_template('index.html', urls=urls)

@app.route('/<short_code>')
def redirect_to_url(short_code):
    conn = get_db_connection()
    url_data = conn.execute('SELECT * FROM urls WHERE short_code = ?', (short_code,)).fetchone()
    
    if url_data:
        conn.execute('UPDATE urls SET clicks = clicks + 1 WHERE short_code = ?', (short_code,))
        conn.commit()
        conn.close()
        return redirect(url_data['original_url'])
    
    conn.close()
    return "Ссылка не найдена", 404

if __name__ == '__main__':
    init_db()
    app.run(debug=True)