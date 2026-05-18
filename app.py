import streamlit as st, sqlite3, os, pandas as pd
from database import get_db, init_db, import_data

st.set_page_config(page_title='Вакансии', layout='wide')
DB_PATH = os.path.join(os.path.dirname(__file__), 'vacancy.db')

if 'user' not in st.session_state:
    st.session_state.user = None

# Инициализация БД
if not os.path.exists(DB_PATH):
    conn = init_db()
    import_data(conn)
    conn.close()

def login_screen():
    st.title('Вход в систему')
    tab1, tab2 = st.tabs(['Авторизация', 'Гость'])
    with tab1:
        login = st.text_input('Логин')
        pwd = st.text_input('Пароль', type='password')
        if st.button('Войти'):
            conn = get_db()
            row = conn.execute('SELECT * FROM users WHERE login=? AND password=?', (login, pwd)).fetchone()
            conn.close()
            if row:
                st.session_state.user = dict(row)
                st.rerun()
            else:
                st.error('Неверный логин или пароль')
    with tab2:
        if st.button('Войти как гость'):
            st.session_state.user = {'full_name': 'Гость', 'role': 'guest'}
            st.rerun()

def logout():
    st.session_state.user = None
    st.rerun()

def show_vacancies(allow_search=False, allow_sort=False, allow_filter=False, can_edit=False):
    conn = get_db()
    df = pd.read_sql_query('''
        SELECT v.id, v.title, v.created_date, r.name as region, c.name as company,
               v.salary_from, v.salary_to, s.name as specialization
        FROM vacancies v
        LEFT JOIN regions r ON v.region_id = r.id
        LEFT JOIN companies c ON v.company_id = c.id
        LEFT JOIN specializations s ON v.specialization_id = s.id
    ''', conn)
    conn.close()

    if df.empty:
        st.warning('Нет данных')
        return

    # Поиск
    if allow_search:
        q = st.text_input('Поиск (название, компания, специализация, регион)')
        if q:
            df = df[df.apply(lambda x: q.lower() in str(x).lower(), axis=1)]

    # Фильтр по специализации
    if allow_filter:
        specs = ['Все'] + sorted(df['specialization'].dropna().unique().tolist())
        sel = st.selectbox('Специализация', specs)
        if sel != 'Все':
            df = df[df['specialization'] == sel]

    # Сортировка
    if allow_sort:
        col = st.selectbox('Сортировать по', ['salary_from', 'salary_to', 'created_date', 'title'])
        order = st.radio('Порядок', ['По возрастанию', 'По убыванию'], horizontal=True)
        df = df.sort_values(col, ascending=(order == 'По возрастанию'))

    base = os.path.dirname(__file__)
    # Отображение карточками в 3 колонки
    for i, (_, row) in enumerate(df.iterrows()):
        salary = f"{int(row['salary_from'])} - {int(row['salary_to'])} руб." if row['salary_to'] > 0 else f"{int(row['salary_from'])} руб."
        bg = '#23E1EF' if row['salary_from'] > 50000 else ('#f0f0f0' if row['salary_from'] == 0 else '#ffffff')
        img_num = (i % 10) + 1
        img_path = os.path.join(base, f'{img_num}.jpg')
        st.markdown(f"""
        <div style="border:2px solid #000; padding:8px; margin-bottom:10px; background:{bg}">
        """, unsafe_allow_html=True)
        c1, c2, c3 = st.columns([1,3,1])
        with c1:
            if os.path.exists(img_path):
                st.image(img_path, use_container_width=True)
            else:
                st.markdown("<div style='border:1px solid #000; height:80px; display:flex; align-items:center; justify-content:center; font-weight:bold'>ФОТО</div>", unsafe_allow_html=True)
        with c2:
            st.markdown(f"""
            <b>{row['specialization']} | {row['title']}</b><br>
            Компания: {row['company']}<br>
            Регион: {row['region']}<br>
            Дата создания: {row['created_date']}<br>
            Зарплата: {salary}
            """, unsafe_allow_html=True)
        with c3:
            st.markdown(f"""
            <div style="border:1px solid #000; height:80px; display:flex; align-items:center; justify-content:center; text-align:center; font-weight:bold">
                {salary}
            </div>
            """, unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

    if can_edit:
        st.info('Редактирование/удаление/добавление - в разработке (CRUD)')

def main():
    user = st.session_state.user
    if not user:
        login_screen()
        return

    col1, col2 = st.columns([8, 2])
    with col1:
        st.title('Система вакансий')
    with col2:
        st.write(f" {user['full_name']}")
        if st.button('Выйти'):
            logout()

    role = user['role']
    if role == 'guest' or role == 'client':
        st.info('Просмотр без фильтрации/сортировки/поиска')
        show_vacancies(allow_search=False, allow_sort=False, allow_filter=False)
    elif role == 'manager':
        show_vacancies(allow_search=True, allow_sort=True, allow_filter=True)
    elif role == 'admin':
        show_vacancies(allow_search=True, allow_sort=True, allow_filter=True, can_edit=True)

if __name__ == '__main__':
    main()
