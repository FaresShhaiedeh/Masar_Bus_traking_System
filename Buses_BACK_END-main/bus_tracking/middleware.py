"""
Middleware for handling ngrok and CORS headers
"""

class NgrokHeaderMiddleware:
    """
    Middleware to handle ngrok browser warning by adding required header
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Add ngrok-skip-browser-warning header to all requests
        # This bypasses ngrok's browser warning page
        response = self.get_response(request)
        
        # Allow all origins for development
        if 'ngrok' in request.get_host():
            response['Access-Control-Allow-Origin'] = '*'
            response['Access-Control-Allow-Methods'] = 'GET, POST, PUT, DELETE, OPTIONS'
            response['Access-Control-Allow-Headers'] = 'Content-Type, Authorization, ngrok-skip-browser-warning'
            response['Access-Control-Allow-Credentials'] = 'true'
        
        return response

    def process_request(self, request):
        """
        Add ngrok header to bypass browser warning
        """
        if 'ngrok' in request.get_host():
            request.META['HTTP_NGROK_SKIP_BROWSER_WARNING'] = '1'
        return None
