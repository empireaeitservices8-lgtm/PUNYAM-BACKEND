from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status
import logging

logger = logging.getLogger(__name__)


def custom_exception_handler(exc, context):
    """
    Custom exception handler for DRF to return JSON errors instead of HTML.
    """
    # Call REST framework's default exception handler first
    response = exception_handler(exc, context)

    if response is not None:
        # Convert any response to JSON format
        if isinstance(response.data, dict):
            # Already a dict, just ensure it's in the right format
            pass
        elif isinstance(response.data, list):
            response.data = {'errors': response.data}
        else:
            response.data = {'error': str(response.data)}

        # Log the error
        logger.error(
            f"API Error: {exc}",
            exc_info=True,
            extra={
                'status_code': response.status_code,
                'path': context.get('request').path if context.get('request') else None,
            }
        )

    return response
