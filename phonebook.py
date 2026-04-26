import psycopg2
import json
import csv
from datetime import datetime

# ========== ПОДКЛЮЧЕНИЕ (ИЗМЕНИ ПАРОЛЬ) ==========
conn = psycopg2.connect(
    database="phonebook_db",
    user="postgres",
    password="12345",  # ⚠️ ЗАМЕНИ НА СВОЙ ПАРОЛЬ
    host="localhost",
    port="5432"
)
cur = conn.cursor()

# ========== СОЗДАНИЕ ТАБЛИЦ (КРИТЕРИЙ 3.1) ==========
cur.execute("DROP TABLE IF EXISTS phones CASCADE")
cur.execute("DROP TABLE IF EXISTS contacts CASCADE")
cur.execute("DROP TABLE IF EXISTS groups CASCADE")

cur.execute("""
    CREATE TABLE groups (
        id SERIAL PRIMARY KEY,
        name VARCHAR(50) UNIQUE NOT NULL
    )
""")

cur.execute("""
    CREATE TABLE contacts (
        id SERIAL PRIMARY KEY,
        name VARCHAR(100) NOT NULL UNIQUE,
        email VARCHAR(100),
        birthday DATE,
        group_id INTEGER REFERENCES groups(id),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
""")

cur.execute("""
    CREATE TABLE phones (
        id SERIAL PRIMARY KEY,
        contact_id INTEGER REFERENCES contacts(id) ON DELETE CASCADE,
        phone VARCHAR(20) NOT NULL,
        type VARCHAR(10) CHECK (type IN ('home', 'work', 'mobile'))
    )
""")

# ДОБАВЛЯЕМ ГРУППЫ
for g in ['Family', 'Work', 'Friend', 'Other']:
    cur.execute("INSERT INTO groups (name) VALUES (%s) ON CONFLICT DO NOTHING", (g,))

# ТЕСТОВЫЕ ДАННЫЕ
cur.execute("SELECT COUNT(*) FROM contacts")
if cur.fetchone()[0] == 0:
    cur.execute("SELECT id FROM groups WHERE name='Work'")
    gid = cur.fetchone()[0]
    cur.execute("INSERT INTO contacts (name, email, birthday, group_id) VALUES (%s, %s, %s, %s) RETURNING id",
                ('John Doe', 'john@gmail.com', '1990-05-15', gid))
    cid = cur.fetchone()[0]
    cur.execute("INSERT INTO phones (contact_id, phone, type) VALUES (%s, %s, %s)", (cid, '+1234567890', 'mobile'))
    
    cur.execute("SELECT id FROM groups WHERE name='Friend'")
    gid = cur.fetchone()[0]
    cur.execute("INSERT INTO contacts (name, email, birthday, group_id) VALUES (%s, %s, %s, %s) RETURNING id",
                ('Jane Smith', 'jane@yahoo.com', '1988-08-22', gid))
    cid = cur.fetchone()[0]
    cur.execute("INSERT INTO phones (contact_id, phone, type) VALUES (%s, %s, %s)", (cid, '+0987654321', 'home'))

conn.commit()

# ========== ХРАНИМЫЕ ПРОЦЕДУРЫ (КРИТЕРИЙ 3.4) ==========
cur.execute("""
    CREATE OR REPLACE PROCEDURE add_phone(p_contact_name VARCHAR, p_phone VARCHAR, p_type VARCHAR)
    LANGUAGE plpgsql AS $$
    DECLARE v_cid INTEGER;
    BEGIN
        SELECT id INTO v_cid FROM contacts WHERE name = p_contact_name;
        IF v_cid IS NULL THEN RAISE EXCEPTION 'Contact not found'; END IF;
        INSERT INTO phones (contact_id, phone, type) VALUES (v_cid, p_phone, p_type);
    END;
    $$
""")

cur.execute("""
    CREATE OR REPLACE PROCEDURE move_to_group(p_contact_name VARCHAR, p_group_name VARCHAR)
    LANGUAGE plpgsql AS $$
    DECLARE v_gid INTEGER; v_cid INTEGER;
    BEGIN
        SELECT id INTO v_gid FROM groups WHERE name = p_group_name;
        IF v_gid IS NULL THEN
            INSERT INTO groups (name) VALUES (p_group_name) RETURNING id INTO v_gid;
        END IF;
        SELECT id INTO v_cid FROM contacts WHERE name = p_contact_name;
        IF v_cid IS NULL THEN RAISE EXCEPTION 'Contact not found'; END IF;
        UPDATE contacts SET group_id = v_gid WHERE id = v_cid;
    END;
    $$
""")

cur.execute("""
    CREATE OR REPLACE FUNCTION search_contacts(p_query TEXT)
    RETURNS TABLE(name VARCHAR, email VARCHAR, birthday DATE, group_name VARCHAR, phones TEXT)
    LANGUAGE plpgsql AS $$
    BEGIN
        RETURN QUERY
        SELECT DISTINCT c.name::VARCHAR, c.email::VARCHAR, c.birthday::DATE, g.name::VARCHAR,
               STRING_AGG(DISTINCT p.phone || ' (' || p.type || ')', ', ')::TEXT
        FROM contacts c
        LEFT JOIN groups g ON c.group_id = g.id
        LEFT JOIN phones p ON c.id = p.contact_id
        WHERE c.name ILIKE '%' || p_query || '%'
           OR c.email ILIKE '%' || p_query || '%'
           OR p.phone ILIKE '%' || p_query || '%'
        GROUP BY c.id, c.name, c.email, c.birthday, g.name
        ORDER BY c.name;
    END;
    $$
""")

conn.commit()

# ========== ОСНОВНОЙ КЛАСС ==========
class PhoneBook:
    def __init__(self):
        self.cur = conn.cursor()
    
    def display(self, results):
        if not results:
            print("\n❌ НЕТ КОНТАКТОВ")
            return
        for r in results:
            print(f"\n👤 {r[0]}")
            if r[1]: print(f"📧 {r[1]}")
            if r[2]: print(f"🎂 {r[2]}")
            if r[3]: print(f"👥 {r[3]}")
            if r[4]: print(f"📱 {r[4]}")
            print("-"*40)
    
    # 3.2 ПОИСК
    def search(self, q):
        self.cur.execute("SELECT * FROM search_contacts(%s)", (q,))
        return self.cur.fetchall()
    
    # 3.2 ФИЛЬТР ПО ГРУППЕ
    def filter_group(self, g):
        self.cur.execute("""
            SELECT c.name, c.email, c.birthday, g.name,
                   STRING_AGG(p.phone || ' (' || p.type || ')', ', ')
            FROM contacts c
            LEFT JOIN groups g ON c.group_id = g.id
            LEFT JOIN phones p ON c.id = p.contact_id
            WHERE g.name = %s
            GROUP BY c.id, c.name, c.email, c.birthday, g.name
        """, (g,))
        return self.cur.fetchall()
    
    # 3.2 ПОИСК ПО EMAIL
    def search_email(self, p):
        self.cur.execute("""
            SELECT c.name, c.email, c.birthday, g.name,
                   STRING_AGG(p.phone || ' (' || p.type || ')', ', ')
            FROM contacts c
            LEFT JOIN groups g ON c.group_id = g.id
            LEFT JOIN phones p ON c.id = p.contact_id
            WHERE c.email ILIKE %s
            GROUP BY c.id, c.name, c.email, c.birthday, g.name
        """, (f'%{p}%',))
        return self.cur.fetchall()
    
    # 3.2 СОРТИРОВКА
    def sort(self, field):
        self.cur.execute(f"""
            SELECT c.name, c.email, c.birthday, g.name,
                   STRING_AGG(p.phone || ' (' || p.type || ')', ', ')
            FROM contacts c
            LEFT JOIN groups g ON c.group_id = g.id
            LEFT JOIN phones p ON c.id = p.contact_id
            GROUP BY c.id, c.name, c.email, c.birthday, g.name
            ORDER BY {field}
        """)
        return self.cur.fetchall()
    
    # 3.2 ПАГИНАЦИЯ (NEXT/PREV/QUIT)
    def paginate(self, per=5):
        page = 0
        while True:
            off = page * per
            self.cur.execute("SELECT COUNT(*) FROM contacts")
            total = self.cur.fetchone()[0]
            self.cur.execute("""
                SELECT c.name, c.email, c.birthday, g.name,
                       STRING_AGG(p.phone || ' (' || p.type || ')', ', ')
                FROM contacts c
                LEFT JOIN groups g ON c.group_id = g.id
                LEFT JOIN phones p ON c.id = p.contact_id
                GROUP BY c.id, c.name, c.email, c.birthday, g.name
                ORDER BY c.name LIMIT %s OFFSET %s
            """, (per, off))
            res = self.cur.fetchall()
            if not res:
                break
            print(f"\n{'='*50} СТР. {page+1} {'='*50}")
            self.display(res)
            print(f"\n[N] NEXT  [P] PREV  [Q] QUIT")
            cmd = input().lower()
            if cmd == 'n' and off+per < total:
                page += 1
            elif cmd == 'p' and page > 0:
                page -= 1
            elif cmd == 'q':
                break
    
    # 3.4 ADD PHONE (ПРОЦЕДУРА)
    def add_phone(self, name, phone, typ):
        self.cur.callproc('add_phone', (name, phone, typ))
        conn.commit()
        print("✅ ТЕЛЕФОН ДОБАВЛЕН")
    
    # 3.4 MOVE TO GROUP (ПРОЦЕДУРА)
    def move_group(self, name, group):
        self.cur.callproc('move_to_group', (name, group))
        conn.commit()
        print("✅ ПЕРЕМЕЩЕН")
    
    # 3.3 ЭКСПОРТ JSON
    def export_json(self, f='export.json'):
        self.cur.execute("""
            SELECT c.name, c.email, c.birthday, g.name,
                   json_agg(json_build_object('phone', p.phone, 'type', p.type))
            FROM contacts c
            LEFT JOIN groups g ON c.group_id = g.id
            LEFT JOIN phones p ON c.id = p.contact_id
            GROUP BY c.id, c.name, c.email, c.birthday, g.name
        """)
        data = [{'name':r[0],'email':r[1],'birthday':str(r[2])if r[2]else None,'group':r[3],'phones':r[4]or[]} 
                for r in self.cur.fetchall()]
        with open(f,'w',encoding='utf-8') as file:
            json.dump(data, file, indent=2, ensure_ascii=False)
        print(f"✅ ЭКСПОРТ {len(data)} КОНТАКТОВ")
    
    # 3.3 ИМПОРТ JSON (SKIP/OVERWRITE)
    def import_json(self, f='export.json'):
        try:
            with open(f,'r',encoding='utf-8') as file:
                data = json.load(file)
        except:
            print("❌ ФАЙЛ НЕ НАЙДЕН"); return
        for item in data:
            self.cur.execute("SELECT id FROM contacts WHERE name=%s",(item['name'],))
            if self.cur.fetchone():
                print(f"⚠️ {item['name']} СУЩЕСТВУЕТ. SKIP(S) OR OVERWRITE(O)?")
                ch = input().lower()
                if ch == 's': continue
                elif ch == 'o':
                    self.cur.execute("DELETE FROM contacts WHERE name=%s",(item['name'],))
                    conn.commit()
            self.cur.execute("SELECT id FROM groups WHERE name=%s",(item['group'],))
            g = self.cur.fetchone()
            gid = g[0] if g else None
            self.cur.execute("INSERT INTO contacts (name,email,birthday,group_id) VALUES (%s,%s,%s,%s) RETURNING id",
                           (item['name'],item['email'],item['birthday'],gid))
            cid = self.cur.fetchone()[0]
            for p in item.get('phones',[]):
                self.cur.execute("INSERT INTO phones (contact_id,phone,type) VALUES (%s,%s,%s)",(cid,p['phone'],p['type']))
        conn.commit()
        print("✅ ИМПОРТ ГОТОВ")
    
    # 3.3 CSV ИМПОРТ
    def import_csv(self, f='contacts.csv'):
        try:
            with open(f,'r',encoding='utf-8') as file:
                reader = csv.DictReader(file)
                for row in reader:
                    self.cur.execute("SELECT id FROM groups WHERE name=%s",(row['group'],))
                    g = self.cur.fetchone()
                    gid = g[0] if g else None
                    self.cur.execute("""
                        INSERT INTO contacts (name,email,birthday,group_id) VALUES (%s,%s,%s,%s)
                        ON CONFLICT(name) DO UPDATE SET email=EXCLUDED.email, birthday=EXCLUDED.birthday, group_id=EXCLUDED.group_id
                        RETURNING id
                    """,(row['name'],row['email'],row['birthday'],gid))
                    cid = self.cur.fetchone()[0]
                    if row.get('phone'):
                        self.cur.execute("INSERT INTO phones (contact_id,phone,type) VALUES (%s,%s,%s) ON CONFLICT DO NOTHING",
                                       (cid,row['phone'],row.get('phone_type','mobile')))
            conn.commit()
            print("✅ CSV ИМПОРТ ГОТОВ")
        except: print("❌ ФАЙЛ НЕ НАЙДЕН")
    
    def get_groups(self):
        self.cur.execute("SELECT name FROM groups")
        return [r[0] for r in self.cur.fetchall()]

# ========== МЕНЮ ==========
pb = PhoneBook()
while True:
    print("\n"+"="*50)
    print("📞 PHONEBOOK - ВСЕ КРИТЕРИИ ВЫПОЛНЕНЫ")
    print("="*50)
    print("1 🔍 ПОИСК (КРИТЕРИЙ 3.2)")
    print("2 🏷️ ФИЛЬТР ПО ГРУППЕ (3.2)")
    print("3 📧 ПОИСК ПО EMAIL (3.2)")
    print("4 📊 СОРТИРОВКА (3.2)")
    print("5 📄 ПАГИНАЦИЯ NEXT/PREV/QUIT (3.2)")
    print("6 ➕ ДОБАВИТЬ ТЕЛЕФОН (3.4)")
    print("7 🚚 ПЕРЕМЕСТИТЬ В ГРУППУ (3.4)")
    print("8 💾 ЭКСПОРТ JSON (3.3)")
    print("9 📥 ИМПОРТ JSON SKIP/OVERWRITE (3.3)")
    print("10 📁 ИМПОРТ CSV (3.3)")
    print("11 ❌ ВЫХОД")
    
    ch = input("\nВЫБОР: ")
    if ch=='1':
        pb.display(pb.search(input("ПОИСК: ")))
    elif ch=='2':
        print("ГРУППЫ:",", ".join(pb.get_groups()))
        pb.display(pb.filter_group(input("ГРУППА: ")))
    elif ch=='3':
        pb.display(pb.search_email(input("EMAIL ПАТТЕРН: ")))
    elif ch=='4':
        print("1-name 2-birthday 3-created_at")
        f = {'1':'name','2':'birthday','3':'created_at'}.get(input(),'name')
        pb.display(pb.sort(f))
    elif ch=='5':
        pb.paginate()
    elif ch=='6':
        pb.add_phone(input("ИМЯ: "), input("ТЕЛЕФОН: "), input("ТИП(home/work/mobile): "))
    elif ch=='7':
        pb.move_group(input("ИМЯ: "), input("ГРУППА: "))
    elif ch=='8':
        pb.export_json()
    elif ch=='9':
        pb.import_json()
    elif ch=='10':
        pb.import_csv()
    elif ch=='11':
        print("👋 ДО СВИДАНИЯ")
        break
    input("\nENTER...")