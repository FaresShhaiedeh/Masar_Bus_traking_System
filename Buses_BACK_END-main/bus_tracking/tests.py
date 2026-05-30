from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from django.utils import timezone
from unittest import mock
from django.core.cache import cache

from .models import (
	BusLine,
	Bus,
	Driver,
	DriverAccessKey,
	Location,
	BusStop,
	BusLineStop,
	BusLocationLog,
	Alert,
)


class DriverSecurityTests(APITestCase):
	def setUp(self):
		cache.clear()
		self.line = BusLine.objects.create(route_name='Route A', route_description='Test route')
		self.bus = Bus.objects.create(license_plate='ABC-123', bus_line=self.line)
		self.driver = Driver.objects.create(
			driver_name='Test Driver',
			phone_number='0999999999',
			license_number='LIC123',
			assigned_bus=self.bus,
		)
		self.access_key = DriverAccessKey.issue_for_driver(self.driver)
		self.access_key.api_token = 'driver-token-abc'
		self.access_key.save(update_fields=['api_token'])

	def test_driver_login_binds_device(self):
		url = reverse('driver-auth-login')
		payload = {
			'driver_code': self.access_key.access_code,
			'bus_number': 'ABC-123',
			'device_id': 'device-001',
		}
		response = self.client.post(url, payload, format='json')
		self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
		self.access_key.refresh_from_db()
		self.assertEqual(self.access_key.device_identifier, 'device-001')
		self.assertEqual(response.data['driver_token'], 'driver-token-abc')

	def test_driver_login_blocks_second_device_without_reset(self):
		url = reverse('driver-auth-login')
		first_payload = {
			'driver_code': self.access_key.access_code,
			'bus_id': self.bus.bus_id,
			'device_id': 'device-001',
		}
		self.client.post(url, first_payload, format='json')
		self.access_key.refresh_from_db()
		self.assertEqual(self.access_key.device_identifier, 'device-001')

		second_payload = {
			'driver_code': self.access_key.access_code,
			'bus_id': self.bus.bus_id,
			'device_id': 'device-999',
		}
		response = self.client.post(url, second_payload, format='json')
		self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
		self.assertIn('detail', response.data)

	def test_driver_login_allows_new_device_after_reset(self):
		url = reverse('driver-auth-login')
		self.access_key.device_identifier = 'device-001'
		self.access_key.save(update_fields=['device_identifier'])

		response = self.client.post(
			url,
			{
				'driver_code': self.access_key.access_code,
				'bus_id': self.bus.bus_id,
				'device_id': 'device-555',
			},
			format='json',
		)
		self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

		self.access_key.device_identifier = None
		self.access_key.save(update_fields=['device_identifier'])

		response = self.client.post(
			url,
			{
				'driver_code': self.access_key.access_code,
				'bus_id': self.bus.bus_id,
				'device_id': 'device-777',
			},
			format='json',
		)
		self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
		self.access_key.refresh_from_db()
		self.assertEqual(self.access_key.device_identifier, 'device-777')

	def test_update_location_requires_driver_token(self):
		url = reverse('bus-update-location', kwargs={'pk': self.bus.bus_id})
		response = self.client.post(url, {'latitude': '33.5', 'longitude': '35.8'}, format='json')
		self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

		login_response = self.client.post(
			reverse('driver-auth-login'),
			{
				'driver_code': self.access_key.access_code,
				'bus_id': self.bus.bus_id,
				'device_id': 'device-001',
			},
			format='json',
		)
		self.assertEqual(login_response.status_code, status.HTTP_200_OK)
		token = login_response.data['driver_token']

		headers = {
			'HTTP_AUTHORIZATION': f'Token {token}',
			'HTTP_X_DEVICE_ID': 'device-001',
		}
		response = self.client.post(
			url,
			{'latitude': '33.5', 'longitude': '35.8', 'speed': '20'},
			format='json',
			**headers,
		)
		self.assertEqual(response.status_code, status.HTTP_200_OK)

	def test_update_location_rejects_wrong_device(self):
		url = reverse('bus-update-location', kwargs={'pk': self.bus.bus_id})
		login_response = self.client.post(
			reverse('driver-auth-login'),
			{
				'driver_code': self.access_key.access_code,
				'bus_id': self.bus.bus_id,
				'device_id': 'device-001',
			},
			format='json',
		)
		self.assertEqual(login_response.status_code, status.HTTP_200_OK)
		token = login_response.data['driver_token']

		headers = {
			'HTTP_AUTHORIZATION': f'Token {token}',
			'HTTP_X_DEVICE_ID': 'device-001',
		}
		response = self.client.post(
			url,
			{'latitude': '33.5', 'longitude': '35.8', 'speed': '20'},
			format='json',
			**headers,
		)
		self.assertEqual(response.status_code, status.HTTP_200_OK)

		mismatched_headers = {
			'HTTP_AUTHORIZATION': f'Token {token}',
			'HTTP_X_DEVICE_ID': 'device-xyz',
		}
		response = self.client.post(
			url,
			{'latitude': '33.5', 'longitude': '35.8', 'speed': '20'},
			format='json',
			**mismatched_headers,
		)
		self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class BusRouteSnappingTests(APITestCase):
	def setUp(self):
		cache.clear()
		self.line = BusLine.objects.create(route_name='Route B', route_description='Snapping test route')
		self.bus = Bus.objects.create(license_plate='XYZ-789', bus_line=self.line)
		self.driver = Driver.objects.create(
			driver_name='Snapping Driver',
			phone_number='0888888888',
			license_number='LIC789',
			assigned_bus=self.bus,
		)
		self.access_key = DriverAccessKey.issue_for_driver(self.driver)
		self.access_key.api_token = 'snapping-token'
		self.access_key.save(update_fields=['api_token'])
		
		# Create a straight route along latitude 33.5 from longitude 36.2 to 36.3
		# Stop 1 at (33.5, 36.2)
		# Stop 2 at (33.5, 36.3)
		self.loc1 = Location.objects.create(latitude=33.5, longitude=36.2)
		self.stop1 = BusStop.objects.create(stop_name='Stop 1', location=self.loc1)
		self.line_stop1 = BusLineStop.objects.create(bus_line=self.line, bus_stop=self.stop1, order=1)
		
		self.loc2 = Location.objects.create(latitude=33.5, longitude=36.3)
		self.stop2 = BusStop.objects.create(stop_name='Stop 2', location=self.loc2)
		self.line_stop2 = BusLineStop.objects.create(bus_line=self.line, bus_stop=self.stop2, order=2)

	def test_location_snapping_within_threshold(self):
		# Point is slightly off-route: latitude is 33.5002 (approx 22 meters north of the 33.5 line)
		# and longitude is 36.25 (middle of segment)
		# This is well within the 200m (0.2km) threshold.
		url = reverse('bus-update-location', kwargs={'pk': self.bus.bus_id})
		headers = {
			'HTTP_AUTHORIZATION': f'Token {self.access_key.api_token}',
			'HTTP_X_DEVICE_ID': 'device-001',
		}
		
		# Bind device first to prevent authentication failure
		self.access_key.device_identifier = 'device-001'
		self.access_key.save(update_fields=['device_identifier'])
		
		payload = {
			'latitude': 33.5002,
			'longitude': 36.25,
			'speed': 15.0
		}
		
		response = self.client.post(url, payload, format='json', **headers)
		self.assertEqual(response.status_code, status.HTTP_200_OK)
		
		# Check database
		self.bus.refresh_from_db()
		self.assertIsNotNone(self.bus.current_location)
		
		# It should be snapped back to latitude 33.5
		self.assertAlmostEqual(self.bus.current_location.latitude, 33.5, places=5)
		self.assertAlmostEqual(self.bus.current_location.longitude, 36.25, places=5)
		
		# The historical log should preserve the raw coordinates (33.5002, 36.25)
		logs = BusLocationLog.objects.filter(bus=self.bus).order_by('-timestamp')
		self.assertEqual(logs.count(), 1)
		log = logs.first()
		self.assertAlmostEqual(log.location.latitude, 33.5002, places=5)
		self.assertAlmostEqual(log.location.longitude, 36.25, places=5)
		
		# No Alert should be triggered
		alerts = Alert.objects.filter(bus=self.bus, alert_type='OFF_ROUTE', is_resolved=False)
		self.assertEqual(alerts.count(), 0)

	def test_location_snapping_outside_threshold(self):
		# Point is far off-route: latitude is 33.503 (approx 330 meters north of the 33.5 line)
		# this is > 200m threshold.
		url = reverse('bus-update-location', kwargs={'pk': self.bus.bus_id})
		headers = {
			'HTTP_AUTHORIZATION': f'Token {self.access_key.api_token}',
			'HTTP_X_DEVICE_ID': 'device-001',
		}
		
		self.access_key.device_identifier = 'device-001'
		self.access_key.save(update_fields=['device_identifier'])
		
		payload = {
			'latitude': 33.503,
			'longitude': 36.25,
			'speed': 15.0
		}
		
		response = self.client.post(url, payload, format='json', **headers)
		self.assertEqual(response.status_code, status.HTTP_200_OK)
		
		self.bus.refresh_from_db()
		
		# It should NOT be snapped (remains at 33.503)
		self.assertAlmostEqual(self.bus.current_location.latitude, 33.503, places=5)
		self.assertAlmostEqual(self.bus.current_location.longitude, 36.25, places=5)
		
		# Log preserves the raw coordinates
		log = BusLocationLog.objects.filter(bus=self.bus).order_by('-timestamp').first()
		self.assertAlmostEqual(log.location.latitude, 33.503, places=5)
		
		# Alert should be triggered
		alerts = Alert.objects.filter(bus=self.bus, alert_type='OFF_ROUTE', is_resolved=False)
		self.assertEqual(alerts.count(), 1)
		self.assertIn('خارج المسار', alerts.first().message)


class BackendPerformanceTests(APITestCase):
	def setUp(self):
		cache.clear()
		self.line = BusLine.objects.create(route_name='Route C', route_description='Performance test route')
		self.bus = Bus.objects.create(license_plate='MNO-456', bus_line=self.line)
		self.driver = Driver.objects.create(
			driver_name='Perf Driver',
			phone_number='0777777777',
			license_number='LIC456',
			assigned_bus=self.bus,
		)
		self.access_key = DriverAccessKey.issue_for_driver(self.driver)
		self.access_key.api_token = 'perf-token'
		self.access_key.device_identifier = 'device-001'
		self.access_key.save()

		self.loc1 = Location.objects.create(latitude=33.5, longitude=36.2)
		self.stop1 = BusStop.objects.create(stop_name='Stop 1', location=self.loc1)
		self.line_stop1 = BusLineStop.objects.create(bus_line=self.line, bus_stop=self.stop1, order=1)

	def test_ordered_stops_is_cached(self):
		from django.core.cache import cache
		from .views import _ordered_stops_for_line

		# Clear cache first to start clean
		cache.clear()

		# First call should hit database and cache the result
		with self.assertNumQueries(1):
			stops_first = _ordered_stops_for_line(self.line)

		# Second call should read from cache (0 database queries)
		with self.assertNumQueries(0):
			stops_second = _ordered_stops_for_line(self.line)

		self.assertEqual(len(stops_first), len(stops_second))
		self.assertEqual(stops_first[0].id, stops_second[0].id)


class FrontendViewsTests(APITestCase):
	def setUp(self):
		cache.clear()
		self.line = BusLine.objects.create(route_name='Route D', route_description='Frontend test route')

	def test_frontend_views_render_successfully(self):
		views = [
			('admin-dashboard', None),
			('manage-buses', None),
			('manage-routes', None),
			('manage-stops', None),
			('manage-drivers', None),
			('manage-complaints', None),
			('reports', None),
			('route-detail', {'pk': self.line.pk}),
		]
		for name, kwargs in views:
			with self.subTest(view_name=name):
				url = reverse(name, kwargs=kwargs)
				response = self.client.get(url)
				self.assertEqual(response.status_code, 200, f"Failed on view {name} with status {response.status_code}")



