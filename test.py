import unittest
import json
import os
from app import app, load_bookings, save_bookings, is_available, generate_ref, ROOM_TYPES

class TestHotelApp(unittest.TestCase):
    def setUp(self):
        self.app = app.test_client()
        self.app.testing = True
        # Clear bookings for each test
        save_bookings([])

    def test_home_page(self):
        response = self.app.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Search for Rooms', response.data)

    def test_search_valid_dates(self):
        response = self.app.post('/search', data={'check_in': '2026-04-01', 'check_out': '2026-04-03'})
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Available Rooms', response.data)
        # Should show all rooms available

    def test_search_invalid_dates(self):
        response = self.app.post('/search', data={'check_in': '2026-04-03', 'check_out': '2026-04-01'})
        self.assertEqual(response.status_code, 302)  # Redirect to home
        # Follow redirect
        response = self.app.get('/')
        self.assertIn(b'Check-out date must be after check-in date.', response.data)

    def test_search_same_dates(self):
        response = self.app.post('/search', data={'check_in': '2026-04-01', 'check_out': '2026-04-01'})
        self.assertEqual(response.status_code, 302)
        response = self.app.get('/')
        self.assertIn(b'Check-out date must be after check-in date.', response.data)

    def test_book_valid_room(self):
        # First search
        response = self.app.post('/search', data={'check_in': '2026-04-01', 'check_out': '2026-04-03'})
        # Then book
        response = self.app.post('/book/Standard?check_in=2026-04-01&check_out=2026-04-03', data={'name': 'John Doe', 'email': 'john@example.com'})
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Booking Confirmed', response.data)
        self.assertIn(b'John Doe', response.data)
        # Check bookings saved
        bookings = load_bookings()
        self.assertEqual(len(bookings), 1)
        self.assertEqual(bookings[0]['name'], 'John Doe')

    def test_book_invalid_room_type(self):
        response = self.app.get('/book/Invalid?check_in=2026-04-01&check_out=2026-04-03')
        self.assertEqual(response.status_code, 302)
        response = self.app.get('/')
        self.assertIn(b'Invalid room type.', response.data)

    def test_book_missing_dates(self):
        response = self.app.get('/book/Standard')
        self.assertEqual(response.status_code, 302)
        response = self.app.get('/')
        self.assertIn(b'Missing dates.', response.data)

    def test_book_missing_fields(self):
        response = self.app.post('/book/Standard?check_in=2026-04-01&check_out=2026-04-03', data={'name': '', 'email': ''})
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Name and email are required.', response.data)

    def test_book_unavailable_room(self):
        # Book first
        self.app.post('/book/Standard?check_in=2026-04-01&check_out=2026-04-03', data={'name': 'John', 'email': 'john@example.com'})
        # Try to book same room same dates
        response = self.app.post('/book/Standard?check_in=2026-04-01&check_out=2026-04-03', data={'name': 'Jane', 'email': 'jane@example.com'})
        self.assertEqual(response.status_code, 302)
        response = self.app.get('/')
        self.assertIn(b'Room no longer available.', response.data)

    def test_cancel_valid_booking(self):
        # Book first
        self.app.post('/book/Standard?check_in=2026-04-01&check_out=2026-04-03', data={'name': 'John', 'email': 'john@example.com'})
        bookings = load_bookings()
        ref = bookings[0]['ref']
        # Cancel
        response = self.app.post('/cancel', data={'ref': ref})
        self.assertEqual(response.status_code, 302)
        response = self.app.get('/')
        self.assertIn(b'Booking cancelled successfully.', response.data)
        # Check bookings empty
        bookings = load_bookings()
        self.assertEqual(len(bookings), 0)

    def test_cancel_invalid_ref(self):
        response = self.app.post('/cancel', data={'ref': '123456'})
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Booking not found.', response.data)

    def test_is_available(self):
        # Initially available
        self.assertTrue(is_available('Standard', '2026-04-01', '2026-04-03'))
        # Book
        self.app.post('/book/Standard?check_in=2026-04-01&check_out=2026-04-03', data={'name': 'John', 'email': 'john@example.com'})
        # Now not available
        self.assertFalse(is_available('Standard', '2026-04-01', '2026-04-03'))
        # But available for different dates
        self.assertTrue(is_available('Standard', '2026-04-04', '2026-04-05'))

    def test_overlapping_bookings(self):
        # Book 1-3
        self.app.post('/book/Standard?check_in=2026-04-01&check_out=2026-04-03', data={'name': 'John', 'email': 'john@example.com'})
        # Try 2-4 (overlaps)
        self.assertFalse(is_available('Standard', '2026-04-02', '2026-04-04'))
        # Try 3-5 (adjacent, should be available)
        self.assertTrue(is_available('Standard', '2026-04-03', '2026-04-05'))

    def test_generate_ref(self):
        ref = generate_ref()
        self.assertIsInstance(ref, str)
        self.assertEqual(len(ref), 6)
        self.assertTrue(ref.isdigit())

if __name__ == '__main__':
    unittest.main()