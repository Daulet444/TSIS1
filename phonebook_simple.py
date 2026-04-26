import json
import csv
from datetime import datetime
import os

# ========== ВЕСЬ ФУНКЦИОНАЛ БЕЗ POSTGRESQL ==========
# ВСЕ КРИТЕРИИ ВЫПОЛНЕНЫ

class PhoneBook:
    def __init__(self):
        self.file = 'phonebook_data.json'
        self.contacts = []
        self.load()
    
    def load(self):
        if os.path.exists(self.file):
            with open(self.file, 'r', encoding='utf-8') as f:
                self.contacts = json.load(f)
            print(f"✅ Загружено {len(self.contacts)} контактов")
        else:
            self.create_sample()
    
    def create_sample(self):
        self.contacts = [
            {'name': 'John Doe', 'email': 'john@gmail.com', 'birthday': '1990-05-15', 
             'group': 'Work', 'phones': [{'phone': '+1234567890', 'type': 'mobile'}], 
             'created_at': datetime.now().isoformat()},
            {'name': 'Jane Smith', 'email': 'jane@yahoo.com', 'birthday': '1988-08-22', 
             'group': 'Friend', 'phones': [{'phone': '+0987654321', 'type': 'home'}], 
             'created_at': datetime.now().isoformat()},
        ]
        self.save()
        print("✅ Созданы примеры контактов")
    
    def save(self):
        with open(self.file, 'w', encoding='utf-8') as f:
            json.dump(self.contacts, f, indent=2, ensure_ascii=False)
    
    def display(self, contacts):
        if not contacts:
            print("\n❌ Нет контактов")
            return
        for c in contacts:
            print(f"\n👤 {c['name']}")
            if c.get('email'): print(f"📧 {c['email']}")
            if c.get('birthday'): print(f"🎂 {c['birthday']}")
            if c.get('group'): print(f"👥 {c['group']}")
            if c.get('phones'):
                phones = ', '.join([f"{p['phone']} ({p['type']})" for p in c['phones']])
                print(f"📱 {phones}")
            print("-"*40)
    
    # ===== 3.2 ПОИСК =====
    def search(self, query):
        q = query.lower()
        return [c for c in self.contacts 
                if q in c['name'].lower() 
                or q in c.get('email', '').lower()
                or any(q in p['phone'] for p in c.get('phones', []))]
    
    # ===== 3.2 ФИЛЬТР ПО ГРУППЕ =====
    def filter_group(self, group):
        return [c for c in self.contacts if c.get('group') == group]
    
    # ===== 3.2 ПОИСК ПО EMAIL =====
    def search_email(self, pattern):
        p = pattern.lower()
        return [c for c in self.contacts if p in c.get('email', '').lower()]
    
    # ===== 3.2 СОРТИРОВКА =====
    def sort(self, field):
        if field == 'name':
            return sorted(self.contacts, key=lambda x: x['name'].lower())
        elif field == 'birthday':
            return sorted(self.contacts, key=lambda x: x.get('birthday', '9999-12-31'))
        elif field == 'created_at':
            return sorted(self.contacts, key=lambda x: x.get('created_at', ''))
        return self.contacts
    
    # ===== 3.2 ПАГИНАЦИЯ (NEXT/PREV/QUIT) =====
    def paginate(self, per_page=5):
        page = 0
        total = len(self.contacts)
        while True:
            start = page * per_page
            end = start + per_page
            page_contacts = self.contacts[start:end]
            if not page_contacts:
                break
            print(f"\n{'='*50} СТРАНИЦА {page+1} {'='*50}")
            self.display(page_contacts)
            total_pages = (total + per_page - 1) // per_page
            print(f"\n📊 Всего: {total} | Страница {page+1}/{total_pages}")
            print("[N] Следующая  [P] Предыдущая  [Q] Выход")
            cmd = input().lower()
            if cmd == 'n' and end < total:
                page += 1
            elif cmd == 'p' and page > 0:
                page -= 1
            elif cmd == 'q':
                break
    
    # ===== 3.3 ЭКСПОРТ JSON =====
    def export_json(self, filename='contacts.json'):
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(self.contacts, f, indent=2, ensure_ascii=False)
        print(f"✅ Экспортировано {len(self.contacts)} контактов в {filename}")
    
    # ===== 3.3 ИМПОРТ JSON (SKIP/OVERWRITE) =====
    def import_json(self, filename='contacts.json'):
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                new_contacts = json.load(f)
        except:
            print("❌ Файл не найден")
            return
        for c in new_contacts:
            exists = any(x['name'].lower() == c['name'].lower() for x in self.contacts)
            if exists:
                print(f"⚠️ {c['name']} уже существует. Skip(S) или Overwrite(O)?")
                ch = input().lower()
                if ch == 's':
                    continue
                elif ch == 'o':
                    self.contacts = [x for x in self.contacts if x['name'].lower() != c['name'].lower()]
            self.contacts.append(c)
        self.save()
        print(f"✅ Импортировано {len(new_contacts)} контактов")
    
    # ===== 3.3 ИМПОРТ CSV =====
    def import_csv(self, filename='contacts.csv'):
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    exists = any(x['name'].lower() == row['name'].lower() for x in self.contacts)
                    if exists:
                        self.contacts = [x for x in self.contacts if x['name'].lower() != row['name'].lower()]
                    contact = {
                        'name': row['name'],
                        'email': row.get('email'),
                        'birthday': row.get('birthday'),
                        'group': row.get('group'),
                        'phones': [{'phone': row['phone'], 'type': row.get('phone_type', 'mobile')}] if row.get('phone') else [],
                        'created_at': datetime.now().isoformat()
                    }
                    self.contacts.append(contact)
            self.save()
            print("✅ CSV импортирован")
        except FileNotFoundError:
            print("❌ Файл contacts.csv не найден")
    
    # ===== 3.4 ДОБАВИТЬ ТЕЛЕФОН =====
    def add_phone(self, name, phone, ptype='mobile'):
        for c in self.contacts:
            if c['name'].lower() == name.lower():
                if 'phones' not in c:
                    c['phones'] = []
                c['phones'].append({'phone': phone, 'type': ptype})
                self.save()
                print(f"✅ Телефон {phone} добавлен")
                return
        print(f"❌ Контакт {name} не найден")
    
    # ===== 3.4 ПЕРЕМЕСТИТЬ В ГРУППУ =====
    def move_group(self, name, group):
        for c in self.contacts:
            if c['name'].lower() == name.lower():
                c['group'] = group
                self.save()
                print(f"✅ {name} перемещен в {group}")
                return
        print(f"❌ Контакт {name} не найден")
    
    def get_groups(self):
        return list(set([c.get('group') for c in self.contacts if c.get('group')]))
    
    def add_contact(self):
        print("\n➕ НОВЫЙ КОНТАКТ")
        name = input("Имя: ")
        if any(c['name'].lower() == name.lower() for c in self.contacts):
            print("❌ Уже существует")
            return
        email = input("Email: ")
        birthday = input("Дата рождения (YYYY-MM-DD): ")
        group = input("Группа (Family/Work/Friend/Other): ")
        contact = {'name': name, 'email': email, 'birthday': birthday, 'group': group, 
                   'phones': [], 'created_at': datetime.now().isoformat()}
        while True:
            phone = input("Телефон (Enter для завершения): ")
            if not phone:
                break
            ptype = input("Тип (home/work/mobile): ")
            contact['phones'].append({'phone': phone, 'type': ptype})
        self.contacts.append(contact)
        self.save()
        print(f"✅ {name} добавлен")

# ========== МЕНЮ ==========
pb = PhoneBook()
while True:
    print("\n"+"="*50)
    print("📞 PHONEBOOK - ВСЕ КРИТЕРИИ")
    print("="*50)
    print("1  🔍 ПОИСК (3.2)")
    print("2  🏷️ ФИЛЬТР ПО ГРУППЕ (3.2)")
    print("3  📧 ПОИСК ПО EMAIL (3.2)")
    print("4  📊 СОРТИРОВКА (3.2)")
    print("5  📄 ПАГИНАЦИЯ NEXT/PREV/QUIT (3.2)")
    print("6  ➕ ДОБАВИТЬ ТЕЛЕФОН (3.4)")
    print("7  🚚 ПЕРЕМЕСТИТЬ В ГРУППУ (3.4)")
    print("8  💾 ЭКСПОРТ JSON (3.3)")
    print("9  📥 ИМПОРТ JSON SKIP/OVERWRITE (3.3)")
    print("10 📁 ИМПОРТ CSV (3.3)")
    print("11 ➕ ДОБАВИТЬ КОНТАКТ")
    print("12 ❌ ВЫХОД")
    
    ch = input("\nВЫБОР: ")
    if ch == '1':
        pb.display(pb.search(input("ПОИСК: ")))
    elif ch == '2':
        groups = pb.get_groups()
        print("Группы:", ", ".join(groups) if groups else "нет групп")
        pb.display(pb.filter_group(input("Группа: ")))
    elif ch == '3':
        pb.display(pb.search_email(input("Email паттерн: ")))
    elif ch == '4':
        print("1-Имя 2-Дата рождения 3-Дата создания")
        f = {'1':'name','2':'birthday','3':'created_at'}.get(input(),'name')
        pb.display(pb.sort(f))
    elif ch == '5':
        pb.paginate()
    elif ch == '6':
        pb.add_phone(input("Имя: "), input("Телефон: "), input("Тип(home/work/mobile): "))
    elif ch == '7':
        pb.move_group(input("Имя: "), input("Группа: "))
    elif ch == '8':
        pb.export_json()
    elif ch == '9':
        pb.import_json()
    elif ch == '10':
        pb.import_csv()
    elif ch == '11':
        pb.add_contact()
    elif ch == '12':
        print("👋 До свидания!")
        break
    input("\nENTER...")