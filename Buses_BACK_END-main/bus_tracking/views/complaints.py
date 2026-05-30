# bus_tracking/views/complaints.py
"""
Complaint views: ComplaintViewSet and submit_complaint.
"""

import logging

from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from ..models import Complaint
from ..serializers import ComplaintSerializer, ComplaintCreateSerializer

logger = logging.getLogger(__name__)


class ComplaintViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing user complaints.
    - GET /api/complaints/          → list (admin)
    - POST /api/complaints/         → submit new complaint (public)
    - GET /api/complaints/{id}/     → detail (admin)
    - PATCH /api/complaints/{id}/   → update status (admin)
    """
    queryset = Complaint.objects.all()

    def get_permissions(self):
        """Public read and write for testing."""
        return [AllowAny()]

    def get_serializer_class(self):
        if self.action == 'create':
            return ComplaintCreateSerializer
        return ComplaintSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            complaint = serializer.save()
            logger.info(f"New complaint #{complaint.complaint_id} submitted: {complaint.complaint_type}")
            return Response(ComplaintSerializer(complaint).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['get'])
    def pending(self, request):
        """Return pending complaints only."""
        pending_complaints = Complaint.objects.filter(status='PENDING')
        serializer = ComplaintSerializer(pending_complaints, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def resolve(self, request, pk=None):
        """Mark complaint as resolved."""
        complaint = self.get_object()
        complaint.status = 'RESOLVED'
        complaint.admin_notes = request.data.get('admin_notes', complaint.admin_notes)
        complaint.save()
        return Response(ComplaintSerializer(complaint).data)

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        """Reject the complaint."""
        complaint = self.get_object()
        complaint.status = 'REJECTED'
        complaint.admin_notes = request.data.get('admin_notes', complaint.admin_notes)
        complaint.save()
        return Response(ComplaintSerializer(complaint).data)


@api_view(['POST'])
@permission_classes([AllowAny])
def submit_complaint(request):
    """
    Simple public endpoint for submitting complaints.
    No authentication required (used by passenger app).
    """
    serializer = ComplaintCreateSerializer(data=request.data)
    if serializer.is_valid():
        complaint = serializer.save()
        logger.info(f"Complaint #{complaint.complaint_id} submitted via public endpoint")
        return Response({
            'success': True,
            'message': 'تم استلام شكواك بنجاح',
            'complaint_id': complaint.complaint_id,
        }, status=status.HTTP_201_CREATED)
    return Response({'success': False, 'errors': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
