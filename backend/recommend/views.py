from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from common.permissions import IsOrganizerOrAdmin
from recommend.serializers import RecommendSerializer
from recommend.services import recommend_venues
from resources.serializers import VenueSerializer


class RecommendView(APIView):
    """智能推荐：GET /api/recommend/?date=&duration=&attendees=&venue_type=&equipment="""
    permission_classes = [IsAuthenticated, IsOrganizerOrAdmin]

    def get(self, request):
        serializer = RecommendSerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data
        equipment = None
        if d.get('equipment'):
            equipment = [e.strip() for e in d['equipment'].split(',') if e.strip()]

        payload = recommend_venues(
            date=d['date'],
            duration=d['duration'],
            attendees=d['attendees'],
            venue_type=d.get('venue_type'),
            equipment=equipment,
            policy=d.get('policy') or 'balanced',
        )

        output = []
        for r in payload['results']:
            item = {k: v for k, v in r.items() if k != 'venue'}
            item['venue'] = VenueSerializer(r['venue']).data
            output.append(item)

        return Response({
            'results': output,
            'excluded': payload['excluded'],
            'policy': payload['policy'],
            'policy_label': payload['policy_label'],
            'weights': payload['weights'],
        })
