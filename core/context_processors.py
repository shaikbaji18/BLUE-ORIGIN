"""
Corporate Branding Context Processor for BLUE ORIGIN PRIVATE LIMITED
"""
import os
from core.models import SystemSetting

def korlance_context(request):
    admin_default = os.environ.get('ADMIN_DEFAULT_EMAIL', 'blueoriginhr@gmail.com')
    return {
        'COMPANY_NAME': 'BLUE ORIGIN PRIVATE LIMITED',
        'COMPANY_TAGLINE': 'BUILD TODAY, LEAD TOMORROW.',
        'LOGO_PNG': '/static/images/korlance_logo.png',
        'LOGO_JPG': '/static/images/korlance_logo.jpg',
        'LOGO_HD': '/static/images/korlance_logo_hd.jpg',
        'PRIMARY_PURPLE': '#D4AF37',
        'DEEP_PURPLE': '#05070A',
        'ACCENT_LAVENDER': '#E8D8B9',
        'LIGHT_LAVENDER': '#0D1117',
        'BG_COLOR': '#05070A',
        'MAIN_TEXT': '#FAF6EF',
        'SECONDARY_TEXT': '#A8A29E',
        'ADMIN_NOTIFICATION_EMAIL': SystemSetting.get_value('ADMIN_NOTIFICATION_EMAIL', admin_default),
    }

