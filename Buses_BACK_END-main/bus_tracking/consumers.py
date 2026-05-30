# bus_tracking/consumers.py
"""
Async WebSocket consumer for real-time bus location updates.

Security model:
  - All connections MUST present a valid DRF Token (query param or Authorization header).
  - Anonymous connections are rejected with close code 4001 (Unauthorized).
  - The only exception is when WS_ALLOW_ANON=True is set in the environment,
    which is intended exclusively for local development without auth infrastructure.

Connection URL: wss://api.example.com/ws/bus-locations/?token=<token>
             or wss://... with header Authorization: Token <token>
"""

import json
import logging
import os

from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from rest_framework.authtoken.models import Token
from django.contrib.auth.models import User

logger = logging.getLogger(__name__)

# Allow anonymous connections ONLY when explicitly opted-in via environment variable.
# Never set this to True in production.
_WS_ALLOW_ANON = os.getenv('WS_ALLOW_ANON', 'False').strip().lower() in ('1', 'true', 'yes')


class BusLocationConsumer(AsyncWebsocketConsumer):
    """
    Async WebSocket consumer for real-time bus location broadcasting.

    Features:
    - Token-based authentication (required; anonymous connections rejected)
    - Secure WebSocket (wss://) support
    - Group-based message routing (bus_locations group)
    - Per-bus subscription (subscribe_bus message)
    - Heartbeat keepalive
    """

    async def connect(self):
        """Handle WebSocket connection with mandatory token authentication."""
        token_value = self._extract_token()

        if token_value:
            is_valid = await self.authenticate_token(token_value)
            if is_valid:
                self.user = await self.get_user_from_token(token_value)
                logger.info(
                    f"[WS] Authenticated connection for user: "
                    f"{self.user.username if self.user else 'unknown'}"
                )
            else:
                logger.warning("[WS] Connection rejected: invalid token")
                await self.close(code=4001)
                return
        else:
            if _WS_ALLOW_ANON:
                self.user = None
                logger.warning(
                    "[WS] Anonymous connection accepted (WS_ALLOW_ANON=True – dev only)"
                )
            else:
                logger.warning("[WS] Connection rejected: no token provided")
                await self.close(code=4001)
                return

        await self.accept()
        await self.channel_layer.group_add('bus_locations', self.channel_name)
        logger.info(f"[WS] Client joined bus_locations group (channel={self.channel_name})")

    def _extract_token(self):
        """
        Extract the token from the WebSocket scope.
        Priority: query string ?token= > Authorization header.
        """
        # 1. Query string: wss://...?token=<value>
        query_string = self.scope.get('query_string', b'').decode()
        if 'token=' in query_string:
            for part in query_string.split('&'):
                if part.startswith('token='):
                    value = part[len('token='):]
                    if value:
                        return value

        # 2. Authorization header
        headers = dict(self.scope.get('headers', []))
        auth_header = headers.get(b'authorization', b'').decode().strip()
        for prefix in ('Bearer ', 'Token '):
            if auth_header.startswith(prefix):
                value = auth_header[len(prefix):].strip()
                if value:
                    return value

        return None

    async def disconnect(self, close_code):
        """Handle WebSocket disconnection and group cleanup."""
        try:
            await self.channel_layer.group_discard('bus_locations', self.channel_name)
            logger.info(
                f"[WS] Client disconnected (code={close_code}, "
                f"user={getattr(self, 'user', 'Unknown')})"
            )
        except Exception as e:
            logger.error(f"[WS] Disconnect error: {e}", exc_info=True)

    async def receive(self, text_data):
        """Handle incoming messages from the WebSocket client."""
        try:
            data = json.loads(text_data)
            message_type = data.get('type')

            if message_type == 'subscribe_bus':
                bus_id = data.get('bus_id')
                if not bus_id:
                    await self.send(text_data=json.dumps({'type': 'error', 'message': 'bus_id required'}))
                    return
                await self.channel_layer.group_add(f'bus_{bus_id}', self.channel_name)
                await self.send(text_data=json.dumps({'type': 'subscription_confirmed', 'bus_id': bus_id}))
                logger.info(
                    f"[WS] User '{getattr(self.user, 'username', 'anon')}' subscribed to bus {bus_id}"
                )

            elif message_type == 'heartbeat':
                await self.send(text_data=json.dumps({'type': 'heartbeat_ack'}))

            else:
                await self.send(text_data=json.dumps({
                    'type': 'error',
                    'message': f'Unknown message type: {message_type}',
                }))

        except json.JSONDecodeError:
            logger.warning("[WS] Invalid JSON received from client")
            await self.send(text_data=json.dumps({'type': 'error', 'message': 'Invalid JSON'}))
        except Exception as e:
            logger.error(f"[WS] Receive error: {e}", exc_info=True)

    async def bus_location_update(self, event):
        """Relay a bus location update from the channel group to this WebSocket client."""
        try:
            await self.send(text_data=json.dumps({
                'type': 'bus_location_update',
                'data': event.get('data', {}),
            }))
            logger.debug(f"[WS] Sent bus_location_update to client (channel={self.channel_name})")
        except Exception as e:
            logger.error(f"[WS] Error sending location update: {e}", exc_info=True)

    async def bus_inactive(self, event):
        """Relay a bus_inactive event to this WebSocket client."""
        try:
            await self.send(text_data=json.dumps({
                'type': 'bus_inactive',
                'data': event.get('data', {}),
            }))
        except Exception as e:
            logger.error(f"[WS] Error sending bus_inactive: {e}", exc_info=True)

    # ── Auth helpers ────────────────────────────────────────────────────────

    @database_sync_to_async
    def authenticate_token(self, token: str) -> bool:
        """Validate a DRF Token key against the database."""
        try:
            Token.objects.get(key=token)
            return True
        except Token.DoesNotExist:
            return False

    @database_sync_to_async
    def get_user_from_token(self, token: str):
        """Retrieve the User associated with a DRF Token key."""
        try:
            return Token.objects.select_related('user').get(key=token).user
        except Token.DoesNotExist:
            return None