from collections import UserDict, defaultdict
from datetime import datetime, timedelta

# --- Крок 1: Оновлення класів з минулого завдання ---

class Field:
    def __init__(self, value):
        # Зберігаємо значення, яке пройшло валідацію у дочірньому класі
        self.value = value

    def __str__(self):
        return str(self.value)

class Name(Field):
    # Клас для імені, обов'язкове поле
    def __init__(self, value):
        if not value:
            raise ValueError("Name cannot be empty")
        super().__init__(value)

class Phone(Field):
    # Клас для телефону з валідацією 10 цифр
    def __init__(self, value):
        if not (isinstance(value, str) and value.isdigit() and len(value) == 10):
            raise ValueError("Phone number must be a 10-digit string.")
        super().__init__(value)

class Birthday(Field):
    # Новий клас для дня народження з валідацією
    def __init__(self, value):
        try:
            # Перетворюємо рядок DD.MM.YYYY на об'єкт datetime
            date_obj = datetime.strptime(value, '%d.%m.%Y')
            super().__init__(date_obj) # Зберігаємо об'єкт datetime
        except ValueError:
            raise ValueError("Invalid date format. Use DD.MM.YYYY")

    def __str__(self):
        # Повертаємо дату в оригінальному форматі
        return self.value.strftime('%d.%m.%Y')

class Record:
    # Клас запису, тепер з днем народження
    def __init__(self, name):
        self.name = Name(name)
        self.phones = []
        self.birthday = None  # Нове поле, не обов'язкове

    def add_phone(self, phone_number):
        phone = Phone(phone_number)
        self.phones.append(phone)

    def remove_phone(self, phone_number):
        phone_to_remove = self.find_phone(phone_number)
        if phone_to_remove:
            self.phones.remove(phone_to_remove)
        else:
            raise ValueError(f"Phone number {phone_number} not found.")

    def edit_phone(self, old_number, new_number):
        phone_to_edit = self.find_phone(old_number)
        if phone_to_edit:
            phone_to_edit.value = Phone(new_number).value # Валідуємо новий номер
        else:
            raise ValueError(f"Phone number {old_number} not found.")

    def find_phone(self, phone_number):
        for phone in self.phones:
            if phone.value == phone_number:
                return phone
        return None

    def add_birthday(self, date_string):
        # Додаємо день народження
        self.birthday = Birthday(date_string)

    def __str__(self):
        phones_str = '; '.join(p.value for p in self.phones)
        birthday_str = f", birthday: {self.birthday}" if self.birthday else ""
        return f"Contact name: {self.name.value}, phones: {phones_str}{birthday_str}"

class AddressBook(UserDict):
    # Клас адресної книги
    def add_record(self, record: Record):
        self.data[record.name.value] = record

    def find(self, name: str) -> Record:
        return self.data.get(name)

    def delete(self, name: str):
        if name in self.data:
            del self.data[name]
        else:
            raise KeyError(f"Contact {name} not found.")

    def get_upcoming_birthdays(self) -> dict:
        """
        Повертає список користувачів, яких потрібно привітати по днях 
        на наступному тижні.
        """
        today = datetime.today().date()
        upcoming_birthdays = defaultdict(list)

        for record in self.data.values():
            if not record.birthday:
                continue

            bday = record.birthday.value.date()
            
            # Обробка випадків, коли 29 лютого, а рік не високосний
            try:
                birthday_this_year = bday.replace(year=today.year)
            except ValueError:
                birthday_this_year = bday.replace(year=today.year, day=28)

            if birthday_this_year < today:
                try:
                    birthday_this_year = bday.replace(year=today.year + 1)
                except ValueError:
                     birthday_this_year = bday.replace(year=today.year + 1, day=28)

            delta_days = (birthday_this_year - today).days

            # Перевіряємо, чи день народження протягом наступних 7 днів
            if 0 <= delta_days < 7:
                weekday = birthday_this_year.weekday()
                congrats_day_str = birthday_this_year.strftime('%A')
                
                # Якщо субота (5) або неділя (6), переносимо на понеділок (0)
                if weekday == 5:
                    congrats_day_str = "Monday"
                elif weekday == 6:
                    congrats_day_str = "Monday"
                
                upcoming_birthdays[congrats_day_str].append(record.name.value)
        
        return dict(upcoming_birthdays)

# --- Крок 2: Оновлення логіки бота ---

def input_error(func):
    """
    Декоратор для обробки помилок введення.
    """
    def inner(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except ValueError as e:
            return f"Input error: {e}"
        except KeyError as e:
            return f"Contact {e} not found."
        except IndexError:
            return "Invalid command format. Please provide necessary arguments."
        except Exception as e:
            return f"An unexpected error occurred: {e}"
    return inner

def parse_input(user_input):
    """
    Парсить введення на команду та аргументи.
    """
    cmd, *args = user_input.split()
    cmd = cmd.strip().lower()
    return cmd, *args

# --- Функції-обробники команд ---

@input_error
def add_contact(args, book: AddressBook):
    """
    Додає контакт або новий телефон до існуючого контакту.
    """
    name, phone = args
    record = book.find(name)
    message = "Contact updated."
    if record is None:
        record = Record(name)
        book.add_record(record)
        message = "Contact added."
    record.add_phone(phone) # Валідація телефону відбудеться в класі Phone
    return message

@input_error
def change_contact(args, book: AddressBook):
    """
    Змінює телефон для існуючого контакту.
    """
    name, old_phone, new_phone = args
    record = book.find(name)
    if record is None:
        raise KeyError(name)
    record.edit_phone(old_phone, new_phone) # Валідація та пошук відбудуться в Record
    return "Contact phone updated."

@input_error
def show_phone(args, book: AddressBook):
    """
    Показує телефони для вказаного контакту.
    """
    name = args[0]
    record = book.find(name)
    if record is None:
        raise KeyError(name)
    if not record.phones:
        return "Contact has no phones."
    return '; '.join(p.value for p in record.phones)

def show_all(book: AddressBook):
    """
    Показує всі контакти в адресній книзі.
    """
    if not book.data:
        return "Address book is empty."
    return "\n".join(str(record) for record in book.data.values())

@input_error
def add_birthday(args, book: AddressBook):
    """
    Додає день народження до контакту.
    """
    name, bday_str = args
    record = book.find(name)
    if record is None:
        raise KeyError(name)
    record.add_birthday(bday_str) # Валідація дати відбудеться в Record/Birthday
    return "Birthday added."

@input_error
def show_birthday(args, book: AddressBook):
    """
    Показує день народження контакту.
    """
    name = args[0]
    record = book.find(name)
    if record is None:
        raise KeyError(name)
    if record.birthday:
        return str(record.birthday)
    else:
        return "Birthday not set for this contact."

def birthdays(args, book: AddressBook):
    """
    Показує дні народження, що відбудуться наступного тижня.
    """
    upcoming = book.get_upcoming_birthdays()
    
    if not upcoming:
        return "No upcoming birthdays in the next week."

    # Форматуємо вивід
    output = []
    # Виводимо дні по порядку
    days_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
    
    for day in days_order:
        if day in upcoming:
            output.append(f"{day}: {', '.join(upcoming[day])}")
            
    if not output:
        return "No upcoming birthdays on weekdays in the next week."

    return "\n".join(output)

# --- Головна функція ---

def main():
    book = AddressBook()
    print("Welcome to the assistant bot!")
    while True:
        try:
            user_input = input("Enter a command: ")
            if not user_input:
                continue
            
            command, *args = parse_input(user_input)

            if command in ["close", "exit"]:
                print("Good bye!")
                break

            elif command == "hello":
                print("How can I help you?")

            elif command == "add":
                print(add_contact(args, book))

            elif command == "change":
                print(change_contact(args, book))

            elif command == "phone":
                print(show_phone(args, book))

            elif command == "all":
                print(show_all(book))

            elif command == "add-birthday":
                print(add_birthday(args, book))

            elif command == "show-birthday":
                print(show_birthday(args, book))

            elif command == "birthdays":
                print(birthdays(args, book))

            else:
                print("Invalid command.")
        
        except Exception as e:
            # На випадок непередбачуваних помилок, наприклад, 
            # якщо користувач ввів порожній рядок
            print(f"An error occurred: {e}")

if __name__ == "__main__":
    main()
