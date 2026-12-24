import tkinter as tk
from tkinter import messagebox
import sqlite3

connection = sqlite3.connect('parking.db')
cursor = connection.cursor()

cursor.execute('''CREATE TABLE IF NOT EXISTS vehicles (
    registration TEXT PRIMARY KEY,
    owner TEXT,
    vehicle_type TEXT
)''')
cursor.execute('''CREATE TABLE IF NOT EXISTS slots (
    slot_number TEXT PRIMARY KEY,
    vehicle_type TEXT,
    status TEXT
)''')
cursor.execute('''CREATE TABLE IF NOT EXISTS parking_records (
    registration TEXT,
    slot_number TEXT,
    vehicle_type TEXT,
    hours INTEGER,
    fee INTEGER,
    status TEXT
)''')

cursor.execute('SELECT slot_number FROM slots')
existing_slots = [row[0] for row in cursor.fetchall()]
for number in range(1, 11):
    car_slot = 'C' + str(number)
    bike_slot = 'B' + str(number)
    if car_slot not in existing_slots:
        cursor.execute('INSERT INTO slots VALUES (?, ?, ?)', (car_slot, 'Car', 'Available'))
    if bike_slot not in existing_slots:
        cursor.execute('INSERT INTO slots VALUES (?, ?, ?)', (bike_slot, 'Bike', 'Available'))
connection.commit()

root = tk.Tk()
root.title('Smart Car Parking Management System')
root.geometry('750x700')
root.configure(bg='lightgray')

heading = tk.Label(root, text='SMART CAR PARKING MANAGEMENT SYSTEM', font=('Arial', 16, 'bold'), bg='lightgray')
heading.pack(pady=10)

# Vehicle registration
vehicle_frame = tk.Frame(root, bg='lightgray')
vehicle_frame.pack(pady=8)
tk.Label(vehicle_frame, text='Vehicle Registration', font=('Arial', 12, 'bold'), bg='lightgray').grid(row=0, column=0, pady=5)
tk.Label(vehicle_frame, text='Registration Number:', bg='lightgray').grid(row=1, column=0, padx=5, pady=3)
registration_entry = tk.Entry(vehicle_frame)
registration_entry.grid(row=1, column=1, padx=5, pady=3)
tk.Label(vehicle_frame, text='Vehicle Type:', bg='lightgray').grid(row=2, column=0, padx=5, pady=3)
vehicle_type_var = tk.StringVar(value='Car')
vehicle_type_menu = tk.OptionMenu(vehicle_frame, vehicle_type_var, 'Car', 'Bike')
vehicle_type_menu.config(width=12)
vehicle_type_menu.grid(row=2, column=1, padx=5, pady=3)


def register_vehicle():
    registration = registration_entry.get().strip().upper()
    vehicle_type = vehicle_type_var.get()
    if not registration:
        messagebox.showerror('Error', 'Please enter the vehicle registration number')
        return
    cursor.execute('SELECT registration FROM vehicles WHERE registration=?', (registration,))
    if cursor.fetchone() is not None:
        messagebox.showerror('Error', 'This vehicle is already registered')
        return
    # The owner column is retained for compatibility with an existing database.
    cursor.execute('INSERT INTO vehicles (registration, owner, vehicle_type) VALUES (?, ?, ?)', (registration, '', vehicle_type))
    connection.commit()
    messagebox.showinfo('Success', 'Vehicle registered successfully')
    registration_entry.delete(0, 'end')
    vehicle_type_var.set('Car')
    registration_entry.focus()


register_button = tk.Button(vehicle_frame, text='Register Vehicle', command=register_vehicle)
register_button.grid(row=3, column=0, pady=5)

# Park vehicle
parking_frame = tk.Frame(root, bg='lightgray')
parking_frame.pack(pady=8)
tk.Label(parking_frame, text='Park Vehicle', font=('Arial', 12, 'bold'), bg='lightgray').grid(row=0, column=0, pady=5)
tk.Label(parking_frame, text='Registration Number:', bg='lightgray').grid(row=1, column=0, padx=5, pady=3)
park_registration_entry = tk.Entry(parking_frame)
park_registration_entry.grid(row=1, column=1, padx=5, pady=3)


def park_vehicle():
    registration = park_registration_entry.get().strip().upper()
    if not registration:
        messagebox.showerror('Error', 'Enter the vehicle registration number')
        return
    cursor.execute('SELECT vehicle_type FROM vehicles WHERE registration=?', (registration,))
    vehicle_result = cursor.fetchone()
    if vehicle_result is None:
        messagebox.showerror('Error', 'Vehicle is not registered')
        return
    vehicle_type = vehicle_result[0]
    cursor.execute('SELECT registration FROM parking_records WHERE registration=? AND status=?', (registration, 'Parked'))
    if cursor.fetchone() is not None:
        messagebox.showerror('Error', 'This vehicle is already parked')
        return
    cursor.execute('SELECT slot_number FROM slots WHERE vehicle_type=? AND status=? ORDER BY slot_number', (vehicle_type, 'Available'))
    available_slot = cursor.fetchone()
    if available_slot is None:
        messagebox.showerror('Error', 'No parking slot is available for this vehicle type')
        return
    slot_number = available_slot[0]
    cursor.execute('UPDATE slots SET status=? WHERE slot_number=?', ('Occupied', slot_number))
    cursor.execute('INSERT INTO parking_records VALUES (?, ?, ?, ?, ?, ?)', (registration, slot_number, vehicle_type, 0, 0, 'Parked'))
    connection.commit()
    messagebox.showinfo('Parking', 'Vehicle parked in slot ' + slot_number)
    park_registration_entry.delete(0, 'end')


park_button = tk.Button(parking_frame, text='Park Vehicle', command=park_vehicle)
park_button.grid(row=2, column=0, pady=5)

# Vehicle checkout
checkout_frame = tk.Frame(root, bg='lightgray')
checkout_frame.pack(pady=8)
tk.Label(checkout_frame, text='Vehicle Checkout', font=('Arial', 12, 'bold'), bg='lightgray').grid(row=0, column=0, pady=5)
tk.Label(checkout_frame, text='Registration Number:', bg='lightgray').grid(row=1, column=0, padx=5, pady=3)
checkout_registration_entry = tk.Entry(checkout_frame)
checkout_registration_entry.grid(row=1, column=1, padx=5, pady=3)
tk.Label(checkout_frame, text='Parking Hours:', bg='lightgray').grid(row=2, column=0, padx=5, pady=3)
hours_entry = tk.Entry(checkout_frame)
hours_entry.grid(row=2, column=1, padx=5, pady=3)


def checkout_vehicle():
    registration = checkout_registration_entry.get().strip().upper()
    hours = hours_entry.get().strip()
    if not registration or not hours:
        messagebox.showerror('Error', 'Enter registration number and parking hours')
        return
    if not hours.isdigit() or int(hours) <= 0:
        messagebox.showerror('Error', 'Parking hours must be a whole number greater than zero')
        return
    cursor.execute('SELECT slot_number, vehicle_type FROM parking_records WHERE registration=? AND status=?', (registration, 'Parked'))
    parked_result = cursor.fetchone()
    if parked_result is None:
        messagebox.showerror('Error', 'This vehicle is not currently parked')
        return
    slot_number, vehicle_type = parked_result
    parking_hours = int(hours)
    fee = parking_hours * (50 if vehicle_type == 'Car' else 30)
    cursor.execute('UPDATE parking_records SET hours=?, fee=?, status=? WHERE registration=? AND status=?', (parking_hours, fee, 'Released', registration, 'Parked'))
    cursor.execute('UPDATE slots SET status=? WHERE slot_number=?', ('Available', slot_number))
    connection.commit()
    messagebox.showinfo('Checkout', 'Vehicle released. Total fee: PKR ' + str(fee))
    checkout_registration_entry.delete(0, 'end')
    hours_entry.delete(0, 'end')


checkout_button = tk.Button(checkout_frame, text='Checkout / Release Vehicle', command=checkout_vehicle)
checkout_button.grid(row=3, column=0, pady=5)

# View parking slots

def view_slots():
    cursor.execute('SELECT slot_number, vehicle_type, status FROM slots ORDER BY vehicle_type, slot_number')
    records = cursor.fetchall()
    output = 'PARKING SLOT STATUS\n\n'
    for record in records:
        output += record[0] + ' - ' + record[1] + ' - ' + record[2] + '\n'
    messagebox.showinfo('Slot Status', output)


# View parking history

def view_history():
    cursor.execute('SELECT registration, slot_number, vehicle_type, hours, fee, status FROM parking_records ORDER BY rowid DESC')
    records = cursor.fetchall()
    output = 'PARKING HISTORY\n\n'
    if not records:
        output += 'No parking records found'
    else:
        for record in records:
            output += 'Registration: ' + record[0] + '\n'
            output += 'Slot: ' + record[1] + '\n'
            output += 'Type: ' + record[2] + '\n'
            output += 'Hours: ' + str(record[3]) + '\n'
            output += 'Fee: PKR ' + str(record[4]) + '\n'
            output += 'Status: ' + record[5] + '\n\n'
    messagebox.showinfo('Parking History', output)


report_frame = tk.Frame(root, bg='lightgray')
report_frame.pack(pady=10)
slots_button = tk.Button(report_frame, text='View Slot Status', command=view_slots)
slots_button.grid(row=0, column=0, padx=8, pady=5)
history_button = tk.Button(report_frame, text='View Parking History', command=view_history)
history_button.grid(row=0, column=1, padx=8, pady=5)

fee_label = tk.Label(root, text='Car: PKR 50 per hour     Bike: PKR 30 per hour', font=('Arial', 11, 'bold'), bg='lightgray')
fee_label.pack(pady=8)


def close_application():
    connection.commit()
    connection.close()
    root.destroy()


root.protocol('WM_DELETE_WINDOW', close_application)
root.mainloop()
