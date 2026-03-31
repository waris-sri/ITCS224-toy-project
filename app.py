from flask import Flask, render_template, request, redirect, url_for, flash
import json
import os
import random
from datetime import datetime, timedelta

app = Flask(__name__)
app.secret_key = 'your_secret_key'  # For flash messages

BOOKINGS_FILE = 'bookings.json'

ROOM_TYPES = {
    'Standard': 100,
    'Deluxe': 150,
    'Suite': 250
}

def load_bookings():
    if os.path.exists(BOOKINGS_FILE):
        with open(BOOKINGS_FILE, 'r') as f:
            return json.load(f)
    return []

def save_bookings(bookings):
    with open(BOOKINGS_FILE, 'w') as f:
        json.dump(bookings, f, indent=4)

def is_available(room_type, check_in, check_out):
    bookings = load_bookings()
    for booking in bookings:
        if booking['room_type'] == room_type:
            b_in = datetime.strptime(booking['check_in'], '%Y-%m-%d')
            b_out = datetime.strptime(booking['check_out'], '%Y-%m-%d')
            if not (b_out <= datetime.strptime(check_in, '%Y-%m-%d') or datetime.strptime(check_out, '%Y-%m-%d') <= b_in):
                return False
    return True

def generate_ref():
    return str(random.randint(100000, 999999))

@app.route('/')
def home():
    return render_template('home.html')

@app.route('/search', methods=['POST'])
def search():
    check_in = request.form['check_in']
    check_out = request.form['check_out']
    if check_in >= check_out:
        flash('Check-out date must be after check-in date.')
        return redirect(url_for('home'))
    available_rooms = []
    for room, price in ROOM_TYPES.items():
        if is_available(room, check_in, check_out):
            nights = (datetime.strptime(check_out, '%Y-%m-%d') - datetime.strptime(check_in, '%Y-%m-%d')).days
            available_rooms.append({
                'type': room,
                'price': price,
                'nights': nights,
                'total': price * nights
            })
    return render_template('search.html', rooms=available_rooms, check_in=check_in, check_out=check_out)

@app.route('/book/<room_type>', methods=['GET', 'POST'])
def book(room_type):
    if room_type not in ROOM_TYPES:
        flash('Invalid room type.')
        return redirect(url_for('home'))
    check_in = request.args.get('check_in')
    check_out = request.args.get('check_out')
    if not check_in or not check_out:
        flash('Missing dates.')
        return redirect(url_for('home'))
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        if not name or not email:
            flash('Name and email are required.')
            return render_template('book.html', room_type=room_type, check_in=check_in, check_out=check_out)
        if not is_available(room_type, check_in, check_out):
            flash('Room no longer available.')
            return redirect(url_for('home'))
        ref = generate_ref()
        nights = (datetime.strptime(check_out, '%Y-%m-%d') - datetime.strptime(check_in, '%Y-%m-%d')).days
        total = ROOM_TYPES[room_type] * nights
        booking = {
            'ref': ref,
            'name': name,
            'email': email,
            'room_type': room_type,
            'check_in': check_in,
            'check_out': check_out,
            'nights': nights,
            'total': total
        }
        bookings = load_bookings()
        bookings.append(booking)
        save_bookings(bookings)
        return render_template('confirm.html', booking=booking)
    return render_template('book.html', room_type=room_type, check_in=check_in, check_out=check_out)

@app.route('/cancel', methods=['GET', 'POST'])
def cancel():
    if request.method == 'POST':
        ref = request.form['ref']
        bookings = load_bookings()
        for i, booking in enumerate(bookings):
            if booking['ref'] == ref:
                del bookings[i]
                save_bookings(bookings)
                flash('Booking cancelled successfully.')
                return redirect(url_for('home'))
        flash('Booking not found.')
        return render_template('cancel.html')
    return render_template('cancel.html')

if __name__ == '__main__':
    app.run(debug=True)