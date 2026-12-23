import csv
from datetime import date
from functools import reduce
import json

waste_types = ('plastic', 'paper', 'metal', 'glass', 'organic')
recyclable = ('plastic', 'paper', 'metal', 'glass')
areas = ('indiranagar', 'koramangala', 'jayanagar', 'whitefield')
collection_status = ('pending', 'collected')
recycling_status = ('pending', 'recycled')
header = ['id', 'area', 'waste type', 'quantity', 'date', 'status']
low_rate = 30  # recycling % below this is "low"


# ---------- input ----------

def choose(title, options):
    while True:
        print(title)
        for j, item in enumerate(options, 1):
            print(j, ':', item)
        try:
            n = int(input('selection: '))
        except ValueError:
            print('only numbers from the list')
            continue
        if 0 < n <= len(options):
            return options[n - 1]
        print('try again')


def ask_text(prompt):
    while True:
        text = input(prompt).strip()
        if text:
            return text
        print('cannot be empty')


def ask_quantity():
    while True:
        try:
            q = float(input('enter quantity (kg): '))
        except ValueError:
            print('numbers only')
            continue
        if 0 < q < float('inf'):
            return q
        print('must be a number above 0')


def ask_date():
    while True:
        try:
            d = date.strptime(input('enter date (YYYY-MM-DD): '), '%Y-%m-%d')
        except ValueError:
            print('invalid date')
        else:
            return d.strftime('%Y-%m-%d')


# ---------- files ----------

def load_collections():
    try:
        with open('collections.csv', 'r', newline='') as f:
            rows = list(csv.DictReader(f))
    except FileNotFoundError:
        return []
    for r in rows:
        r['quantity'] = float(r['quantity'])
        r['status'] = r.get('status') or 'pending'
    return rows


def save_collections(records):
    with open('collections.csv', 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=header)
        writer.writeheader()
        writer.writerows(records)


def load_recycling():
    try:
        with open('recycling.json', 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        return []
    except json.JSONDecodeError:
        # stop here so a damaged file is not overwritten
        raise SystemExit('recycling.json is damaged, fix it first')


def save_recycling(recycling):
    with open('recycling.json', 'w') as f:
        json.dump(recycling, f, indent=4)


# ---------- helpers ----------

def find(records, r_id):
    return next(filter(lambda r: r['id'] == r_id, records), None)


def total(records):
    return reduce(lambda acc, r: acc + r['quantity'], records, 0)


def in_area(records, area):
    return list(filter(lambda r: r['area'] == area, records))


def linked(recycling, c_id):
    return list(filter(lambda t: t['collection_id'] == c_id, recycling))


def recycled_qty(records, recycling):
    ids = [r['id'] for r in records]
    done = filter(lambda t: t['status'] == 'recycled' and t['collection_id'] in ids, recycling)
    return total(done)


def rate(records, recycling):
    collected = total(records)
    if collected == 0:
        return 0
    return recycled_qty(records, recycling) / collected * 100


def area_totals(records):
    totals = [(a, total(in_area(records, a))) for a in areas if in_area(records, a)]
    return sorted(totals, key=lambda t: t[1], reverse=True)


def show(records):
    if not records:
        print('no records')
        return
    print(f"{'id':<8}{'area':<14}{'type':<10}{'kg':>8}  {'date':<12}status")
    for r in records:
        print(f"{r['id']:<8}{r['area']:<14}{r['waste type']:<10}{r['quantity']:>8.2f}  {r['date']:<12}{r['status']}")


# ---------- A. collection ----------

def log(records, recycling):
    r_id = ask_text('enter record id: ')
    if find(records, r_id):
        print('id already exists')
        return
    records.append({
        'id': r_id,
        'area': choose('area', areas),
        'waste type': choose('waste type', waste_types),
        'quantity': ask_quantity(),
        'date': ask_date(),
        'status': choose('status', collection_status),
    })
    save_collections(records)
    print('saved')


def disp_records(records, recycling):
    show(records)


def search(records, recycling):
    if choose('search by', ('id', 'area')) == 'id':
        r = find(records, ask_text('enter record id: '))
        show([r] if r else [])
    else:
        show(in_area(records, choose('area', areas)))


def update(records, recycling):
    r = find(records, ask_text('enter record id: '))
    if not r:
        print('not found')
        return
    show([r])
    field = choose('change', tuple(header[1:]))
    used = linked(recycling, r['id'])
    if used and field in ('waste type', 'status'):
        print('cannot change: this record has recycling entries')
        return
    if field == 'area':
        r[field] = choose('area', areas)
    elif field == 'waste type':
        r[field] = choose('waste type', waste_types)
    elif field == 'status':
        r[field] = choose('status', collection_status)
    elif field == 'date':
        r[field] = ask_date()
    else:
        q = ask_quantity()
        if q < total(used):
            print('less than the quantity already sent for recycling')
            return
        r[field] = q
    save_collections(records)
    print('updated')


def pending(records, recycling):
    waiting = list(filter(lambda r: r['status'] == 'pending', records))
    print('areas pending:', ', '.join({r['area'] for r in waiting}) or 'none')
    show(waiting)


def by_type(records, recycling):
    for w in waste_types:
        matches = list(filter(lambda r: r['waste type'] == w, records))
        print(f'\n{w.upper()}: {total(matches):.2f} kg')
        show(matches)


# ---------- B. recycling ----------

def add_recycling(records, recycling):
    r = find(records, ask_text('collection record id: '))
    if not r or r['status'] != 'collected' or r['waste type'] not in recyclable:
        print('need a collected plastic, paper, metal or glass record')
        return
    left = r['quantity'] - total(linked(recycling, r['id']))
    if left <= 0:
        print('nothing left to recycle')
        return
    t_id = ask_text('enter recycling id: ')
    if find(recycling, t_id):
        print('id already exists')
        return
    print(f'available: {left:.2f} kg')
    q = ask_quantity()
    if q > left:
        print('more than available')
        return
    recycling.append({
        'id': t_id,
        'collection_id': r['id'],
        'material': r['waste type'],
        'quantity': q,
        'date': ask_date(),
        'status': choose('status', recycling_status),
    })
    save_recycling(recycling)
    print('saved')


def update_recycling(records, recycling):
    t = find(recycling, ask_text('enter recycling id: '))
    if not t:
        print('not found')
        return
    print(t)
    field = choose('change', ('quantity', 'date', 'status'))
    if field == 'status':
        t[field] = choose('status', recycling_status)
    elif field == 'date':
        t[field] = ask_date()
    else:
        r = find(records, t['collection_id'])
        q = ask_quantity()
        if r and q > r['quantity'] - total(linked(recycling, r['id'])) + t['quantity']:
            print('more than available')
            return
        t[field] = q
    save_recycling(recycling)
    print('updated')


def recycling_summary(records, recycling):
    for t in recycling:
        print(t['id'], t['collection_id'], t['material'], t['quantity'], t['date'], t['status'])
    print(f'recycled: {recycled_qty(records, recycling):.2f} kg')
    print(f'recycling percentage: {rate(records, recycling):.1f}%')
    totals = area_totals(records)
    if totals:
        top = max(totals, key=lambda t: t[1])[1]
        print('maximum waste:', ', '.join(a for a, q in totals if q == top), f'({top:.2f} kg)')


# ---------- C and D. analytics and reports ----------

def analytics_lines(records, recycling):
    if not records:
        return ['no records']
    totals = area_totals(records)
    collected = list(filter(lambda r: r['status'] == 'collected', records))
    counts = [(w, len([r for r in records if r['waste type'] == w])) for w in waste_types]
    most = max(counts, key=lambda c: c[1])[1]
    dry = total(filter(lambda r: r['waste type'] in recyclable, records))
    low = [a for a, q in totals if rate(in_area(records, a), recycling) < low_rate]
    return [
        'top 3 areas: ' + ', '.join(f'{a} ({q:.2f} kg)' for a, q in totals[:3]),
        f'total waste collected: {total(collected):.2f} kg',
        'most common type: ' + ', '.join(w for w, c in counts if c == most),
        'average per record in each area: ' + ', '.join(
            f'{a} ({q / len(in_area(records, a)):.2f} kg)' for a, q in totals),
        f'recyclable: {dry:.2f} kg, non-recyclable: {total(records) - dry:.2f} kg',
        f'areas below {low_rate}% recycling: ' + (', '.join(low) or 'none'),
    ]


def analytics(records, recycling):
    print('\n'.join(analytics_lines(records, recycling)))


def write_report(filename, lines):
    text = '\n'.join(lines)
    print(text)
    with open(filename, 'w') as f:
        f.write(text + '\n')
    print('saved to', filename)


def area_report(records, recycling):
    lines = ['AREA-WISE WASTE REPORT']
    for area, q in area_totals(records):
        rows = in_area(records, area)
        waiting = total(filter(lambda r: r['status'] == 'pending', rows))
        lines.append(f'{area}: total {q:.2f} kg, pending {waiting:.2f} kg, '
                     f'recycled {recycled_qty(rows, recycling):.2f} kg, rate {rate(rows, recycling):.1f}%')
    write_report('area_report.txt', lines)


def performance_report(records, recycling):
    lines = [f'ENVIRONMENTAL PERFORMANCE REPORT ({date.today()})']
    lines += analytics_lines(records, recycling)
    lines.append(f'overall recycling rate: {rate(records, recycling):.1f}%')
    write_report('performance_report.txt', lines)


# ---------- menu ----------

menu = (
    ('add collection record', log),
    ('display all records', disp_records),
    ('search records', search),
    ('update collection record', update),
    ('pending collections', pending),
    ('waste-type-wise details', by_type),
    ('add recycling record', add_recycling),
    ('update recycling record', update_recycling),
    ('recycling summary', recycling_summary),
    ('environmental analytics', analytics),
    ('area-wise report', area_report),
    ('performance report', performance_report),
    ('exit', None),
)


def main():
    records = load_collections()
    recycling = load_recycling()
    names = tuple(name for name, action in menu)
    actions = dict(menu)
    while True:
        action = actions[choose('\n=== GreenCity ===', names)]
        if action is None:
            break
        action(records, recycling)


main()
