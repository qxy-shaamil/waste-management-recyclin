import csv
from datetime import date
import json
import os

waste_types = ('plastic', 'paper', 'metal', 'glass', 'organic')
areas = ('indiranagar', 'koramangala', 'jayanagar', 'whitefield')

def log():
    r_id = input('enter record id: ')

    while True:
        j = 1
        for i in areas:
            print(j, ':', i)
            j += 1
        print('select: ')
        try:
            entered_area = int(input('selection: '))
        except:
            print('only numbers from the list')
        if entered_area <= len(areas) and entered_area > 0:
            break
        print('try again:')

    while True:
        j = 1
        for i in waste_types:
            print(j, ':', i)
            j+=1
        print('select: ')
        try:
            entered_waste_type = int(input('selection: '))
        except:
            print('only numbers from the list')
        if entered_waste_type <= len(waste_types) and entered_waste_type > 0:
            break

    quantity = input('enter quantity: ')

    while True:
        d = input('enter date: ')
        try:
            collection_date = date.strptime(d, '%F')
        except:
            print('invalid format')
        else:
            break

    return [r_id, areas[entered_area-1], waste_types[entered_waste_type-1], quantity, collection_date.strftime('%F')]

def disp_records():
    try:
        size = os.path.getsize('collections.csv')
    except FileNotFoundError:
        init_header_for_file()
    else:
        if size == 0:
            init_header_for_file()
        else:
            with open('collections.csv', 'r') as f:
                reader = csv.reader(f)
                h = next(reader)
                if header != h:
                    init_header_for_file()

header = ['id', 'area', 'waste type', 'quantity', 'date']

def init_header_for_file():
    with open('collections.csv', 'w') as f:
        writer = csv.writer(f)
        writer.writerow(header)

print(log())
print(disp_records())
