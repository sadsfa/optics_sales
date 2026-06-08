import csv
import os
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FILENAME = os.path.join(BASE_DIR, 'sales_data.csv')

app = Flask(__name__)
app.secret_key = 'dev-secret-key'

FILENAME = 'sales_data.csv'
CATEGORIES = ['оправы', 'контактные линзы', 'солнцезащитные очки', 'аксессуары']

def load_data():
    data = []
    if os.path.exists(FILENAME):
        with open(FILENAME, 'r', encoding='utf-8') as file:
            reader = csv.DictReader(file)
            for row in reader:
                data.append(row)
    return data

def save_data(data):
    with open(FILENAME, 'w', newline='', encoding='utf-8') as file:
        fieldnames = ['date', 'category', 'product', 'price', 'quantity', 'total']
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(data)

@app.route('/')
def index():
    data = load_data()
    # преобразуем числа для корректной сортировки и расчётов
    for row in data:
        row['total_val'] = float(row['total'].replace(',', '.'))
        row['price_val'] = float(row['price'].replace(',', '.'))
    return render_template('index.html', sales=data)

@app.route('/add', methods=['GET', 'POST'])
def add_sale():
    if request.method == 'POST':
        date_str = request.form.get('date')
        category = request.form.get('category')
        product = request.form.get('product')
        price_str = request.form.get('price')
        quantity_str = request.form.get('quantity')

        try:
            # в HTML тип date даёт формат YYYY-MM-DD
            sale_date = datetime.strptime(date_str, '%Y-%m-%d').date()
            price = float(price_str)
            quantity = int(quantity_str)
            if price < 0 or quantity <= 0:
                raise ValueError('Некорректные значения')
        except Exception:
            flash('Ошибка: проверьте дату, цену и количество.', 'error')
            return redirect(url_for('add_sale'))

        total = price * quantity
        sale = {
            'date': sale_date.strftime('%d.%m.%Y'),
            'category': category,
            'product': product,
            'price': f"{price:.2f}".replace('.', ','),
            'quantity': str(quantity),
            'total': f"{total:.2f}".replace('.', ',')
        }

        data = load_data()
        data.append(sale)
        save_data(data)
        flash('Продажа успешно добавлена!', 'success')
        return redirect(url_for('index'))

    return render_template('add.html', categories=CATEGORIES)

@app.route('/filter', methods=['GET', 'POST'])
def filter_by_date():
    data = load_data()
    filtered = []

    if request.method == 'POST':
        start_str = request.form.get('start_date')
        end_str = request.form.get('end_date')

        start_date = None
        end_date = None

        if start_str:
            start_date = datetime.strptime(start_str, '%Y-%m-%d').date()
        if end_str:
            end_date = datetime.strptime(end_str, '%Y-%m-%d').date()

        for sale in data:
            sale_date = datetime.strptime(sale['date'], '%d.%m.%Y').date()
            if start_date and sale_date < start_date:
                continue
            if end_date and sale_date > end_date:
                continue
            filtered.append(sale)

    return render_template('filter.html', filtered=filtered)

@app.route('/revenue', methods=['GET', 'POST'])
def calculate_revenue():
    data = load_data()
    result = None

    if request.method == 'POST':
        start_str = request.form.get('start_date')
        end_str = request.form.get('end_date')

        try:
            start_date = datetime.strptime(start_str, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_str, '%Y-%m-%d').date()
        except Exception:
            flash('Некорректный формат даты. Используйте выбор из календаря.', 'error')
            return redirect(url_for('calculate_revenue'))

        total_revenue = 0
        count = 0

        for sale in data:
            sale_date = datetime.strptime(sale['date'], '%d.%m.%Y').date()
            if start_date <= sale_date <= end_date:
                total_revenue += float(sale['total'].replace(',', '.'))
                count += 1

        result = {
            'start': start_str,
            'end': end_str,
            'revenue': total_revenue,
            'count': count
        }

    return render_template('revenue.html', result=result)

@app.route('/report')
def generate_category_report():
    data = load_data()
    report = {cat: {'quantity': 0, 'revenue': 0} for cat in CATEGORIES}

    for sale in data:
        cat = sale['category']
        report[cat]['quantity'] += int(sale['quantity'])
        report[cat]['revenue'] += float(sale['total'].replace(',', '.'))

    return render_template('report.html', report=report)

if __name__ == '__main__':
    app.run(debug=True)
