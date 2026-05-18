import sqlite3, os
import pandas as pd

DB = os.path.join(os.path.dirname(__file__), 'vacancy.db')

def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    conn = get_db()
    conn.executescript('''
        CREATE TABLE IF NOT EXISTS regions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            code TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS specializations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );
        CREATE TABLE IF NOT EXISTS companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            email TEXT,
            inn TEXT,
            kpp TEXT,
            ogrn TEXT
        );
        CREATE TABLE IF NOT EXISTS vacancies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            created_date TEXT,
            region_id INTEGER REFERENCES regions(id),
            company_id INTEGER REFERENCES companies(id),
            salary_from REAL,
            salary_to REAL,
            specialization_id INTEGER REFERENCES specializations(id)
        );
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            login TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('admin','manager','client'))
        );
    ''')
    conn.commit()
    return conn

def import_data(conn):
    base = os.path.dirname(__file__)
    c = conn.cursor()

    # Регионы
    df_r = pd.read_excel(os.path.join(base, 'Регион_import.xlsx'))
    for _, row in df_r.iterrows():
        c.execute("INSERT OR IGNORE INTO regions (name, code) VALUES (?,?)", (str(row['Регион']).strip(), str(row['Код']).strip()))

    # Специализации
    df_s = pd.read_excel(os.path.join(base, 'Специализация_import.xlsx'))
    for _, row in df_s.iterrows():
        c.execute("INSERT OR IGNORE INTO specializations (name) VALUES (?)", (str(row['Специализация']).strip(),))

    # Компании
    df_c = pd.read_excel(os.path.join(base, 'Компании_import.xlsx'))
    for _, row in df_c.iterrows():
        c.execute("INSERT OR IGNORE INTO companies (name, email, inn, kpp, ogrn) VALUES (?,?,?,?,?)",
            (str(row['Компания']).strip(),
             str(row['ЭлектроннаяПочта']).strip() if pd.notna(row['ЭлектроннаяПочта']) else None,
             str(int(row['ИНН'])) if pd.notna(row['ИНН']) else None,
             str(int(row['КПП'])) if pd.notna(row['КПП']) else None,
             str(int(row['ОГРН'])) if pd.notna(row['ОГРН']) else None))

    # Вакансии
    df_v = pd.read_excel(os.path.join(base, 'Вакансии_import.xlsx'))
    for _, row in df_v.iterrows():
        rid = c.execute("SELECT id FROM regions WHERE name=?", (str(row['Регион']).strip(),)).fetchone()
        cid = c.execute("SELECT id FROM companies WHERE name=?", (str(row['Компания']).strip(),)).fetchone()
        sid = c.execute("SELECT id FROM specializations WHERE name=?", (str(row['Специализация']).strip(),)).fetchone()
        c.execute("INSERT INTO vacancies (title, created_date, region_id, company_id, salary_from, salary_to, specialization_id) VALUES (?,?,?,?,?,?,?)",
            (str(row['Вакансия']).strip(),
             str(row['ДатаСоздания'])[:10] if pd.notna(row['ДатаСоздания']) else None,
             rid['id'] if rid else None,
             cid['id'] if cid else None,
             float(row['ЗарплатаОт']) if pd.notna(row['ЗарплатаОт']) else 0,
             float(row['ЗарплатаДо']) if pd.notna(row['ЗарплатаДо']) else 0,
             sid['id'] if sid else None))

    # Пользователи по умолчанию
    users = [
        ('Администратор Системы', 'admin@mail.com', 'admin123', 'admin'),
        ('Менеджер Системы', 'manager@mail.com', 'manager123', 'manager'),
        ('Клиент Системы', 'client@mail.com', 'client123', 'client'),
    ]
    for u in users:
        c.execute("INSERT OR IGNORE INTO users (full_name, login, password, role) VALUES (?,?,?,?)", u)
    conn.commit()

if __name__ == '__main__':
    conn = init_db()
    import_data(conn)
    print(f"DB created: {DB}")
    print(f"Regions: {conn.execute('SELECT COUNT(*) FROM regions').fetchone()[0]}")
    print(f"Specializations: {conn.execute('SELECT COUNT(*) FROM specializations').fetchone()[0]}")
    print(f"Companies: {conn.execute('SELECT COUNT(*) FROM companies').fetchone()[0]}")
    print(f"Vacancies: {conn.execute('SELECT COUNT(*) FROM vacancies').fetchone()[0]}")
    print(f"Users: {conn.execute('SELECT COUNT(*) FROM users').fetchone()[0]}")
    conn.close()
